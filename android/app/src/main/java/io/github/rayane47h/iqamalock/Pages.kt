package io.github.rayane47h.iqamalock

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.time.Instant
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.TextStyle
import java.util.Locale
import java.util.concurrent.Executors

abstract class Page(protected val home: MainActivity, title: String?) {
    protected val ui = home.ui
    protected val t = ui.t
    protected val store = home.store
    protected val body = ui.column()
    val view = ScrollView(home).apply {
        isVerticalScrollBarEnabled = false
        isFillViewport = true
        setBackgroundColor(tint(ui.c.bg))
        addView(body, FrameLayout.LayoutParams(MATCH, WRAP))
    }
    protected val strict = store.strict()

    init {
        if (title != null) {
            body.setPadding(ui.px(20), home.statusHeight + ui.px(22), ui.px(20), ui.px(28))
            body.addView(ui.text(title, 28, true).apply { setPadding(0, 0, 0, ui.px(10)) })
        }
    }

    open fun refresh() = Unit

    protected fun space(size: Number) = body.addView(View(home), LinearLayout.LayoutParams(1, ui.px(size)))
    protected fun soft(value: String, size: Number = 15) = ui.text(value, size, rgb = ui.c.soft)

    /** On pages with settings: say why they can't be changed. */
    protected fun lockedNotice() {
        if (!strict) return
        body.addView(ui.text(t("strict_blocked", "date" to strictDate()), 15, rgb = ui.c.warnInk).apply {
            background = ui.rounded(ui.c.warnBg)
            setPadding(ui.px(16), ui.px(12), ui.px(16), ui.px(12))
        })
        space(10)
    }

    protected fun strictDate(end: Long = store.strictEnd) =
        ui.date(Instant.ofEpochMilli(end).atZone(ZoneId.systemDefault()))

    /** A button that shows the present choice and opens the list. */
    protected fun choice(title: String, names: List<String>, now: Int, free: Boolean = false, pick: (Int, View) -> Unit): View {
        lateinit var b: TextView
        b = ui.button(names[now], Ui.Kind.PLAIN) {
            AlertDialog.Builder(home, if (ui.c.dark) android.R.style.Theme_Material_Dialog_Alert else android.R.style.Theme_Material_Light_Dialog_Alert)
                .setTitle(title)
                .setSingleChoiceItems(names.toTypedArray(), now) { d, i ->
                    d.dismiss()
                    if (i != now) pick(i, b)
                }.setNegativeButton(t["cancel"], null).show()
        }
        b.maxWidth = ui.px(190)
        if (strict && !free) {
            b.isEnabled = false
            b.alpha = .45f
        }
        return b
    }

    protected fun toggle(on: Boolean, name: String, free: Boolean = false, changed: (Boolean) -> Unit) =
        Toggle(ui, on, name, changed).apply { isEnabled = free || !strict }
}

/** The living sky with the next lock written on it. */
@SuppressLint("ViewConstructor")
class SkyView(private val home: MainActivity, opening: Boolean) : LiveView(home, home.ui.moves) {
    private val ui = home.ui
    private val scene = Scene(ui.dp)
    private val plan = Plan(home.store)
    private var day: LocalDate? = null
    private var marks = DEFAULT_MARKS
    private var opening = opening && ui.moves
    private val lines = arrayOf("", "", "")
    private val letters = Paint(Paint.ANTI_ALIAS_FLAG).apply { setShadowLayer(ui.dp * 3, 0f, ui.dp, tint(0x001820, .5f)) }

    fun say(small: String, big: String, note: String) {
        lines[0] = small
        lines[1] = big
        lines[2] = note
        val all = lines.filter { it.isNotEmpty() }.joinToString(", ")
        if (contentDescription != all) contentDescription = all
        invalidate()
    }

