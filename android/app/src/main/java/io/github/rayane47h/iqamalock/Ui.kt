package io.github.rayane47h.iqamalock

import android.animation.ValueAnimator
import android.content.Context
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.content.res.ColorStateList
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.accessibility.AccessibilityNodeInfo
import android.view.animation.DecelerateInterpolator
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import java.time.Instant
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

class Palette(
    val bg: Int, val ink: Int, val soft: Int, val line: Int, val panel: Int, val teal: Int, val onTeal: Int,
    val strong: Int, val coral: Int, val onCoral: Int, val off: Int, val empty: Int, val warnBg: Int, val warnInk: Int,
    val bar: Int, val dark: Boolean,
)

private val LIGHT = Palette(0xffffff, 0x12282c, 0x55696d, 0xd9e4e3, 0xeef5f4, 0x0f7c86, 0xffffff, 0x0b4f59,
    0xc9402d, 0xffffff, 0x8fa3a4, 0xdbe6e5, 0xfbe9e5, 0x6d2015, 0xf6faf9, false)
private val DARK = Palette(0x0c191c, 0xe4f0ef, 0x9ab2b3, 0x20353a, 0x13262a, 0x2fb0b4, 0x04191b, 0x8fdcd9,
    0xe8684f, 0x2a0c06, 0x4b6468, 0x1c3035, 0x3a1d18, 0xffcabe, 0x102125, true)

const val MATCH = ViewGroup.LayoutParams.MATCH_PARENT
const val WRAP = ViewGroup.LayoutParams.WRAP_CONTENT

/** Colours, letters and small building blocks for one look of the app. */
class Ui(val context: Context, val store: Store) {
    val t = Texts(store.language)
    val dp = context.resources.displayMetrics.density
    private val systemDark = context.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK ==
        Configuration.UI_MODE_NIGHT_YES
    val c = if (store.theme == "dark" || store.theme == "auto" && systemDark) DARK else LIGHT
    /** Off when chosen here, or when animations are off in the phone's own settings. */
    val moves = store.animations && ValueAnimator.areAnimatorsEnabled()
    val regular = font(context, if (t.rtl) "IBMPlexSansArabic-Regular" else "IBMPlexSans-Regular")
    val bold = font(context, if (t.rtl) "IBMPlexSansArabic-SemiBold" else "IBMPlexSans-SemiBold")
    val naskh = font(context, "NotoNaskhArabic-Regular")
    val quran = font(context, "AmiriQuran-Regular")

    companion object {
        private val fonts = HashMap<String, Typeface>()
        fun font(context: Context, name: String) =
            fonts.getOrPut(name) { Typeface.createFromAsset(context.applicationContext.assets, "fonts/$name.ttf") }
    }

    fun px(v: Number) = (v.toFloat() * dp + .5f).toInt()

    fun text(value: String, size: Number = 16, heavy: Boolean = false, rgb: Int = c.ink) = TextView(context).apply {
        text = value
        textSize = size.toFloat()
        typeface = if (heavy) bold else regular
        setTextColor(tint(rgb))
        textAlignment = View.TEXT_ALIGNMENT_VIEW_START
        includeFontPadding = false
        setLineSpacing(0f, 1.18f)
    }

    fun rounded(rgb: Int, radius: Number = 14, border: Int? = null) = GradientDrawable().apply {
        setColor(tint(rgb))
        cornerRadius = radius.toFloat() * dp
        if (border != null) setStroke(px(1.5), tint(border))
    }

    fun touch(shape: GradientDrawable, rgb: Int = c.ink) =
        RippleDrawable(ColorStateList.valueOf(tint(rgb, .16f)), shape, shape)

    enum class Kind { FILLED, PLAIN, DANGER }

