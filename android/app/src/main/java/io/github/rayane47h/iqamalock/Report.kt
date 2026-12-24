package io.github.rayane47h.iqamalock

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/** A short diary of what the app did. It stays on the phone unless the person copies it. */
object Report {
    private const val LINES = 60
    private val TIME = DateTimeFormatter.ofPattern("MM-dd HH:mm:ss", java.util.Locale.ENGLISH)
    private var ready = false

    private fun prefs(c: Context) = c.applicationContext.getSharedPreferences("report", Context.MODE_PRIVATE)

    @Synchronized
    fun add(c: Context, what: String, now: Boolean = false) {
        val p = prefs(c)
        val lines = (p.getString("log", "")!!.split('\n') + "${LocalDateTime.now().format(TIME)} $what").filter { it.isNotEmpty() }
        val e = p.edit().putString("log", lines.takeLast(LINES).joinToString("\n"))
        if (now) e.commit() else e.apply()
    }

    /** Remember a crash before the app goes down. */
    @Synchronized
    fun watch(c: Context) {
        if (ready) return
        ready = true
        val app = c.applicationContext
        val usual = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, e ->
            try {
                add(app, "CRASH " + e.stackTraceToString().lineSequence().take(9).joinToString(" | ") { it.trim() }, true)
            } finally {
                usual?.uncaughtException(thread, e)
            }
        }
    }

    fun text(c: Context): String {
        fun has(name: String) = c.checkSelfPermission("android.permission.$name") == PackageManager.PERMISSION_GRANTED
        val home = c.packageManager.resolveActivity(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), 0)?.activityInfo?.packageName
        val version = c.packageManager.getPackageInfo(c.packageName, 0).versionName
        val s = Store(c)
        return """
            IqamaLock $version
            ${Build.MANUFACTURER} ${Build.MODEL}, Android ${Build.VERSION.RELEASE} (${Build.VERSION.SDK_INT}), ${Build.DISPLAY}
            home: $home
            over apps ${Settings.canDrawOverlays(c)}, calls ${Phone.allowed(c)}, notifications ${Build.VERSION.SDK_INT < 33 || has("POST_NOTIFICATIONS")}, battery ${c.getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(c.packageName)}
            location allowed ${Place.allowed(c)}, on ${Place.on(c)}, sources ${Place.names(c)}
            strict ${s.strict()}, city chosen ${s.city != null}, by location ${s.auto}
        """.trimIndent() + "\n" + prefs(c).getString("log", "")
    }
}