    private fun moment(seconds: Float): Double {
        val today = LocalDate.now()
        if (day != today) {
            marks = plan.marks(today)
            day = today
        }
        if (home.store.city == null && ui.moves) return 6 + seconds * .8      // no city yet: days pass by
        val now = LocalTime.now().toSecondOfDay() / 3600.0
        if (!opening) return now
        if (seconds >= OPENING) {
            opening = false
            return now
        }
        val f = 1 - Math.pow(1 - seconds / OPENING, 3.0)      // the last hours pass by quickly
        return now - 15 * (1 - f)
    }

    override fun frame(c: Canvas) {
        val r = RectF(0f, 0f, width.toFloat(), height.toFloat())
        scene.banner(c, r, skyAt(moment(clock), marks), clock + 3, ui.t.rtl)
        val rtl = ui.t.rtl
        letters.textAlign = if (rtl) Paint.Align.RIGHT else Paint.Align.LEFT
        val x = if (rtl) width - ui.dp * 22 else ui.dp * 22
        var y = home.statusHeight + ui.dp * 40
        for ((i, value) in lines.withIndex()) {
            letters.typeface = if (i == 1) ui.bold else ui.regular
            letters.textSize = ui.dp * when (i) { 0 -> 17; 1 -> 42; else -> 15 }
            letters.color = tint(0xffffff)
            val room = width - ui.dp * 44
            if (letters.measureText(value) > room) letters.textSize *= room / letters.measureText(value)
            c.drawText(value, x, y, letters)
            y += ui.dp * if (i == 0) 44 else 28
        }
    }

    private companion object { const val OPENING = 3.4 }
}

class TodayPage(home: MainActivity) : Page(home, null) {
    private val plan = Plan(store)
    private val sky = SkyView(home, home.firstLook)
    private val rows = HashMap<String, Row>()
    private val setup = ui.column()
    private val summary = soft("")
    private val week = WeekView(ui)
    private var allowed = ""

    private class Row(val frame: View, val name: TextView, val time: TextView, val note: TextView)

    init {
        home.firstLook = false
        body.addView(sky, LinearLayout.LayoutParams(MATCH, home.statusHeight + ui.px(330)))
        val inside = ui.column().apply { setPadding(ui.px(16), ui.px(14), ui.px(16), ui.px(28)) }
        body.addView(inside)
        inside.addView(setup)
        val city = store.city
        if (city == null) inside.addView(ui.button(t["set_city"]) { home.open(2) })
        else inside.addView(soft(t("current_city", "city" to "\u2068${city.name}\u2069"), 14).apply { setPadding(ui.px(6), 0, ui.px(6), ui.px(6)) })
        for (p in PRAYERS) {
            val name = ui.text(t[p], 17, true)
            val time = ui.text("", 18, true)
            val note = soft("", 13.5)
            val frame = ui.row(12).apply {
                setPadding(ui.px(8), ui.px(7), ui.px(8), ui.px(7))
                addView(ImageView(home).apply { setImageBitmap(Scene.small(ui.px(42), p, ui.dp)) }, ui.px(42), ui.px(42))
                addView(ui.column(3).apply {
                    addView(name)
                    addView(note)
                }, LinearLayout.LayoutParams(0, WRAP, 1f))
                addView(time)
                addView(toggle(store.enabled(p), t[p]) {
                    store.setEnabled(p, it)
                    home.changed()
                    refresh()
                })
            }
            rows[p] = Row(frame, name, time, note)
            inside.addView(frame)
        }
        inside.addView(ui.text(t["week"], 18, true).apply { setPadding(ui.px(6), ui.px(24), ui.px(6), ui.px(4)) })
        inside.addView(summary.apply { setPadding(ui.px(6), 0, ui.px(6), ui.px(10)) })
        inside.addView(week, LinearLayout.LayoutParams(MATCH, ui.px(124)))
    }

