package io.github.rayane47h.iqamalock

import android.annotation.SuppressLint
import android.app.ActivityManager
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ActivityInfo
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.PixelFormat
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.provider.Settings
import android.util.DisplayMetrics
import android.view.ContextThemeWrapper
import android.view.Gravity
import android.view.WindowManager
import java.time.Instant

/** Keeps the lock on the screen until its time is over. */
class LockService : Service() {
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var store: Store
    private lateinit var windows: WindowManager
    private lateinit var audio: AudioManager
    private var focus: AudioFocusRequest? = null
    private var session: Session? = null
    private var title = ""
    private var view: LockView? = null
    private lateinit var phone: Phone
    private var state = Phone.State.FREE
    // The lock goes away in two cases only: while an internet call rings (or any call, without
    // the permission for phone calls), and for the phone's own page to call an emergency number.
    private var asideUntil = 0L
    private var asideSince = 0L
    private var away = false            // the other screen has come to the front
    private var ringing = false
    private var rings = 0
    private var urgent = false
    private var ear: PowerManager.WakeLock? = null      // screen off while the phone is at the ear
    private var homeOnTop = false
    private val home by lazy {
        packageManager.resolveActivity(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), 0)?.activityInfo?.packageName
    }
    /** Home or Recents was pressed. */
    private val leaving = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            if (intent.getStringExtra("reason") in LEAVING) back()
        }
    }
    private var lost = 0

    companion object {
        private const val TEST_SECONDS = 20L
        private const val URGENT_MS = 15_000L
        private const val RING_MS = 60_000L
        private val LEAVING = setOf("homekey", "recentapps", "gestureNav", "fs_gesture")

        fun start(context: Context, test: Boolean = false) {
            context.startForegroundService(Intent(context, LockService::class.java).putExtra("test", test))
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    @SuppressLint("UnspecifiedRegisterReceiverFlag")
    override fun onCreate() {
        Report.watch(this)
        phone = Phone(this)
        store = Store(this)
        windows = getSystemService(WindowManager::class.java)
        audio = getSystemService(AudioManager::class.java)
        @Suppress("DEPRECATION")
        val filter = IntentFilter(Intent.ACTION_CLOSE_SYSTEM_DIALOGS)
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(leaving, filter, RECEIVER_EXPORTED)
        else registerReceiver(leaving, filter)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val t = Texts(store.language)
        Alarms.channels(this, t)
        val note = Alarms.note(this, "lock", t["locked_now"], t["calls_note"])
        if (Build.VERSION.SDK_INT >= 34) startForeground(1, note, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        else startForeground(1, note)

        if (session != null && view != null) return START_STICKY
        if (session == null) session = store.session() ?: begin(intent?.getBooleanExtra("test", false) == true)
        val s = session
        if (s == null) {
            stop()
            return START_NOT_STICKY
        }
        title = if (s.test) s.prayer else Lock(s.id, s.prayer, s.closes, s.closes, s.closes).title
        if (!Settings.canDrawOverlays(this)) {
            Alarms.notify(this, t["lock_failed"], t["lock_failed_text"])
            store.saveSession(null)
            stop()
            return START_NOT_STICKY
        }
        quiet()
        handler.removeCallbacksAndMessages(null)
        tick()
        return START_STICKY
    }

    private fun begin(test: Boolean): Session? {
        val now = Instant.now()
        val next = Plan(store).upcoming(now).firstOrNull()
        val real = SystemClock.elapsedRealtime()
        val s = if (test) {
            Session("test", next?.prayer ?: "dhuhr", real + TEST_SECONDS * 1000, TEST_SECONDS * 1000, now.plusSeconds(TEST_SECONDS))
        } else {
            if (next == null || next.start > now) return null
            val left = next.end.toEpochMilli() - now.toEpochMilli()
            Session(next.id, next.prayer, real + left, next.end.toEpochMilli() - next.start.toEpochMilli(), next.end)
        }
        store.saveSession(s)
        return s
    }

    /** Ask music and videos to pause. */
    private fun quiet() {
        if (focus != null) return
        focus = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).build())
            .setOnAudioFocusChangeListener { }.build().also { audio.requestAudioFocus(it) }
    }

    private fun tick() {
        val s = session ?: return
        val now = SystemClock.elapsedRealtime()
        if (now >= s.ends) return finish("kept")
        calls(now)
        if (now < asideUntil) hide() else show(s)
        view?.let {
            it.tick(state)
            // Something else took the front: the notification shade, or the
            // phone's Settings, which hide the lock. Go back over it.
            lost = if (it.hasWindowFocus()) 0 else lost + 1
            if (lost % 3 == 1) {
                if (lost == 1) Report.add(this, "lost the front")
                cover()
            }
        }
        @Suppress("DEPRECATION")
        near(view != null && state == Phone.State.TALKING && !audio.isSpeakerphoneOn)
        handler.postDelayed(::tick, 250)
    }

    /** Phone calls: what the lock shows, and whether it has to step aside. */
    private fun calls(now: Long) {
        val before = state
        state = phone.state()
        if (state != before) Report.add(this, "phone $state")
        val rang = ringing
        val mode = audio.mode
        // Half a second of patience: the phone's own state can come later than the sound.
        val sound = state == Phone.State.FREE && mode != AudioManager.MODE_NORMAL &&
            mode != AudioManager.MODE_IN_CALL && mode != AudioManager.MODE_IN_COMMUNICATION
        rings = if (sound) rings + 1 else 0
        ringing = rings > 2
        when {
            urgent && state == Phone.State.TALKING -> asideUntil = now + 2000       // help is on the line: leave it alone
            ringing && !rang -> aside(RING_MS, "ringing")
            rang && !ringing -> asideUntil = 0                                      // answered or over
        }
        if (now >= asideUntil) {
            urgent = false
            return
        }
        val top = homeOnTop
        homeOnTop = homeInFront()
        if (!LockActivity.front) away = true
        if (ringing || urgent && state == Phone.State.TALKING) return
        if (homeOnTop && !top || LockActivity.front && (away || now - asideSince > 2500)) asideUntil = 0
    }

    private fun near(on: Boolean) {
        val lock = ear ?: getSystemService(PowerManager::class.java).let {
            if (!it.isWakeLockLevelSupported(PowerManager.PROXIMITY_SCREEN_OFF_WAKE_LOCK)) return
            it.newWakeLock(PowerManager.PROXIMITY_SCREEN_OFF_WAKE_LOCK, "IqamaLock:ear").apply { setReferenceCounted(false) }.also { w -> ear = w }
        }
        if (on && !lock.isHeld) lock.acquire(3_600_000L) else if (!on && lock.isHeld) lock.release()
    }

    private fun aside(ms: Long, why: String) {
        Report.add(this, "aside: $why")
        asideSince = SystemClock.elapsedRealtime()
        asideUntil = asideSince + ms
        away = !LockActivity.front
        homeOnTop = homeInFront()
    }

    private fun back() {
        if (ringing || asideUntil == 0L || urgent && state == Phone.State.TALKING) return
        asideUntil = 0
        handler.removeCallbacksAndMessages(null)
        tick()
    }

    /** Android shows an app only its own tasks and the home screen here, which is all we need. */
    private fun homeInFront(): Boolean = try {
        @Suppress("DEPRECATION")
        val top = getSystemService(ActivityManager::class.java).getRunningTasks(1).firstOrNull()?.topActivity?.packageName
        top != null && top == home
    } catch (_: SecurityException) {
        false
    }

    private fun show(s: Session) {
        if (view != null) return
        val look = Ui(ContextThemeWrapper(this, android.R.style.Theme_Material_NoActionBar), store)
        val v = LockView(look, s, title, barHeight(), leave = { finish("left") }, dial = ::dial,
            answer = { phone.answer() }, end = { phone.end() })
        try {
            windows.addView(v, params())
        } catch (e: WindowManager.BadTokenException) {      // the permission was just taken away
            Report.add(this, "lock refused: $e")
            return
        }
        view = v
        Report.add(this, "lock shown")
        v.requestFocus()
        cover()
    }

    /** The phone's own buttons, or the gesture line, at the bottom. */
    @SuppressLint("DiscouragedApi", "InternalInsetResource")
    private fun barHeight(): Int {
        if (Build.VERSION.SDK_INT >= 30) return windows.maximumWindowMetrics.windowInsets
            .getInsetsIgnoringVisibility(android.view.WindowInsets.Type.navigationBars()).bottom
        val id = resources.getIdentifier("navigation_bar_height", "dimen", "android")
        return if (id > 0) resources.getDimensionPixelSize(id) else 0
    }

    private fun cover() = startActivity(Intent(this, LockActivity::class.java)
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION))

    private fun params(): WindowManager.LayoutParams {
        val size = if (Build.VERSION.SDK_INT >= 30) {
            windows.maximumWindowMetrics.bounds.let { it.width() to it.height() }
        } else {
            @Suppress("DEPRECATION")
            DisplayMetrics().also { windows.defaultDisplay.getRealMetrics(it) }.let { it.widthPixels to it.heightPixels }
        }
        return WindowManager.LayoutParams(size.first, size.second, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS or
                WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT).apply {
            gravity = Gravity.TOP or Gravity.LEFT
            title = "IqamaLock"
            screenOrientation = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
            @Suppress("DEPRECATION")
            softInputMode = WindowManager.LayoutParams.SOFT_INPUT_ADJUST_NOTHING
            if (Build.VERSION.SDK_INT >= 30) layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
            else if (Build.VERSION.SDK_INT >= 28) layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
    }

    private fun hide() {
        view?.let { windows.removeViewImmediate(it) }
        view = null
    }

    /** Returns the text to show under the number, or null when the call has started. */
    private fun dial(number: String): String? {
        if (phone.urgent(number)) {
            // Android lets only the phone's own app call these numbers.
            urgent = true
            aside(URGENT_MS, "emergency number")
            hide()
            try {
                startActivity(Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", number, null)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            } catch (_: android.content.ActivityNotFoundException) {
                asideUntil = 0
            }
            return null
        }
        if (!Phone.allowed(this)) return "dial_allow"
        return if (phone.call(number)) null else "dial_failed"
    }

    private fun finish(result: String) {
        near(false)
        Report.add(this, "lock over: $result")
        val s = session
        if (s != null && !s.test) store.record(s.id, result)
        session = null
        store.saveSession(null)
        val v = view
        view = null
        LockActivity.close()
        if (v != null && result == "kept" && store.animations) {
            v.animate().alpha(0f).setDuration(500).withEndAction {
                windows.removeViewImmediate(v)
                stop()
            }.start()
        } else {
            if (v != null) windows.removeViewImmediate(v)
            stop()
        }
        Alarms.schedule(this)
    }

    private fun stop() {
        handler.removeCallbacksAndMessages(null)
        focus?.let { audio.abandonAudioFocusRequest(it) }
        focus = null
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onConfigurationChanged(new: Configuration) {
        super.onConfigurationChanged(new)
        view?.let { windows.updateViewLayout(it, params()) }
    }

    override fun onDestroy() {
        unregisterReceiver(leaving)
        near(false)
        handler.removeCallbacksAndMessages(null)
        hide()
        super.onDestroy()
    }
}