    fun button(value: String, kind: Kind = Kind.FILLED, action: () -> Unit) =
        text(value, 16, true, when (kind) { Kind.FILLED -> c.onTeal; Kind.PLAIN -> c.strong; Kind.DANGER -> c.onCoral }).apply {
            gravity = Gravity.CENTER
            textAlignment = View.TEXT_ALIGNMENT_CENTER
            minHeight = px(48)
            setPadding(px(18), px(10), px(18), px(10))
            background = touch(when (kind) {
                Kind.FILLED -> rounded(c.teal, 12)
                Kind.PLAIN -> rounded(c.bg, 12, c.off)
                Kind.DANGER -> rounded(c.coral, 12)
            }, if (kind == Kind.PLAIN) c.ink else 0xffffff)
            asButton(this)
            setOnClickListener { action() }
        }

    fun asButton(v: View) {
        v.isFocusable = true
        v.accessibilityDelegate = object : View.AccessibilityDelegate() {
            override fun onInitializeAccessibilityNodeInfo(host: View, info: AccessibilityNodeInfo) {
                super.onInitializeAccessibilityNodeInfo(host, info)
                info.className = "android.widget.Button"
            }
        }
    }

    fun column(gap: Number = 0) = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        spaced(gap)
    }

    fun row(gap: Number = 0) = LinearLayout(context).apply {
        gravity = Gravity.CENTER_VERTICAL
        spaced(gap)
    }

    private fun LinearLayout.spaced(gap: Number) {
        if (gap.toFloat() == 0f) return
        dividerDrawable = GradientDrawable().apply { setSize(px(gap), px(gap)) }
        showDividers = LinearLayout.SHOW_DIVIDER_MIDDLE
    }

    /** A line on a settings page: title, hint and a control. */
    fun setting(title: String, hint: String, control: View) = column().apply {
        addView(row(14).apply {
            setPadding(0, px(14), 0, px(14))
            addView(column(3).apply {
                addView(text(title))
                if (hint.isNotEmpty()) addView(text(hint, 14, rgb = this@Ui.c.soft))
            }, LinearLayout.LayoutParams(0, WRAP, 1f))
            addView(control)
        })
        addView(rule())
    }

    fun rule() = View(context).apply {
        setBackgroundColor(tint(this@Ui.c.line))
        layoutParams = LinearLayout.LayoutParams(MATCH, px(1))
    }

    fun clock(at: Instant): String {
        val time = at.atZone(ZoneId.systemDefault())
        val pattern = if (android.text.format.DateFormat.is24HourFormat(context)) "H:mm" else "h:mm a"
        return "\u2066" + DateTimeFormatter.ofPattern(pattern, Locale.ENGLISH).format(time) + "\u2069"
    }

    /** "Locks 12:09 to 12:24 PM" */
    fun locks(lock: Lock): String {
        var start = clock(lock.start)
        val end = clock(lock.end)
        if (start.takeLast(3) == end.takeLast(3) && 'M' in start) start = start.dropLast(4) + "\u2069"
        return t("locks", "start" to start, "end" to end)
    }

    /** "29 December, 13:05" in the app's language. */
    fun date(at: ZonedDateTime): String {
        val locale = if (t.rtl) Locale.forLanguageTag("ar-DZ-u-nu-latn") else Locale.forLanguageTag(t.language)
        return DateTimeFormatter.ofPattern("d MMMM", locale).format(at) + ", " + clock(at.toInstant())
    }
}

/** Run `step` from 0 to 1. Jumps to the end when movement is off. */
fun animate(moves: Boolean, ms: Long, done: () -> Unit = {}, step: (Float) -> Unit): ValueAnimator? {
    if (!moves) {
        step(1f)
        done()
        return null
    }
    return ValueAnimator.ofFloat(0f, 1f).apply {
        duration = ms
        interpolator = DecelerateInterpolator(1.8f)
        addUpdateListener { step(it.animatedValue as Float) }
        addListener(object : android.animation.AnimatorListenerAdapter() {
            override fun onAnimationEnd(animation: android.animation.Animator) = done()
        })
        start()
    }
}