    private fun showSetup() {
        val state = "${home.mayCover()}${home.mayNotify()}${home.mayRun()}${home.mayCall()}"
        if (state == allowed) return
        allowed = state
        setup.removeAllViews()
        if (home.mayCover() && home.mayNotify() && home.mayRun() && home.mayCall()) return
        val box = ui.column(4).apply {
            background = ui.rounded(if (home.mayCover()) ui.c.panel else ui.c.warnBg)
            setPadding(ui.px(16), ui.px(14), ui.px(16), ui.px(10))
        }
        val ink = if (home.mayCover()) ui.c.ink else ui.c.warnInk
        box.addView(ui.text(t["setup_title"], 18, true, ink))
        fun need(title: String, hint: String, allow: () -> Unit) = box.addView(ui.row(12).apply {
            setPadding(0, ui.px(8), 0, ui.px(8))
            addView(ui.column(2).apply {
                addView(ui.text(title, 16, rgb = ink))
                addView(ui.text(hint, 14, rgb = ink).apply { alpha = .85f })
            }, LinearLayout.LayoutParams(0, WRAP, 1f))
            addView(ui.button(t["allow"]) { allow() })
        })
        if (!home.mayCover()) {
            need(t["setup_overlay"], t["setup_overlay_hint"]) { home.allowCover() }
            if (android.os.Build.VERSION.SDK_INT >= 33) {
                box.addView(ui.text(t["setup_grey"], 14, rgb = ink))
                box.addView(ui.button(t["open_info"], Ui.Kind.PLAIN) { home.openInfo() }, LinearLayout.LayoutParams(WRAP, WRAP).apply {
                    topMargin = ui.px(8)
                    bottomMargin = ui.px(6)
                })
            }
        }
        if (!home.mayCall()) need(t["setup_phone"], t["setup_phone_hint"]) { home.allowCalls() }
        if (!home.mayNotify()) need(t["setup_notify"], t["setup_notify_hint"]) { home.allowNotify() }
        if (!home.mayRun()) need(t["setup_battery"], t["setup_battery_hint"]) { home.allowRunning() }
        setup.addView(box, LinearLayout.LayoutParams(MATCH, WRAP).apply { bottomMargin = ui.px(14) })
    }

    override fun refresh() {
        showSetup()
        val now = Instant.now()
        val today = LocalDate.now()
        val coming = plan.upcoming(now)
        val next = coming.firstOrNull()
        when {
            store.city == null -> sky.say("", t["set_city"], "")
            next == null -> sky.say("", t["nothing"], t["nothing_hint"])
            else -> {
                val minutes = maxOf(0, (next.start.epochSecond - now.epochSecond + 59) / 60)
                val left = if (minutes >= 60) "${minutes / 60} ${t["h"]} ${minutes % 60} ${t["min"]}" else "$minutes ${t["min"]}"
                val day = LocalDate.parse(next.id.substringBefore('/'))
                val note = ui.locks(next) +
                    if (day > today) " (${t["tomorrow"]})" else ""
                sky.say(t("next_lock", "prayer" to t[next.title]), t("in_time", "time" to left), note)
            }
        }
        for (lock in plan.day(today)) {
            val row = rows.getValue(lock.prayer)
            fun TextView.put(v: String) { if (text.toString() != v) text = v }
            row.name.put(t[lock.title])
            row.time.put(ui.clock(lock.adhan))
            row.note.put(if (store.enabled(lock.prayer)) ui.locks(lock) else t["no_lock"])
            val mark = lock.id == next?.id
            if (row.frame.tag != mark) {
                row.frame.tag = mark
                row.frame.background = if (mark) ui.rounded(ui.c.panel) else null
            }
        }
        val history = store.history()
        val days = (6L downTo 0L).map { today.minusDays(it) }
        val results = days.map { d -> PRAYERS.map { history["$d/$it"] } }
        week.show(days, results)
        val all = results.flatten().filterNotNull()
        summary.text = if (all.isEmpty()) t["week_empty"]
        else t("week_line", "kept" to all.count { it == "kept" }, "left" to all.count { it == "left" })
    }
}

