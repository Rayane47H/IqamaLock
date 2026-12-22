package io.github.rayane47h.iqamalock

import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** What the sky looks like at any moment of the day. The same steps as iqamalock/ui/sky.py. */

/** Sky top, sky middle, horizon, far hills, buildings, wall. */
val SKIES: Map<String, IntArray> = mapOf(
    "fajr" to intArrayOf(0x182a55, 0x4b5a94, 0xe59a94, 0x55507f, 0x26284f, 0x141d3d),
    "dhuhr" to intArrayOf(0x0c6b86, 0x1f93a6, 0x8fd3cf, 0x2f8f98, 0x0b5566, 0x083f4d),
    "asr" to intArrayOf(0x17656f, 0x4a9489, 0xeebf7c, 0x5d8c78, 0x17505a, 0x0d3c45),
    "maghrib" to intArrayOf(0x3a2058, 0xa03a5e, 0xf58a5b, 0x7a2f58, 0x33183f, 0x251230),
    "isha" to intArrayOf(0x071b2c, 0x0f3a4d, 0x2b6f78, 0x134655, 0x06202c, 0x051722),
)

val DEFAULT_MARKS = mapOf("fajr" to 5.5, "sunrise" to 7.0, "dhuhr" to 12.5, "asr" to 15.5,
    "maghrib" to 18.5, "isha" to 20.0)

class Sky(val colours: IntArray, val night: Float, val sun: Float?, val moon: Float?)

fun mix(a: Int, b: Int, f: Float): Int {
    var out = 0
    for (shift in intArrayOf(16, 8, 0)) {
        val x = a shr shift and 255
        val y = b shr shift and 255
        out = out or ((x + (y - x) * f).roundToInt().coerceIn(0, 255) shl shift)
    }
    return out
}

fun smooth(low: Double, high: Double, value: Double): Float {
    if (high <= low) return if (value >= high) 1f else 0f
    val f = ((value - low) / (high - low)).coerceIn(0.0, 1.0)
    return (f * f * (3 - 2 * f)).toFloat()
}

/** Put the times of one day in order around noon, crossing midnight if needed. */
fun normalMarks(hours: Map<String, Double>): Map<String, Double> {
    val noon = hours.getValue("dhuhr")
    return hours.mapValues { (k, v) ->
        when {
            (k == "fajr" || k == "sunrise") && v > noon -> v - 24
            k in setOf("asr", "maghrib", "isha") && v < noon -> v + 24
            else -> v
        }
    }
}

fun skyAt(moment: Double, m: Map<String, Double> = DEFAULT_MARKS): Sky {
    fun at(k: String) = m.getValue(k)
    val start = max(at("fajr") - 1, (at("isha") - 24 + at("fajr")) / 2)
    val t = start + (moment - start).mod(24.0)
    val keys = listOf(start to "isha", at("fajr") + (at("sunrise") - at("fajr")) * .6 to "fajr",
        at("sunrise") + .3 to "fajr", at("sunrise") + 1.6 to "dhuhr", at("dhuhr") to "dhuhr",
        at("asr") to "asr", at("maghrib") - .4 to "maghrib", at("maghrib") + .25 to "maghrib",
        at("isha") to "isha", start + 24 to "isha")
    var colours = SKIES.getValue("isha")
    var before = keys[0]
    for (k in keys.drop(1)) {
        val next = max(k.first, before.first + .02) to k.second   // very short days squeeze the steps
        if (t in before.first..next.first) {
            val f = smooth(before.first, next.first, t)
            val a = SKIES.getValue(before.second)
            val b = SKIES.getValue(next.second)
            colours = IntArray(6) { mix(a[it], b[it], f) }
            break
        }
        before = next
    }
    val night = max(1 - smooth(at("fajr"), at("sunrise"), t), smooth(at("maghrib"), at("isha"), t))
    if (t in at("sunrise")..at("maghrib")) {
        return Sky(colours, night, ((t - at("sunrise")) / max(.1, at("maghrib") - at("sunrise"))).toFloat(), null)
    }
    val since = if (t > at("maghrib")) t - at("maghrib") else t + 24 - at("maghrib")
    return Sky(colours, night, null, min(1.0, since / max(.1, at("sunrise") + 24 - at("maghrib"))).toFloat())
}
