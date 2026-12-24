package io.github.rayane47h.iqamalock

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.provider.Settings
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.widget.FrameLayout
import android.widget.LinearLayout
import kotlin.math.hypot

class MainActivity : Activity() {
    lateinit var store: Store
    lateinit var ui: Ui
    private lateinit var root: FrameLayout
    private lateinit var content: FrameLayout
    private lateinit var bar: TabBar
    private var page: Page? = null
    private var tab = 0
    var firstLook = true
    var statusHeight = 0
    private var gestureHeight = 0
    private val handler = Handler(Looper.getMainLooper())

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        Report.watch(this)
        store = Store(this)
        tab = saved?.getInt("tab") ?: if (store.city == null) 2 else 0
        if (Build.VERSION.SDK_INT >= 29) window.isNavigationBarContrastEnforced = false
        root = FrameLayout(this)
        setContentView(root)
        if (Build.VERSION.SDK_INT >= 30) window.setDecorFitsSystemWindows(false)
        else @Suppress("DEPRECATION") {
            root.systemUiVisibility = View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
        }
        root.setOnApplyWindowInsetsListener { _, insets ->
            val top: Int
            val low: Int
            val keys: Int
            if (Build.VERSION.SDK_INT >= 30) {
                val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                top = bars.top
                low = bars.bottom
                keys = insets.getInsets(WindowInsets.Type.ime()).bottom
            } else @Suppress("DEPRECATION") {
                top = insets.systemWindowInsetTop
                low = insets.stableInsetBottom
                keys = (insets.systemWindowInsetBottom - low).coerceAtLeast(0)
            }
            if (top != statusHeight || low != gestureHeight) {
                statusHeight = top
                gestureHeight = low
                root.post(::build)
            }
            root.setPadding(0, 0, 0, keys)
            insets
        }
        build()
        if (store.city == null) Thread { Cities.load(applicationContext) }.start()
    }

    override fun onSaveInstanceState(out: Bundle) {
        super.onSaveInstanceState(out)
        out.putInt("tab", tab)
    }

    override fun onResume() {
        super.onResume()
        Alarms.schedule(this)
        try {
            Alarms.startIfDue(this)
        } catch (_: IllegalStateException) {
        }
        if (locating == "off" && Place.on(this) || locating == "denied" && Place.allowed(this)) locating = ""
        open(tab, false)
        handler.removeCallbacksAndMessages(null)
        refresh()
        follow()
    }

    // -- the phone's location ---------------------------------------------------
    /** "", "wait", "found", "off", "denied" or "none": shown on the City page. */
    var locating = ""
    private var followed = 0L

    fun locate() {
        Report.add(this, "location: asked, allowed ${Place.allowed(this)}, on ${Place.on(this)}")
        when {
            !Place.allowed(this) -> return requestPermissions(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION), 2)
            !Place.on(this) -> locating = "off"
            else -> {
                locating = "wait"
                look { city ->
                    locating = if (city == null) "none" else "found"
                    if (city != null) {
                        store.located(city)
                        changed()
                        firstLook = true
                    }
                    reopen()
                }
            }
        }
        reopen()
    }

    private fun look(done: (City?) -> Unit) = Place.find(applicationContext) { l ->
        if (l == null) done(null) else Thread {
            val city = Place.city(Cities.load(applicationContext), l.latitude, l.longitude)
            runOnUiThread { if (!isDestroyed) done(city) }
        }.start()
    }

    /** Travelling: a new place gets its own prayer times when the app is opened. */
    private fun follow() {
        val now = android.os.SystemClock.elapsedRealtime()
        if (!store.auto || !Place.allowed(this) || !Place.on(this) || followed != 0L && now - followed < 600_000) return
        followed = now
        look { city ->
            val old = store.city
            if (city == null || old == null || !store.auto || Place.distance(city.lat, city.lon, old.lat, old.lon) < 15) return@look
            store.located(city)
            changed()
            if (tab == 0 || tab == 2) reopen()
        }
    }

    override fun onRequestPermissionsResult(code: Int, names: Array<out String>, results: IntArray) {
        super.onRequestPermissionsResult(code, names, results)
        if (code != 2) return
        Report.add(this, "location: permission ${results.joinToString()}")
        if (Place.allowed(this)) locate() else if (results.isNotEmpty()) {
            locating = "denied"
            reopen()
        }
    }

    fun openLocation() { go(Settings.ACTION_LOCATION_SOURCE_SETTINGS, false) }

    override fun onPause() {
        super.onPause()
        handler.removeCallbacksAndMessages(null)
    }

    private fun refresh() {
        page?.refresh()
        handler.postDelayed(::refresh, 1000)
    }

    /** Make everything again: at the start and after a change of theme or language. */
    @SuppressLint("SourceLockedOrientationActivity")
    fun build() {
        ui = Ui(this, store)
        root.removeAllViews()
        root.setBackgroundColor(tint(ui.c.bg))
        root.layoutDirection = if (ui.t.rtl) View.LAYOUT_DIRECTION_RTL else View.LAYOUT_DIRECTION_LTR
        content = FrameLayout(this)
        bar = TabBar(ui, tab, gestureHeight) { open(it) }
        root.fillWith(ui.column().apply {
            addView(content, LinearLayout.LayoutParams(MATCH, 0, 1f))
            addView(bar, LinearLayout.LayoutParams(MATCH, ui.px(68) + gestureHeight))
        })
        page = null
        open(tab, false)
    }

    /** Change the look and open the new one as a growing circle from `from`. */
    fun changeLook(from: View?, change: () -> Unit) {
        val at = IntArray(2)
        from?.getLocationInWindow(at)
        val x = if (from == null) root.width / 2f else at[0] + from.width / 2f
        val y = if (from == null) root.height / 2f else at[1] + from.height / 2f
        val old = if (ui.moves && root.width > 0) Bitmap.createBitmap(root.width, root.height, Bitmap.Config.ARGB_8888)
            .also { root.draw(Canvas(it)) } else null
        change()
        build()
        if (old != null) {
            val cover = Cover(this, old, x, y)
            root.fillWith(cover)
            animate(true, 620, { root.removeView(cover) }) { cover.f = it; cover.invalidate() }
        }
    }

    private class Cover(activity: Activity, private val old: Bitmap, private val x: Float, private val y: Float) : View(activity) {
        var f = 0f
        override fun onDraw(c: Canvas) {
            val reach = hypot(maxOf(x, width - x), maxOf(y, height - y))
            c.clipOutPath(Path().apply { addCircle(x, y, reach * f, Path.Direction.CW) })
            c.drawBitmap(old, 0f, 0f, null)
        }
    }

    fun open(index: Int, slide: Boolean = true) {
        val way = if (index > tab) 1 else -1
        val moving = slide && index != tab && ui.moves
        tab = index
        bar.go(index)
        val old = page?.view
        val scroll = if (!slide) old?.scrollY ?: 0 else 0
        val new = when (index) {
            0 -> TodayPage(this)
            1 -> PrayersPage(this)
            2 -> CityPage(this)
            3 -> StrictPage(this)
            else -> SettingsPage(this)
        }
        page = new
        content.fillWith(new.view)
        new.refresh()
        if (scroll > 0) new.view.post { new.view.scrollTo(0, scroll) }
        // The sky needs light letters in the status bar in both themes.
        val lightBar = !ui.c.dark && index != 0
        if (Build.VERSION.SDK_INT >= 30) {
            val both = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS or WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS
            window.insetsController?.setSystemBarsAppearance(
                (if (lightBar) WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS else 0) or
                    (if (!ui.c.dark) WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS else 0), both)
        }
        if (old == null) return
        if (!moving) return content.removeView(old)
        val far = ui.px(56).toFloat() * way * if (ui.t.rtl) -1 else 1
        new.view.alpha = 0f
        animate(true, 280, { content.removeView(old) }) {
            old.alpha = (1 - it * 1.8f).coerceAtLeast(0f)
            old.translationX = -far * it
            new.view.alpha = it
            new.view.translationX = far * (1 - it)
        }
    }

    fun reopen() = open(tab, false)

    /** Settings changed: the alarms have to follow. */
    fun changed() = Alarms.schedule(this)

    // -- what the phone still has to allow -------------------------------------
    fun mayCover() = Settings.canDrawOverlays(this)
    fun mayNotify() = Build.VERSION.SDK_INT < 33 ||
        checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
    fun mayRun() = getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(packageName)

    private fun go(action: String, ours: Boolean = true): Boolean = try {
        startActivity(if (ours) Intent(action, Uri.parse("package:$packageName")) else Intent(action))
        true
    } catch (_: android.content.ActivityNotFoundException) {
        false
    }

    fun allowCover() { go(Settings.ACTION_MANAGE_OVERLAY_PERMISSION) || go(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, false) }
    fun openInfo() { go(Settings.ACTION_APPLICATION_DETAILS_SETTINGS) }

    @SuppressLint("BatteryLife")
    fun allowRunning() {
        go(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS) || go(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS, false)
    }

    fun mayCall() = Phone.allowed(this) || !packageManager.hasSystemFeature(PackageManager.FEATURE_TELEPHONY)

    fun allowCalls() {
        val asked = store.prefs.getBoolean("askedCalls", false)
        if (asked && Phone.PERMISSIONS.none { shouldShowRequestPermissionRationale(it) }) openInfo()
        else {
            store.prefs.edit().putBoolean("askedCalls", true).apply()
            requestPermissions(Phone.PERMISSIONS, 3)
        }
    }

    fun copyReport() {
        getSystemService(android.content.ClipboardManager::class.java)
            .setPrimaryClip(android.content.ClipData.newPlainText("IqamaLock", Report.text(this)))
        android.widget.Toast.makeText(this, ui.t["report_done"], android.widget.Toast.LENGTH_LONG).show()
    }

    fun allowNotify() {
        if (Build.VERSION.SDK_INT < 33) return
        val asked = store.prefs.getBoolean("asked", false)
        if (asked && !shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) {
            startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName))
        } else {
            store.prefs.edit().putBoolean("asked", true).apply()
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
    }
}