/** Five bars for each of the last seven days. */
@SuppressLint("ViewConstructor")
class WeekView(private val ui: Ui) : View(ui.context) {
    private var names = emptyList<String>()
    private var results = emptyList<List<String?>>()
    private var f = 0f
    private val letters = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = Paint.Align.CENTER
        typeface = ui.regular
        textSize = ui.dp * 12
        color = tint(ui.c.soft)
    }

    init {
        animate(ui.moves, 1100) { f = it; invalidate() }
    }

    fun show(days: List<LocalDate>, new: List<List<String?>>) {
        val locale = Locale.forLanguageTag(ui.t.language)
        names = days.map { it.dayOfWeek.getDisplayName(TextStyle.SHORT, locale) }
        if (new != results) {
            results = new
            invalidate()
        }
    }

    override fun onDraw(c: Canvas) {
        val w = width / 7f
        val rtl = ui.t.rtl
        results.forEachIndexed { i, day ->
            val x = (if (rtl) 6 - i else i) * w
            c.drawText(names[i], x + w / 2, ui.dp * 12, letters)
            day.forEachIndexed { n, result ->
                val r = RectF(x + w * .12f, ui.dp * (24 + n * 19), x + w * .88f, ui.dp * (37 + n * 19))
                val round = ui.dp * 4
                c.drawRoundRect(r, round, round, fill(ui.c.empty))
                val grown = smooth(i * .09, i * .09 + .4, f.toDouble())
                if (result != null && grown > 0) {
                    if (rtl) r.left = r.right - r.width() * grown else r.right = r.left + r.width() * grown
                    c.drawRoundRect(r, round, round, fill(if (result == "kept") ui.c.teal else ui.c.coral))
                }
            }
        }
    }
}

class PrayersPage(home: MainActivity) : Page(home, home.ui.t["nav_prayers"]) {
    init {
        body.addView(soft(t["prayers_hint"]).apply { setPadding(0, 0, 0, ui.px(14)) })
        lockedNotice()
        PRAYERS.forEach { p -> body.addView(card(p), LinearLayout.LayoutParams(MATCH, WRAP).apply { bottomMargin = ui.px(10) }) }
        space(4)
        body.addView(ui.setting(t["friday"], "", stepper(ui, "friday", 5, t["friday"]) { home.changed() }))
        space(12)
        body.addView(soft(t["fix_hint"], 14))
    }

    /** One prayer; a tap opens its settings. */
    private fun card(p: String): View {
        val note = soft("", 14)
        fun say() {
            val lock = Plan(store).day(LocalDate.now()).find { it.prayer == p }
            note.text = when {
                lock == null -> "${store.number("$p.duration")} ${t["min"]}"
                store.enabled(p) -> ui.locks(lock)
                else -> t["no_lock"]
            }
        }
        say()
        val more = ui.column().apply {
            visibility = View.GONE
            for ((key, name, step) in listOf(Triple("delay", "col_after", 5), Triple("duration", "col_length", 5), Triple("correction", "col_fix", 1))) {
                addView(ui.row(10).apply {
                    setPadding(0, ui.px(6), 0, ui.px(6))
                    addView(ui.text(t[name]), LinearLayout.LayoutParams(0, WRAP, 1f))
                    addView(stepper(ui, "$p.$key", step, "${t[p]}, ${t[name]}", key == "correction") {
                        say()
                        home.changed()
                    })
                })
            }
        }
        val arrow = object : View(home) {
            override fun onDraw(c: Canvas) {
                val pen = stroke(ui.c.soft, 1f, ui.dp * 2)
                val s = ui.dp * 5
                c.drawLine(width / 2f - s, height / 2f - s / 2, width / 2f, height / 2f + s / 2, pen)
                c.drawLine(width / 2f, height / 2f + s / 2, width / 2f + s, height / 2f - s / 2, pen)
            }
        }
        val head = ui.row(12).apply {
            addView(ImageView(home).apply { setImageBitmap(Scene.small(ui.px(42), p, ui.dp)) }, ui.px(42), ui.px(42))
            addView(ui.column(3).apply {
                addView(ui.text(t[p], 18, true))
                addView(note)
            }, LinearLayout.LayoutParams(0, WRAP, 1f))
            addView(arrow, ui.px(28), ui.px(28))
            ui.asButton(this)
        }
        val box = ui.column(8).apply {
            background = ui.rounded(ui.c.panel, 16)
            setPadding(ui.px(14), ui.px(12), ui.px(14), ui.px(12))
            addView(head)
            addView(more)
        }
        head.setOnClickListener {
            val open = more.visibility == View.GONE
            if (open) {
                more.visibility = View.VISIBLE
                more.alpha = 0f
                more.measure(View.MeasureSpec.makeMeasureSpec(head.width, View.MeasureSpec.EXACTLY), View.MeasureSpec.UNSPECIFIED)
            }
            val full = if (open) more.measuredHeight else more.height
            animate(ui.moves, 260, {
                more.layoutParams.height = WRAP
                if (!open) more.visibility = View.GONE
                more.requestLayout()
            }) { f ->
                val g = if (open) f else 1 - f
                arrow.rotation = 180 * g
                more.alpha = g
                more.layoutParams.height = (full * g).toInt().coerceAtLeast(1)
                more.requestLayout()
            }
        }
        return box
    }
}

