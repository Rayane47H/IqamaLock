package io.github.rayane47h.iqamalock

import android.content.Context
import android.util.JsonReader
import java.io.InputStreamReader
import java.text.Normalizer
import java.util.Locale
import java.util.zip.GZIPInputStream

/** Offline city search. City data: GeoNames, CC BY 4.0. */
object Cities {
    class Row(val city: City, val countryName: String, val keys: List<String>)

    @Volatile private var rows: List<Row>? = null

    private val MARKS = Regex("\\p{Mn}+")

    fun fold(text: String): String = if (text.all { it.code < 128 }) text.lowercase(Locale.ROOT).trim()
    else Normalizer.normalize(text.lowercase(Locale.ROOT), Normalizer.Form.NFKD)
        .replace(MARKS, "").replace('ة', 'ه').replace('ى', 'ي').replace('ٱ', 'ا').trim()

    /** Takes about a second the first time: call it away from the main thread. */
    @Synchronized
    fun load(context: Context): List<Row> = rows ?: read(context).also { rows = it }

    private fun read(context: Context): List<Row> {
        val countries = HashMap<String, String>()
        val out = ArrayList<Row>(35000)
        JsonReader(InputStreamReader(GZIPInputStream(context.assets.open("cities.bin")), Charsets.UTF_8)).use { r ->
            r.beginObject()
            while (r.hasNext()) {
                if (r.nextName() == "countries") {
                    r.beginObject()
                    while (r.hasNext()) countries[r.nextName()] = r.nextString()
                    r.endObject()
                } else {
                    r.beginArray()
                    while (r.hasNext()) {
                        r.beginArray()
                        val name = r.nextString()
                        val code = r.nextString()
                        val lat = r.nextDouble()
                        val lon = r.nextDouble()
                        r.skipValue()       // population: the file is already sorted by it
                        val keys = arrayListOf(fold(name))
                        r.beginArray()
                        while (r.hasNext()) keys += fold(r.nextString())
                        r.endArray()
                        r.endArray()
                        out += Row(City(name, code, lat, lon), countries[code] ?: code, keys)
                    }
                    r.endArray()
                }
            }
            r.endObject()
        }
        return out
    }

    /** Bigger cities first; a match on the main name beats one on another name. */
    fun search(context: Context, text: String, limit: Int = 20): List<Row> {
        val q = fold(text.substringBefore(','))
        if (q.length < 2) return emptyList()
        val ranked = List(4) { ArrayList<Row>() }
        for (row in load(context)) {
            when {
                row.keys[0] == q -> ranked[0] += row
                q in row.keys -> ranked[1] += row
                row.keys[0].startsWith(q) -> ranked[2] += row
                row.keys.any { it.startsWith(q) } -> ranked[3] += row
            }
        }
        return ranked.flatten().take(limit)
    }
}
