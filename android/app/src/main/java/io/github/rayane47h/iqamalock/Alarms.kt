package io.github.rayane47h.iqamalock

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import java.time.Instant

object Alarms {
    const val LOCK = "lock"
    const val WARN = "warn"

    /** Set the alarms for the next lock and its warning. Safe to call at any time. */
    fun schedule(context: Context) {
        val store = Store(context)
        val now = Instant.now()
        val next = Plan(store).upcoming(now).filter { it.start > now }
        val warn = store.number("warn") * 60L
        set(context, LOCK, next.firstOrNull()?.start)
        set(context, WARN, if (warn == 0L) null else next.map { it.start.minusSeconds(warn) }.firstOrNull { it > now })
    }

    private fun set(context: Context, what: String, at: Instant?) {
        val alarms = context.getSystemService(AlarmManager::class.java)
        val intent = PendingIntent.getBroadcast(context, what.hashCode(),
            Intent(context, AlarmReceiver::class.java).setAction(what),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        if (at == null) return alarms.cancel(intent)
        try {
            alarms.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at.toEpochMilli(), intent)
        } catch (_: SecurityException) {    // Android 12 with exact alarms switched off
            alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at.toEpochMilli(), intent)
        }
    }

    /** Start a lock if one should be running now. */
    fun startIfDue(context: Context) {
        val now = Instant.now()
        val store = Store(context)
        if (store.session() != null || Plan(store).upcoming(now).any { it.start <= now }) LockService.start(context)
    }

    fun channels(context: Context, t: Texts) {
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel("lock", t["channel_lock"], NotificationManager.IMPORTANCE_LOW))
        manager.createNotificationChannel(NotificationChannel("warn", t["channel_warn"], NotificationManager.IMPORTANCE_HIGH))
    }

    fun note(context: Context, channel: String, title: String, text: String): Notification {
        val open = PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE)
        return Notification.Builder(context, channel).setSmallIcon(R.drawable.ic_note)
            .setContentTitle(title).setContentText(text).setContentIntent(open)
            .setColor(0xff0f7c86.toInt()).setAutoCancel(channel == "warn")
            .setTimeoutAfter(if (channel == "warn") 15 * 60_000L else 0).build()
    }

    fun notify(context: Context, title: String, text: String) =
        context.getSystemService(NotificationManager::class.java).notify(2, note(context, "warn", title, text))
}

class AlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val store = Store(context)
        if (intent.action == Alarms.LOCK) {
            Alarms.startIfDue(context)
        } else {
            val now = Instant.now()
            val next = Plan(store).upcoming(now).firstOrNull { it.start > now }
            if (next != null) {
                val t = Texts(store.language)
                Alarms.channels(context, t)
                val minutes = maxOf(1, (next.start.epochSecond - now.epochSecond + 30) / 60)
                Alarms.notify(context, t("warn_title", "prayer" to t[next.title], "n" to minutes), t["warn_text"])
            }
        }
        Alarms.schedule(context)
    }
}

/** After a restart, an update or a change of the clock. */
class SystemReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED || intent.action == Intent.ACTION_MY_PACKAGE_REPLACED ||
            intent.action == Intent.ACTION_TIME_CHANGED || intent.action == Intent.ACTION_TIMEZONE_CHANGED) {
            Alarms.schedule(context)
            try {
                Alarms.startIfDue(context)
            } catch (_: IllegalStateException) {
                // Android does not allow starting from the background after some of
                // these; the next alarm or opening the app starts it.
            }
        }
    }
}
