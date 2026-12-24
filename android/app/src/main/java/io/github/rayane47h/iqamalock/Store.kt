package io.github.rayane47h.iqamalock

import android.content.Context
import android.content.SharedPreferences
import android.os.SystemClock
import android.provider.Settings
import java.time.Instant
import java.util.Locale

class City(val name: String, val country: String, val lat: Double, val lon: Double)

/** Settings, strict mode and history, kept only on this phone. */
class Store(private val context: Context) {
    val prefs: SharedPreferences = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    companion object {
        val LIMITS = mapOf("delay" to 0..60, "duration" to 5..60, "correction" to -30..30,
            "friday" to 5..120, "warn" to 0..30)
        private val DEFAULTS = mapOf("delay" to 10, "duration" to 15, "correction" to 0, "friday" to 45, "warn" to 5)
        const val MAX_STRICT_DAYS = 30
        private const val DAY = 86_400_000L
    }

    // -- choices that cannot weaken a lock ----------------------------------
    var language: String
        get() = prefs.getString("language", null)
            ?: Locale.getDefault().language.takeIf { it in Texts.LANGUAGES } ?: "en"
        set(v) = prefs.edit().putString("language", v).apply()
    var theme: String
        get() = prefs.getString("theme", "auto")!!
        set(v) = prefs.edit().putString("theme", v).apply()
    var animations: Boolean
        get() = prefs.getBoolean("animations", true)
        set(v) = prefs.edit().putBoolean("animations", v).apply()

    // -- everything below is refused during strict mode ----------------------
    private fun edit(change: SharedPreferences.Editor.() -> Unit) {
        if (!strict()) prefs.edit().apply(change).apply()
    }

    var city: City?
        get() {
            val name = prefs.getString("city", null) ?: return null
            val lat = prefs.getString("lat", null)?.toDoubleOrNull() ?: return null
            val lon = prefs.getString("lon", null)?.toDoubleOrNull() ?: return null
            return City(name, prefs.getString("country", "")!!, lat, lon)
        }
        set(v) = edit {
            put(v)
            putBoolean("auto", false)
        }

    private fun SharedPreferences.Editor.put(v: City?) {
        putString("city", v?.name)
        putString("country", v?.country)
        putString("lat", v?.lat?.toString())
        putString("lon", v?.lon?.toString())
    }

    /** The city was found by location, and follows the person. */
    val auto get() = prefs.getBoolean("auto", false)

    /** During strict mode only a city that already follows the location may change. */
    fun located(v: City) {
        if (strict() && !auto) return
        val moved = city?.country != v.country
        prefs.edit().apply {
            put(v)
            putBoolean("auto", true)
            if (moved) putString("method", methodForCountry(v.country))
        }.apply()
    }
    var method: String
        get() = prefs.getString("method", "mwl")!!.takeIf { it in METHODS } ?: "mwl"
        set(v) = edit { putString("method", v) }
    var emergencyExit: Boolean
        get() = prefs.getBoolean("exit", true)
        set(v) = edit { putBoolean("exit", v) }

    fun number(key: String): Int {
        val kind = key.substringAfterLast('.')
        return prefs.getInt(key, DEFAULTS.getValue(kind)).coerceIn(LIMITS.getValue(kind))
    }
    fun setNumber(key: String, value: Int) =
        edit { putInt(key, value.coerceIn(LIMITS.getValue(key.substringAfterLast('.')))) }

    fun enabled(prayer: String) = prefs.getBoolean("$prayer.enabled", true)
    fun setEnabled(prayer: String, on: Boolean) = edit { putBoolean("$prayer.enabled", on) }

    // -- strict mode ----------------------------------------------------------
    val strictEnd: Long get() = prefs.getLong("strict", 0)
    fun strict() = System.currentTimeMillis() < strictEnd
    /** Start strict mode, or make it longer. It can never be shortened. */
    fun startStrict(days: Int) {
        val end = System.currentTimeMillis() + days.coerceIn(1, MAX_STRICT_DAYS) * DAY
        if (end > strictEnd) prefs.edit().putLong("strict", end).apply()
    }

    // -- history --------------------------------------------------------------
    fun history(): Map<String, String> = prefs.getString("history", "")!!.split(';')
        .filter { '=' in it }.associate { it.substringBefore('=') to it.substringAfter('=') }

    fun record(id: String, result: String) {
        val all = LinkedHashMap(history())
        all.remove(id)
        all[id] = result
        prefs.edit().putString("history", all.entries.toList().takeLast(400)
            .joinToString(";") { "${it.key}=${it.value}" }).commit()
    }

    // -- the lock that is running ----------------------------------------------
    private fun boot() = Settings.Global.getInt(context.contentResolver, Settings.Global.BOOT_COUNT, 0)

    /** The end follows the phone's running time, so changing the clock does not open a lock. */
    fun saveSession(s: Session?) {
        val e = prefs.edit()
        if (s == null) e.remove("session")
        else e.putString("session", listOf(s.id, s.prayer, s.ends, s.total, s.closes.toEpochMilli(), boot()).joinToString("|"))
        e.commit()
    }

    fun session(): Session? {
        val p = prefs.getString("session", null)?.split('|') ?: return null
        if (p.size != 6 || p[5] != boot().toString()) return null
        val s = Session(p[0], p[1], p[2].toLong(), p[3].toLong(), Instant.ofEpochMilli(p[4].toLong()))
        return s.takeIf { it.ends > SystemClock.elapsedRealtime() }
    }
}

/** `ends` is on the elapsedRealtime clock; `closes` is the wall-clock time shown to the person. */
class Session(val id: String, val prayer: String, val ends: Long, val total: Long, val closes: Instant) {
    val test get() = id.startsWith("test")
}
