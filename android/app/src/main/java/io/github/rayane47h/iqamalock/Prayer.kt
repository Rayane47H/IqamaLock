package io.github.rayane47h.iqamalock

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.asin
import kotlin.math.atan
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.sin
import kotlin.math.tan

/** Prayer times, worked out on the phone. The same calculation as iqamalock/prayer.py. */
val PRAYERS = listOf("fajr", "dhuhr", "asr", "maghrib", "isha")

class Method(
    val name: String, val fajr: Double, val isha: Double = 0.0, val ishaMinutes: Int = 0,
    val maghrib: Double = 0.0, val adjust: Map<String, Int> = emptyMap(),
)

val METHODS: Map<String, Method> = linkedMapOf(
    "mwl" to Method("Muslim World League", 18.0, 17.0),
    "egypt" to Method("Egyptian General Authority of Survey", 19.5, 17.5),
    "makkah" to Method("Umm al-Qura University, Makkah", 18.5, ishaMinutes = 90),
    "karachi" to Method("University of Islamic Sciences, Karachi", 18.0, 18.0),
    "isna" to Method("Islamic Society of North America", 15.0, 15.0),
    "algeria" to Method("Algeria, Ministry of Religious Affairs", 18.0, 17.0, adjust = mapOf("maghrib" to 3)),
    "tunisia" to Method("Tunisia, Ministry of Religious Affairs", 18.0, 18.0),
    "morocco" to Method("Morocco, Ministry of Habous", 19.0, 17.0, adjust = mapOf("dhuhr" to 5, "maghrib" to 5)),
    "turkey" to Method("Diyanet, Turkey", 18.0, 17.0, adjust = mapOf("dhuhr" to 5, "asr" to 4, "maghrib" to 7)),
    "france" to Method("Musulmans de France (12°)", 12.0, 12.0),
    "gulf" to Method("Dubai", 18.2, 18.2, adjust = mapOf("dhuhr" to 3, "maghrib" to 3)),
    "kuwait" to Method("Kuwait", 18.0, 17.5),
    "qatar" to Method("Qatar", 18.0, ishaMinutes = 90),
    "southeast_asia" to Method("Singapore, Malaysia, Indonesia", 20.0, 18.0),
    "russia" to Method("Spiritual Administration of Muslims of Russia", 16.0, 15.0),
    "tehran" to Method("Institute of Geophysics, Tehran", 17.7, 14.0, maghrib = 4.5),
    "qum" to Method("Leva Institute, Qum", 16.0, 14.0, maghrib = 4.0),
)

private val BY_COUNTRY = mapOf(
    "EG" to "egypt", "SD" to "egypt", "LY" to "egypt", "SY" to "egypt", "LB" to "egypt",
    "SA" to "makkah", "YE" to "makkah", "PK" to "karachi", "IN" to "karachi", "BD" to "karachi",
    "AF" to "karachi", "US" to "isna", "CA" to "isna", "DZ" to "algeria", "TN" to "tunisia",
    "MA" to "morocco", "TR" to "turkey", "FR" to "france", "AE" to "gulf", "KW" to "kuwait",
    "QA" to "qatar", "SG" to "southeast_asia", "MY" to "southeast_asia", "ID" to "southeast_asia",
    "BN" to "southeast_asia", "RU" to "russia", "IR" to "tehran",
)

fun methodForCountry(code: String) = BY_COUNTRY[code.uppercase()] ?: "mwl"

private fun rad(d: Double) = Math.toRadians(d)
private fun mod(a: Double, b: Double) = a - b * floor(a / b)

