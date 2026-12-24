package io.github.rayane47h.iqamalock

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.os.SystemClock
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.util.TypedValue
import android.view.ActionMode
import android.view.Gravity
import android.view.KeyEvent
import android.view.Menu
import android.view.MenuItem
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView

/** The full-screen prayer lock. */
@SuppressLint("ViewConstructor")
class LockView(
    private val ui: Ui, private val session: Session, title: String, private val bar: Int,
    private val leave: () -> Unit, private val dial: (String) -> String?,
    private val answer: () -> Unit, private val end: () -> Unit,
) : FrameLayout(ui.context) {
    private val t = ui.t
    private val white = 0xffffff
    private val picture = Picture()
    private val column = ui.column()
    private val count = centred("", 62, true)
    private val names = ui.column()
    private val verse = ui.column(8)
    private val form = ui.column(12)
    private val foot = ui.row()
    private val line: EditText
    private val arabic: TextView
    private val meaning: TextView
    private val name: TextView
    private val second: TextView
    private val opens: TextView
    private val gap = View(ui.context)
    private val call: TextView
    private val exit: TextView
    private val between = View(ui.context)
    private var state = Phone.State.FREE
    // The number pad
    private val pad = ui.column(8)
    private val digits: TextView
    private val said: TextView
    private val keys = ArrayList<View>()
    private var number = ""
    private var big = 62f

    private inner class Picture : LiveView(ui.context, ui.moves) {
        private var scene: LockScene? = null

        override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) {
            if (w == 0 || h == 0) return
            val s = LockScene(w, h, session.prayer, ui.dp, (bar + ui.px(70)).toFloat())
            scene = s
            this@LockView.post { place(s) }
        }

        override fun frame(c: Canvas) {
            val left = (session.ends - SystemClock.elapsedRealtime()).coerceAtLeast(0)
            scene?.draw(c, clock + 2, 1 - left.toFloat() / session.total)
        }
    }

    /** Everything here has a fixed size: the phone's larger letters would push the verse off the screen. */
    private fun TextView.letters(v: Float) = setTextSize(TypedValue.COMPLEX_UNIT_PX, v * ui.dp)

    private fun centred(value: String, size: Number, heavy: Boolean = false) = ui.text(value, size, heavy, white).apply {
        letters(size.toFloat())
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        gravity = Gravity.CENTER
    }

    init {
        layoutDirection = if (t.rtl) View.LAYOUT_DIRECTION_RTL else View.LAYOUT_DIRECTION_LTR
        isFocusableInTouchMode = true
        isClickable = true
        fillWith(picture)

        name = centred(Texts.ARABIC_NAMES.getValue(title), 44).apply {
            typeface = ui.naskh
            includeFontPadding = true
        }
        names.addView(name)
        second = centred(t[title], 20, true)
        if (t.rtl) second.visibility = View.GONE
        names.addView(second)
        column.addView(names)
        column.addView(count)
        opens = centred(t("opens_at", "time" to ui.clock(session.closes)), 16)
        column.addView(opens)
        column.addView(gap, LinearLayout.LayoutParams(1, ui.px(22)))

        val (ayah, ref) = Texts.VERSES.getValue(session.prayer)
        // The number of the ayah stands in its own sign at the end.
        val number = ref.substringAfter(':').map { '\u0660' + (it - '0') }.joinToString("")
        // Older Android versions can't put it inside; they get the ayah alone, the number is in the line below.
        val pen = android.graphics.Paint().apply { typeface = ui.quran; textSize = 100f }
        val joins = pen.measureText("\u06dd$number") < pen.measureText("\u06dd") + pen.measureText(number) * .5f
        arabic = centred(if (joins) "$ayah\u00a0\u06dd$number" else ayah, 27).apply {
            typeface = ui.quran
            includeFontPadding = true
            setLineSpacing(0f, 1f)
            textDirection = View.TEXT_DIRECTION_RTL
            textLocale = java.util.Locale("ar")
        }
        verse.addView(arabic)
        meaning = centred(t["m_" + session.prayer], 15)
        if (meaning.text.isEmpty()) meaning.visibility = View.GONE
        verse.addView(meaning)
        verse.addView(centred(t("quran", "ref" to "\u2066$ref\u2069"), 13).apply { alpha = .85f })
        column.addView(verse)

        line = EditText(ui.context).apply {
            typeface = ui.regular
            letters(17f)
            setTextColor(tint(0x12282c))
            background = ui.rounded(white, 12)
            gravity = Gravity.CENTER
            setPadding(ui.px(12), ui.px(12), ui.px(12), ui.px(12))
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS or
                InputType.TYPE_TEXT_FLAG_MULTI_LINE
            isLongClickable = false
            val nothing = object : ActionMode.Callback {        // it has to be typed: no paste
                override fun onCreateActionMode(m: ActionMode, menu: Menu) = false
                override fun onPrepareActionMode(m: ActionMode, menu: Menu) = false
                override fun onActionItemClicked(m: ActionMode, item: MenuItem) = false
                override fun onDestroyActionMode(m: ActionMode) = Unit
            }
            customSelectionActionModeCallback = nothing
            customInsertionActionModeCallback = nothing
        }
        val open = ui.button(t["em_open"], Ui.Kind.DANGER) { if (right()) leave() }.apply { isEnabled = false; alpha = .5f }
        line.addTextChangedListener(object : TextWatcher {
            override fun afterTextChanged(s: Editable) {
                open.isEnabled = right()
                open.alpha = if (open.isEnabled) 1f else .5f
            }
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
        })
        form.addView(centred(t["em_title"], 20, true))
        form.addView(centred(t["em_text"], 15))
        form.addView(centred(t["em_sentence"], 17, true))
        form.addView(line)
        form.addView(ui.row().apply {
            gravity = Gravity.CENTER
            addView(open)
            addView(View(ui.context), LinearLayout.LayoutParams(ui.px(10), 1))
            addView(glass(t["em_back"]) { show(null) })
        })
        form.visibility = View.GONE
        column.addView(form)

        digits = centred("", 28, true).apply { minHeight = ui.px(40); textDirection = View.TEXT_DIRECTION_LTR; maxLines = 1 }
        said = centred(t["dial_type"], 14)
        pad.layoutDirection = View.LAYOUT_DIRECTION_LTR
        pad.addView(digits)
        pad.addView(said)
        for (line in listOf("123", "456", "789", "*0#")) pad.addView(ui.row(8).apply {
            for (c in line) addView(glass(if (c == '0') "0 +" else "$c") { type(c) }.apply {
                letters(21f)
                setPadding(0, 0, 0, 0)
                contentDescription = "$c"
                if (c == '0') setOnLongClickListener { type('+'); true }
                keys += this
            }, LinearLayout.LayoutParams(0, ui.px(50), 1f))
        })
        pad.addView(ui.row(8).apply {
            fun wide(v: TextView) = addView(v.apply { setPadding(ui.px(4), 0, ui.px(4), 0); letters(15f); keys += this }, LinearLayout.LayoutParams(0, ui.px(50), 1f))
            wide(glass(t["em_back"]) { show(null) })
            wide(glass(t["dial_del"]) { number = number.dropLast(1); digits.text = number })
            wide(glass(t["dial"]) { ring() }.apply { background = ui.touch(ui.rounded(0x1f8a4c, 12), white) })
        })
        pad.visibility = View.GONE
        column.addView(pad)
        addView(column, LayoutParams(MATCH, WRAP, Gravity.CENTER_HORIZONTAL or Gravity.TOP))

        foot.gravity = Gravity.CENTER
        call = glass(t["call"]) {
            when (state) {
                Phone.State.FREE -> show(pad)
                Phone.State.RINGING -> answer()
                Phone.State.TALKING -> end()
            }
        }
        foot.addView(call)
        foot.addView(between, LinearLayout.LayoutParams(ui.px(12), 1))
        exit = glass(t["emergency"]) { if (state == Phone.State.RINGING) end() else show(form) }
        foot.addView(exit)
        if (!ui.store.emergencyExit) exit.visibility = View.GONE
        addView(foot, LayoutParams(MATCH, WRAP, Gravity.BOTTOM))
        if (ui.moves) {
            alpha = 0f
            animate().alpha(1f).setDuration(600).start()
        }
        tick()
    }

    private fun type(c: Char) {
        if (number.length >= 20) return
        number += c
        digits.text = number
        said.text = " "
    }

    private fun ring() {
        if (number.isEmpty()) return
        val problem = dial(number)
        said.text = t[problem ?: "dial_ing"]
    }

    private fun right() = Texts.matches(line.text.toString(), t["em_sentence"])

    private fun glass(value: String, action: () -> Unit): TextView = ui.text(value, 16, false, white).apply {
        letters(16f)
        gravity = Gravity.CENTER
        textAlignment = View.TEXT_ALIGNMENT_CENTER
        minHeight = ui.px(48)
        setPadding(ui.px(20), ui.px(10), ui.px(20), ui.px(10))
        background = ui.touch(ui.rounded(0, 12).apply { setColor(tint(white, .16f)) }, white)
        ui.asButton(this)
        setOnClickListener { action() }
    }

    private fun place(s: LockScene) {
        val w = (s.opening.width() * .84f).toInt()
        (column.layoutParams as LayoutParams).run {
            width = w
            topMargin = (s.opening.top + height0() * .17f).toInt()
        }
        (foot.layoutParams as LayoutParams).bottomMargin =
            bar + ((height - bar - s.opening.bottom - ui.px(48)) / 2).toInt().coerceAtLeast(ui.px(8))
        column.requestLayout()
        foot.requestLayout()
        // The number pad has to end above the lower edge of the arch, on small screens too.
        val space = s.opening.bottom - (column.layoutParams as LayoutParams).topMargin - ui.px(60 + 40 + 24 + 6 * 8)
        for (k in keys) k.layoutParams.height = (space / 5).toInt().coerceIn(ui.px(34), ui.px(54))
        fit(w, (s.opening.bottom - s.opening.width() * .25f - (column.layoutParams as LayoutParams).topMargin).toInt())
    }

    /** Make the letters smaller, step by step, until the whole verse is above the mosques. */
    private fun fit(w: Int, room: Int) {
        fun fits(k: Float, side: Float): Boolean {
            arabic.letters(27 * k)
            arabic.setPadding(0, (ui.dp * 6 * k).toInt(), 0, 0)
            meaning.letters(15 * k.coerceAtLeast(.8f))
            name.letters(44 * side)
            big = 62 * side
            opens.letters(16 * side.coerceAtLeast(.75f))
            gap.layoutParams.height = ui.px(22 * side * side)
            if (names.visibility == View.VISIBLE) count.letters(big)
            column.measure(MeasureSpec.makeMeasureSpec(w, MeasureSpec.EXACTLY), MeasureSpec.UNSPECIFIED)
            return column.measuredHeight <= room
        }
        val steps = listOf(1.1f, 1f, .94f, .88f, .82f, .76f, .7f, .64f)
        if (steps.any { fits(it, (it + .06f).coerceAtMost(1f)) }) return
        meaning.visibility = View.GONE          // a very small screen: the ayah itself comes first
        second.visibility = View.GONE
        (steps + listOf(.58f, .52f, .46f)).any { fits(it, it * .8f) }
    }

    private fun height0() = height.toFloat()

    /** Shows the emergency form or the number pad in place of the verse, or neither. */
    private fun show(panel: View?) {
        val on = panel != null
        line.setText("")
        number = ""
        digits.text = ""
        said.text = t["dial_type"]
        for (p in listOf(form, pad)) p.visibility = if (p === panel) View.VISIBLE else View.GONE
        for (v in listOf(names, verse, foot)) v.visibility = if (on) View.GONE else View.VISIBLE
        count.letters(if (on) 40f else big)
        val board = context.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        if (panel === form) {
            line.requestFocus()
            line.postDelayed({ board.showSoftInput(line, 0) }, 150)
        } else {
            board.hideSoftInputFromWindow(windowToken, 0)
            requestFocus()
        }
    }

    fun tick(now: Phone.State = Phone.State.FREE) {
        if (now != state) {
            state = now
            if (pad.visibility == View.VISIBLE) show(null)
            val ring = now == Phone.State.RINGING
            call.text = t[if (ring) "answer" else if (now == Phone.State.TALKING) "hang_up" else "call"]
            call.background = ui.touch(when (now) {
                Phone.State.FREE -> ui.rounded(0, 12).apply { setColor(tint(white, .16f)) }
                Phone.State.RINGING -> ui.rounded(0x1f8a4c, 12)
                Phone.State.TALKING -> ui.rounded(0xc9402d, 12)
            }, white)
            exit.text = t[if (ring) "decline" else "emergency"]
            exit.visibility = if (ring || ui.store.emergencyExit) View.VISIBLE else View.GONE
        }
        val left = ((session.ends - SystemClock.elapsedRealtime()) + 999).coerceAtLeast(0) / 1000
        val value = "\u2066%d:%02d\u2069".format(java.util.Locale.ENGLISH, left / 60, left % 60)
        if (count.text.toString() != value) {
            count.text = value
            if (!ui.moves) picture.invalidate()
        }
    }

    /** The back key only closes the emergency form and the number pad. */
    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.keyCode == KeyEvent.KEYCODE_BACK) {
            if (event.action == KeyEvent.ACTION_UP && names.visibility != View.VISIBLE) show(null)
            return true
        }
        return super.dispatchKeyEvent(event)
    }
}