class CityPage(home: MainActivity) : Page(home, home.ui.t["nav_location"]) {
    private val results = ui.column()
    private val status = soft("")
    private var turn = 0

    init {
        lockedNotice()
        val city = store.city
        body.addView(ui.text(if (city == null) t["set_city"] else t("current_city", "city" to "\u2068${city.name}\u2069"), 19, true))
        val state = home.locating
        val about = if (state.isEmpty()) t[if (store.auto) "loc_auto" else "loc_hint"]
        else if (state == "found" && city != null) t("loc_found", "city" to "\u2068${city.name}\u2069",
            "country" to java.util.Locale("", city.country).getDisplayCountry(java.util.Locale(t.language)))
        else t["loc_$state"]
        // The answer to a tap has to be seen: a box of its own, in the size of normal text.
        if (state.isEmpty()) body.addView(soft(about).apply { setPadding(0, ui.px(4), 0, 0) })
        else {
            space(10)
            body.addView(ui.text(about, 17, true).apply {
                background = ui.rounded(ui.c.panel, 14, if (state == "found") ui.c.teal else ui.c.line)
                setPadding(ui.px(16), ui.px(14), ui.px(16), ui.px(14))
            })
        }
        space(14)
        if (state == "found") {
            body.addView(ui.button(t["loc_go"]) { home.open(0) })
            space(10)
        }
        val may = state != "wait"
        body.addView(ui.button(t["loc_btn"], if (state == "found") Ui.Kind.PLAIN else Ui.Kind.FILLED) { home.locate() }
            .apply { isEnabled = may; alpha = if (may) 1f else .5f })
        if (home.locating == "off" || home.locating == "denied") {
            space(10)
            body.addView(ui.button(t["loc_open"], Ui.Kind.PLAIN) { if (home.locating == "off") home.openLocation() else home.openInfo() })
        }
        space(22)
        body.addView(ui.text(t["loc_or"], 16, true))
        space(8)
        val search = EditText(home).apply {
            hint = t["search_city"]
            typeface = ui.regular
            textSize = 17f
            setTextColor(tint(ui.c.ink))
            setHintTextColor(tint(ui.c.soft))
            background = ui.rounded(ui.c.panel, 14, ui.c.off)
            setPadding(ui.px(16), ui.px(14), ui.px(16), ui.px(14))
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
            imeOptions = EditorInfo.IME_ACTION_SEARCH
            textAlignment = View.TEXT_ALIGNMENT_VIEW_START
            isEnabled = !strict
            addTextChangedListener(object : TextWatcher {
                override fun afterTextChanged(s: Editable) = find(s.toString())
                override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
                override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            })
        }
        body.addView(search)
        body.addView(status.apply { setPadding(ui.px(4), ui.px(10), 0, 0); visibility = View.GONE })
        body.addView(results)
        space(18)
        val names = METHODS.keys.toList()
        body.addView(ui.setting(t["method"], "", choice(t["method"], METHODS.values.map { it.name }, names.indexOf(store.method)) { i, _ ->
            store.method = names[i]
            home.changed()
            home.reopen()
        }))
        val code = Place.country(home)
        WORK.execute {
            val rows = Cities.load(home.applicationContext)
            if (state != "none" || strict || code.isEmpty()) return@execute
            val big = rows.filter { it.city.country == code }.take(8)
            view.post {
                if (turn != 0 || big.isEmpty()) return@post
                show(big)
                status.text = t["loc_pick"]
                status.visibility = View.VISIBLE
            }
        }
    }