/** (declination in degrees, equation of time in hours) for a Julian day. */
private fun sun(jd: Double): Pair<Double, Double> {
    val d = jd - 2451545.0
    val g = mod(357.529 + 0.98560028 * d, 360.0)
    val q = mod(280.459 + 0.98564736 * d, 360.0)
    val lon = mod(q + 1.915 * sin(rad(g)) + 0.020 * sin(rad(2 * g)), 360.0)
    val e = 23.439 - 0.00000036 * d
    val ra = Math.toDegrees(atan2(cos(rad(e)) * sin(rad(lon)), cos(rad(lon)))) / 15
    val decl = Math.toDegrees(asin(sin(rad(e)) * sin(rad(lon))))
    return decl to mod(q / 15 - ra + 12, 24.0) - 12
}

/** Tabular Islamic calendar; can differ by a day from the moon sighting. */
private fun isRamadan(day: LocalDate): Boolean {
    var rest = Math.floorMod(day.toEpochDay() + 2440588 - 1948440, 10631L)
    for (year in 1..30) {
        val length = if ((11 * year + 14) % 30 < 11) 355 else 354
        if (rest < length) break
        rest -= length
    }
    return rest in 236 until 266
}

/** The five prayers and sunrise for one local calendar day. */
fun prayerTimes(
    day: LocalDate, latitude: Double, lon: Double, method: String = "mwl",
    corrections: Map<String, Int> = emptyMap(),
): Map<String, Instant> {
    val m = METHODS[method] ?: METHODS.getValue("mwl")
    // Past the polar circle some days have no sunrise or sunset, so use the
    // nearest latitude where every prayer has a time all year.
    val lat = latitude.coerceIn(-65.0, 65.0)
    val jd0 = day.toEpochDay() + 2440587.5 - lon / 360

    fun noon(t: Double) = 12 - sun(jd0 + t / 24).second
    fun solve(direction: Int, guess: Double, altitude: (Double) -> Double): Double? {
        var t = guess
        repeat(4) {
            val decl = sun(jd0 + t / 24).first
            val x = (sin(rad(altitude(t))) - sin(rad(lat)) * sin(rad(decl))) / (cos(rad(lat)) * cos(rad(decl)))
            if (x < -1 || x > 1) return null
            t = noon(t) + direction * Math.toDegrees(acos(x)) / 15
        }
        return t
    }

    val dhuhr = noon(12.0)
    val sunrise = solve(-1, 6.0) { -0.833 }!!
    val sunset = solve(1, 18.0) { -0.833 }!!
    val night = 24 - (sunset - sunrise)
    val asr = solve(1, 15.0) { t ->
        Math.toDegrees(atan(1 / (1 + tan(rad(abs(lat - sun(jd0 + t / 24).first))))))
    }!!

    // Where twilight never ends, fajr and isha are limited to a share of the night.
    val fajrLimit = night * m.fajr / 60
    val fajr = solve(-1, 5.0) { -m.fajr }.let { if (it == null || sunrise - it > fajrLimit) sunrise - fajrLimit else it }
    var maghrib = sunset
    if (m.maghrib > 0) {
        val limit = night * m.maghrib / 60
        maghrib = solve(1, 18.0) { -m.maghrib }.let { if (it == null || it - sunset > limit) sunset + limit else it }
    }
    val isha = if (m.ishaMinutes > 0) {
        maghrib + (m.ishaMinutes + if (method == "makkah" && isRamadan(day)) 30 else 0) / 60.0
    } else {
        val limit = night * m.isha / 60
        solve(1, 19.0) { -m.isha }.let { if (it == null || it - sunset > limit) sunset + limit else it }
    }

    val base = day.atStartOfDay().toEpochSecond(ZoneOffset.UTC)
    return linkedMapOf("fajr" to fajr, "sunrise" to sunrise, "dhuhr" to dhuhr, "asr" to asr,
        "maghrib" to maghrib, "isha" to isha).mapValues { (name, hours) ->
        val minutes = (m.adjust[name] ?: 0) + (corrections[name] ?: 0)
        val seconds = base + (hours - lon / 15) * 3600 + minutes * 60 + 30
        Instant.ofEpochSecond(floor(seconds / 60).toLong() * 60)
    }
}