/** The bar at the bottom, with a marker that slides and stretches. */
@SuppressLint("ViewConstructor")
class TabBar(private val ui: Ui, private var at: Int, private val low: Int, private val pick: (Int) -> Unit) : FrameLayout(ui.context) {
    private val names = listOf("nav_today", "nav_prayers", "nav_location", "nav_strict", "nav_settings")
    private var left = at.toFloat()
    private var right = at.toFloat()
    private val row = LinearLayout(ui.context)

    init {
        setBackgroundColor(tint(ui.c.bar))
        setWillNotDraw(false)
        names.forEachIndexed { i, key ->
            row.addView(Tab(i, ui.t[key]), LinearLayout.LayoutParams(0, MATCH, 1f))
        }
        addView(row, LayoutParams(MATCH, ui.px(68)))
    }

    fun go(index: Int) {
        val from = at
        at = index
        for (i in 0 until row.childCount) row.getChildAt(i).run { isSelected = i == index; invalidate() }
        if (from == index) return
        val a = left
        val b = right
        animate(ui.moves, 320) { f ->
            val lead = (f * 1.35f).coerceAtMost(1f)       // the front edge runs ahead
            left = a + (index - a) * if (index > from) f else lead
            right = b + (index - b) * if (index > from) lead else f
            invalidate()
        }
    }

