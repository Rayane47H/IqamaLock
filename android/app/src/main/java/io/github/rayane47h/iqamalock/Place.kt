package io.github.rayane47h.iqamalock

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import kotlin.math.cos

/** Finds the city by the phone's location. Nothing is sent anywhere: the city list is in the app. */
object Place {
    private const val FRESH = 30 * 60_000L
    private const val WAIT = 25_000L

    fun allowed(context: Context) =
        context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED

    private fun manager(context: Context) = context.getSystemService(LocationManager::class.java)

    private fun sources(m: LocationManager) = listOf("fused", LocationManager.NETWORK_PROVIDER, LocationManager.GPS_PROVIDER)
        .filter { it in m.allProviders && m.isProviderEnabled(it) }

    fun on(context: Context) = manager(context).let { m ->
        if (Build.VERSION.SDK_INT >= 28) m.isLocationEnabled else sources(m).isNotEmpty()
    }

    private fun age(l: Location) = (SystemClock.elapsedRealtimeNanos() - l.elapsedRealtimeNanos) / 1_000_000

    /** Calls `done` once, on the main thread, with null when nothing was found. */
    @SuppressLint("MissingPermission")
    @Suppress("DEPRECATION")
    fun find(context: Context, done: (Location?) -> Unit) {
        val m = manager(context)
        val sources = sources(m)
        val last = sources.mapNotNull {
            try { m.getLastKnownLocation(it) } catch (_: SecurityException) { null }
        }.minByOrNull(::age)
        if (last != null && age(last) < FRESH) return done(last)

        val handler = Handler(Looper.getMainLooper())
        val stop = CancellationSignal()
        val listeners = ArrayList<LocationListener>()
        var open = true
        fun end(found: Location?) {
            if (!open) return
            open = false
            handler.removeCallbacksAndMessages(null)
            stop.cancel()
            listeners.forEach(m::removeUpdates)
            done(found)
        }
        for (name in sources) try {
            if (Build.VERSION.SDK_INT >= 30) {
                m.getCurrentLocation(name, stop, context.mainExecutor) { if (it != null) end(it) }
            } else {
                val l = object : LocationListener {
                    override fun onLocationChanged(l: Location) = end(l)
                    @Deprecated("Deprecated in Java")
                    override fun onStatusChanged(p: String?, s: Int, e: Bundle?) = Unit
                    override fun onProviderEnabled(p: String) = Unit
                    override fun onProviderDisabled(p: String) = Unit
                }
                listeners += l
                m.requestSingleUpdate(name, l, Looper.getMainLooper())
            }
        } catch (_: SecurityException) {        // this source wants the exact location: do without it
        }
        handler.postDelayed({ end(last) }, WAIT)
    }

    /** The nearest city of the list, with the place's own coordinates for the prayer times. */
    fun city(rows: List<Cities.Row>, lat: Double, lon: Double): City {
        val near = rows.minBy { distance(lat, lon, it.city.lat, it.city.lon) }.city
        fun short(v: Double) = Math.round(v * 100) / 100.0      // about a kilometre
        return City(near.name, near.country, short(lat), short(lon))
    }

    /** Kilometres, good enough to compare places near each other. */
    fun distance(lat: Double, lon: Double, lat2: Double, lon2: Double): Double {
        val turn = Math.abs(lon - lon2).let { if (it > 180) 360 - it else it }
        val x = turn * cos(Math.toRadians((lat + lat2) / 2))
        return 111.2 * Math.hypot(x, lat - lat2)
    }
}
