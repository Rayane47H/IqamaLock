package io.github.rayane47h.iqamalock

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.Instant
import java.time.LocalDate
import kotlin.math.abs

class CoreTest {
    /** times.csv comes from the Windows program: both apps must lock at the same minute. */
    @Test fun sameTimesAsTheWindowsProgram() {
        val lines = javaClass.getResource("/times.csv")!!.readText().trim().lines()
        assertTrue(lines.size > 100)
        for (line in lines) {
            val f = line.split(',')
            val got = prayerTimes(LocalDate.parse(f[0]), f[1].toDouble(), f[2].toDouble(), f[3])
            assertEquals(listOf("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), got.keys.toList())
            got.values.forEachIndexed { i, t -> assertEquals(line, Instant.ofEpochSecond(f[4 + i].toLong()), t) }
        }
    }

    @Test fun correctionMovesOnePrayer() {
        val day = LocalDate.of(2026, 3, 1)
        val a = prayerTimes(day, 41.5, 13.8)
        val b = prayerTimes(day, 41.5, 13.8, corrections = mapOf("asr" to 7))
        assertEquals(420, b.getValue("asr").epochSecond - a.getValue("asr").epochSecond)
        assertEquals(a["isha"], b["isha"])
    }

    @Test fun everyMomentHasASky() {
        val far = normalMarks(mapOf("fajr" to .7, "sunrise" to 1.5, "dhuhr" to 12.6, "asr" to 17.9, "maghrib" to 23.7, "isha" to .3))
        for (marks in listOf(DEFAULT_MARKS, far)) {
            for (n in -900..1440) {
                val s = skyAt(n / 60.0, marks)
                assertTrue((s.sun == null) != (s.moon == null))
                assertTrue((s.sun ?: s.moon)!! in 0f..1f && s.night in 0f..1f)
            }
        }
        assertEquals(0f, skyAt(12.5).night)
        assertEquals(1f, skyAt(1.0).night)
        assertTrue(abs(skyAt(12.75).sun!! - .5f) < .1f)
    }

    @Test fun theNearestCity() {
        fun row(name: String, code: String, lat: Double, lon: Double) = Cities.Row(City(name, code, lat, lon), code, listOf(name))
        val rows = listOf(row("Roma", "IT", 41.89, 12.51), row("Cassino", "IT", 41.49, 13.83), row("Suva", "FJ", -18.14, 178.44))
        val c = Place.city(rows, 41.5012, 13.8249)
        assertEquals("Cassino", c.name)
        assertEquals(41.5, c.lat, 1e-9)
        assertEquals(13.82, c.lon, 1e-9)
        assertEquals("Suva", Place.city(rows, -18.0, -179.9).name)       // over the date line
        assertEquals(118.0, Place.distance(41.89, 12.51, 41.49, 13.83), 4.0)
    }

    @Test fun everyLanguageIsComplete() {
        val fields = Regex("\\{(\\w+)}")
        val en = Texts.ALL.getValue("en")
        for ((language, texts) in Texts.ALL) {
            assertEquals(language, en.keys, texts.keys)
            for ((key, value) in texts) assertEquals("$language $key",
                fields.findAll(en.getValue(key)).map { it.value }.toSet(), fields.findAll(value).map { it.value }.toSet())
            val s = texts.getValue("em_sentence")
            assertTrue(Texts.matches(" " + s.uppercase(), s))
            assertFalse(Texts.matches(s.dropLast(3), s) || Texts.matches("", s))
        }
    }
}