class Toggle(private val ui: Ui, on: Boolean, name: String, private val changed: (Boolean) -> Unit) : View(ui.context) {
    private var f = if (on) 1f else 0f
    var on = on
        private set

    init {
        contentDescription = name
        isFocusable = true
        setOnClickListener {
            this.on = !this.on
            val from = f
            val to = if (this.on) 1f else 0f
            animate(ui.moves, 180) { s ->
                f = from + (to - from) * s
                invalidate()
            }
            changed(this.on)
        }
    }

    override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
        super.onInitializeAccessibilityNodeInfo(info)
        info.className = "android.widget.Switch"
        info.isCheckable = true
        @Suppress("DEPRECATION")
        info.isChecked = on
    }

    override fun onMeasure(w: Int, h: Int) = setMeasuredDimension(ui.px(52), ui.px(48))

    override fun onDraw(c: Canvas) {
        val top = height / 2f - 15 * ui.dp
        val low = height / 2f + 15 * ui.dp
        c.drawRoundRect(0f, top, width.toFloat(), low, 15 * ui.dp, 15 * ui.dp,
            fill(mix(ui.c.off, ui.c.teal, f), if (isEnabled) 1f else .45f))
        val d = 12 * ui.dp
        val at = if (layoutDirection == LAYOUT_DIRECTION_RTL) 1 - f else f
        c.drawCircle(15 * ui.dp + at * (width - 30 * ui.dp), height / 2f, d, fill(0xffffff))
    }
}

/** [-] 15 min [+] */
fun stepper(ui: Ui, key: String, step: Int, name: String, sign: Boolean = false, changed: () -> Unit): View {
    val store = ui.store
    val limits = Store.LIMITS.getValue(key.substringAfterLast('.'))
    val label = ui.text("", 16).apply {
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        minWidth = ui.px(66)
    }
    val keys = ArrayList<View>()
    fun show() {
        val v = store.number(key)
        label.text = "\u2066${if (sign && v > 0) "+$v" else "$v"}\u2069 ${ui.t["min"]}"
        keys[0].isEnabled = v > limits.first && !store.strict()
        keys[1].isEnabled = v < limits.last && !store.strict()
        keys.forEach { it.alpha = if (it.isEnabled) 1f else .4f }
    }
    for ((sym, way) in listOf("\u2212" to -1, "+" to 1)) {
        keys += ui.text(sym, 21, true, ui.c.strong).apply {
            gravity = Gravity.CENTER
            textAlignment = View.TEXT_ALIGNMENT_CENTER
            background = ui.touch(ui.rounded(mix(ui.c.panel, ui.c.teal, .13f), 11))
            contentDescription = "$name $sym"
            ui.asButton(this)
            setOnClickListener {
                store.setNumber(key, store.number(key) + way * step)
                show()
                changed()
            }
        }
    }
    show()
    return ui.row(2).apply {
        addView(keys[0], ui.px(44), ui.px(44))
        addView(label)
        addView(keys[1], ui.px(44), ui.px(44))
    }
}

/** Draws every frame while it can be seen and movement is on. */
abstract class LiveView(context: Context, private val moves: Boolean) : View(context) {
    private val born = System.nanoTime()
    /** Seconds since the view was made; stands still when movement is off. */
    protected val clock get() = if (moves) (System.nanoTime() - born) / 1e9f else 0f

    abstract fun frame(c: Canvas)

    final override fun onDraw(c: Canvas) {
        frame(c)
        if (moves && isShown) postInvalidateDelayed(26)      // about 30 pictures a second
    }

    override fun onVisibilityAggregated(isVisible: Boolean) {
        super.onVisibilityAggregated(isVisible)
        if (isVisible) invalidate()
    }
}

fun FrameLayout.fillWith(v: View) = addView(v, FrameLayout.LayoutParams(MATCH, MATCH))