    override fun onDraw(c: Canvas) {
        c.drawRect(0f, 0f, width.toFloat(), ui.dp, fill(ui.c.line))
        val w = width / names.size.toFloat()
        val half = ui.dp * 28
        fun x(i: Float) = (if (ui.t.rtl) names.size - 1 - i else i) * w + w / 2
        val a = minOf(x(left), x(right)) - half
        val b = maxOf(x(left), x(right)) + half
        c.drawRoundRect(a, ui.dp * 8, b, ui.dp * 40, ui.dp * 16, ui.dp * 16, fill(mix(ui.c.panel, ui.c.teal, .16f)))
    }

    private inner class Tab(private val i: Int, private val name: String) : View(ui.context) {
        private val letters = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.CENTER
            textSize = 12.5f * resources.displayMetrics.scaledDensity.coerceAtMost(ui.dp * 1.3f)
        }

        init {
            contentDescription = name
            isSelected = i == at
            ui.asButton(this)
            setOnClickListener { pick(i) }
        }

        override fun onDraw(c: Canvas) {
            val rgb = if (isSelected) ui.c.teal else ui.c.soft
            letters.typeface = if (isSelected) ui.bold else ui.regular
            letters.color = tint(if (isSelected) ui.c.ink else ui.c.soft)
            c.drawText(name, width / 2f, ui.dp * 57, letters)
            c.save()
            c.translate(width / 2f, ui.dp * 24)
            c.scale(ui.dp, ui.dp)
            icon(c, stroke(rgb, 1f, 1.9f), fill(rgb))
            c.restore()
        }

        /** Drawn in a 22 by 22 box around the middle. */
        private fun icon(c: Canvas, pen: Paint, full: Paint) {
            when (i) {
                0 -> {      // the arch of the app's own sign
                    c.drawPath(Scene.arch(RectF(-8f, -11f, 8f, 9.5f)), pen)
                    c.drawCircle(0f, 1.5f, 2.6f, full)
                }
                1 -> {
                    c.drawCircle(0f, 0f, 9f, pen)
                    c.drawPath(Path().apply { moveTo(0f, -5f); lineTo(0f, .5f); lineTo(4f, 3f) }, pen)
                }
                2 -> {
                    c.drawPath(Path().apply {
                        moveTo(0f, 10f)
                        cubicTo(-10f, 0f, -8f, -10f, 0f, -10f)
                        cubicTo(8f, -10f, 10f, 0f, 0f, 10f)
                        close()
                    }, pen)
                    c.drawCircle(0f, -3f, 2.4f, full)
                }
                3 -> {
                    c.drawRoundRect(RectF(-8f, -1.5f, 8f, 9.5f), 2.5f, 2.5f, pen)
                    c.drawPath(Path().apply { moveTo(-5f, -1.5f); lineTo(-5f, -4.5f); arcTo(RectF(-5f, -9.5f, 5f, .5f), 180f, 180f); lineTo(5f, -1.5f) }, pen)
                    c.drawCircle(0f, 4f, 1.6f, full)
                }
                else -> listOf(-6f to 3f, 0f to -4f, 6f to 2f).forEach { (y, x) ->
                    c.drawLine(-9f, y, x - 2.6f, y, pen)
                    c.drawLine(x + 2.6f, y, 9f, y, pen)
                    c.drawCircle(x, y, 2.6f, pen)
                }
            }
        }
    }
}