    private fun find(text: String) {
        val mine = ++turn
        if (text.trim().length < 2) {
            results.removeAllViews()
            status.visibility = View.GONE
            return
        }
        if (results.childCount == 0) {
            status.text = t["loading"]
            status.visibility = View.VISIBLE
        }
        WORK.execute {
            if (mine != turn) return@execute
            val found = Cities.search(home.applicationContext, text)
            view.post { if (mine == turn) show(found) }
        }
    }

    private fun show(found: List<Cities.Row>) {
        results.removeAllViews()
        status.text = t["no_city"]
        status.visibility = if (found.isEmpty()) View.VISIBLE else View.GONE
        for (row in found) {
            results.addView(ui.column(2).apply {
                setPadding(ui.px(8), ui.px(11), ui.px(8), ui.px(11))
                background = ui.touch(ui.rounded(ui.c.bg, 10))
                ui.asButton(this)
                addView(ui.text(row.city.name, 17))
                addView(soft(row.countryName, 14))
                setOnClickListener {
                    val old = store.city
                    home.locating = ""
                    store.city = row.city
                    if (old == null || old.country != row.city.country) store.method = methodForCountry(row.city.country)
                    home.changed()
                    val keys = home.getSystemService(android.view.inputmethod.InputMethodManager::class.java)
                    keys.hideSoftInputFromWindow(view.windowToken, 0)
                    home.firstLook = true
                    home.open(0)
                }
            })
        }
    }

    private companion object { val WORK = Executors.newSingleThreadExecutor()!! }
}

class StrictPage(home: MainActivity) : Page(home, home.ui.t["strict_name"]) {
    private var days = 7
    private val confirm = ui.column(12)

    init {
        val on = store.strict()
        body.addView(ui.column(10).apply {
            background = ui.rounded(ui.c.panel, 16)
            setPadding(ui.px(18), ui.px(16), ui.px(18), ui.px(16))
            if (on) {
                addView(ui.text(t["strict_on"], 19, true))
                addView(ui.text(t("strict_until", "date" to strictDate()), 17, true, ui.c.teal))
            } else addView(ui.text(t["strict_title_off"], 19, true))
            addView(ui.text(t["strict_text"]))
            addView(soft(t[if (store.emergencyExit) "strict_note_exit" else "strict_note_noexit"]))
        })
        space(18)
        when {
            store.city == null -> {
                body.addView(ui.text(t["strict_need_city"]))
                space(12)
                body.addView(ui.button(t["set_city"]) { home.open(2) })
            }
            !home.mayCover() -> {
                body.addView(ui.text(t["lock_failed_text"]))
                space(12)
                body.addView(ui.button(t["allow"]) { home.allowCover() })
            }
            else -> choices(on)
        }
    }

