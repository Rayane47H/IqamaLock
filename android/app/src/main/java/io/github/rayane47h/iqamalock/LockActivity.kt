package io.github.rayane47h.iqamalock

import android.app.Activity
import android.os.Bundle
import java.lang.ref.WeakReference

/**
 * An empty dark page under the lock. It pauses the app that was open, and it
 * takes the front back when the phone's Settings, which hide every window that
 * lies over other apps, are opened during a lock.
 */
class LockActivity : Activity() {
    companion object {
        /** This page, and not another app, is on the screen. */
        var front = false
            private set
        private var now: WeakReference<LockActivity>? = null
        fun close() {
            now?.get()?.finishAndRemoveTask()
            now = null
        }
    }

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        now = WeakReference(this)
        val wall = Store(this).session()?.let { SKIES[it.prayer]?.get(5) } ?: 0x0b4f59
        window.decorView.setBackgroundColor(tint(wall))
    }

    override fun onResume() {
        super.onResume()
        front = true
        val store = Store(this)
        if (store.session() == null) finishAndRemoveTask() else LockService.start(this)
    }

    override fun onPause() {
        super.onPause()
        front = false
    }
}
