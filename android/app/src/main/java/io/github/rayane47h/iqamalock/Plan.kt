package io.github.rayane47h.iqamalock

import java.time.DayOfWeek
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId

class Lock(val id: String, val prayer: String, val adhan: Instant, val start: Instant, val end: Instant) {
    /** The name to show: Friday's dhuhr is Jumu'ah. */
    val title get() = if (prayer == "dhuhr" && LocalDate.parse(id.substringBefore('/')).dayOfWeek == DayOfWeek.FRIDAY)
        "jumuah" else prayer
}

/** Which locks are coming. */
class Plan(private val store: Store) {
    private val zone: ZoneId get() = ZoneId.systemDefault()

    /** All five prayers of a day, whether or not they are switched on. */
    fun day(date: LocalDate): List<Lock> {
        val city = store.city ?: return emptyList()
        val fix = PRAYERS.associateWith { store.number("$it.correction") }
        val times = prayerTimes(date, city.lat, city.lon, store.method, fix)
        return PRAYERS.map { p ->
            var minutes = store.number("$p.duration")
            if (p == "dhuhr" && date.dayOfWeek == DayOfWeek.FRIDAY) minutes = maxOf(minutes, store.number("friday"))
            val adhan = times.getValue(p)
            val start = adhan.plusSeconds(store.number("$p.delay") * 60L)
            Lock("$date/$p", p, adhan, start, start.plusSeconds(minutes * 60L))
        }
    }

    /** Locks that are on and not over yet, soonest first. */
    fun upcoming(now: Instant = Instant.now()): List<Lock> {
        val today = now.atZone(zone).toLocalDate()
        val done = store.history()
        return (-1L..2L).flatMap { day(today.plusDays(it)) }
            .filter { store.enabled(it.prayer) && it.end > now && it.id !in done }
            .sortedBy { it.start }
    }

    /** Prayer times and sunrise as local hours, for drawing the sky. */
    fun marks(date: LocalDate): Map<String, Double> {
        val city = store.city ?: return DEFAULT_MARKS
        return normalMarks(prayerTimes(date, city.lat, city.lon, store.method).mapValues {
            val t = it.value.atZone(zone)
            t.hour + t.minute / 60.0
        })
    }
}