    private fun choices(on: Boolean) {
        val now = System.currentTimeMillis()
        val all = listOf(1, 3, 7, 14, Store.MAX_STRICT_DAYS).filter { !on || now + it * 86_400_000L > store.strictEnd }
        if (all.isEmpty()) return
        days = if (7 in all) 7 else all.first()
        val chips = ArrayList<TextView>()
        val start = ui.button(t[if (on) "strict_extend" else "strict_start"]) { ask(true) }
        fun paint() = chips.forEachIndexed { i, b ->
            val mine = all[i] == days
            b.background = ui.touch(ui.rounded(if (mine) ui.c.teal else ui.c.bg, 12, if (mine) ui.c.teal else ui.c.off))
            b.setTextColor(tint(if (mine) ui.c.onTeal else ui.c.strong))
        }
        for (part in all.chunked(3)) {
            body.addView(ui.row(8).apply {
                for (n in part) {
                    val b = ui.button(t.days(n), Ui.Kind.PLAIN) {
                        days = n
                        paint()
                        ask(false)
                    }
                    chips += b
                    addView(b, LinearLayout.LayoutParams(0, WRAP, 1f))
                }
                repeat(3 - part.size) { addView(View(home), LinearLayout.LayoutParams(0, 1, 1f)) }
            })
            space(8)
        }
        paint()
        space(8)
        body.addView(start)
        confirm.visibility = View.GONE
        body.addView(confirm)
    }

    private fun ask(on: Boolean) {
        body.getChildAt(body.childCount - 2).visibility = if (on) View.GONE else View.VISIBLE
        confirm.visibility = if (on) View.VISIBLE else View.GONE
        if (!on) return
        confirm.removeAllViews()
        confirm.background = ui.rounded(ui.c.warnBg, 16)
        confirm.setPadding(ui.px(18), ui.px(16), ui.px(18), ui.px(16))
        val end = ZonedDateTime.now().plusDays(days.toLong())
        confirm.addView(ui.text(t("strict_confirm", "date" to ui.date(end)), 17, rgb = ui.c.warnInk))
        confirm.addView(ui.row(10).apply {
            addView(ui.button(t["strict_yes"], Ui.Kind.DANGER) {
                store.startStrict(days)
                home.changed()
                home.reopen()
            })
            addView(ui.button(t["cancel"], Ui.Kind.PLAIN) { ask(false) })
        })
        view.post { view.smoothScrollTo(0, body.height) }
    }
}

class SettingsPage(home: MainActivity) : Page(home, home.ui.t["nav_settings"]) {
    init {
        lockedNotice()
        val codes = Texts.LANGUAGES.keys.toList()
        body.addView(ui.setting(t["language"], "", choice(t["language"], Texts.LANGUAGES.values.toList(), codes.indexOf(t.language), true) { i, from ->
            home.changeLook(from) { store.language = codes[i] }
            home.changed()
        }))
        val themes = listOf("auto", "light", "dark")
        body.addView(ui.setting(t["theme"], "", choice(t["theme"], themes.map { t["theme_$it"] }, themes.indexOf(store.theme), true) { i, from ->
            home.changeLook(from) { store.theme = themes[i] }
        }))
        body.addView(ui.setting(t["animations"], t["animations_hint"], toggle(store.animations, t["animations"], true) {
            store.animations = it
            view.postDelayed({ home.build() }, 200)
        }))
        body.addView(ui.setting(t["warn"], t["warn_hint"], stepper(ui, "warn", 1, t["warn"]) { home.changed() }))
        body.addView(ui.setting(t["exit"], t["exit_hint"], toggle(store.emergencyExit, t["exit"]) { store.emergencyExit = it }))
        body.addView(ui.setting(t["test"], t["test_hint"], ui.button(t["test_btn"], Ui.Kind.PLAIN) {
            if (home.mayCover()) LockService.start(home, true) else home.allowCover()
        }))
        body.addView(ui.setting(t["report"], t["report_hint"], ui.button(t["report_btn"], Ui.Kind.PLAIN) { home.copyReport() }))
        space(16)
        body.addView(soft(t["calls_note"], 14))
        space(6)
        body.addView(soft("IqamaLock ${home.packageManager.getPackageInfo(home.packageName, 0).versionName}", 14).apply { gravity = Gravity.START })
    }
}
