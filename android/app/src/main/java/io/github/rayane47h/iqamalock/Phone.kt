package io.github.rayane47h.iqamalock

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.telecom.TelecomManager
import android.telephony.PhoneNumberUtils
import android.telephony.TelephonyManager

/** Phone calls from inside the lock, so that the lock never has to go away for them. */
@SuppressLint("MissingPermission")
@Suppress("DEPRECATION")
class Phone(private val context: Context) {
    enum class State { FREE, RINGING, TALKING }

    companion object {
        val PERMISSIONS = listOfNotNull(Manifest.permission.CALL_PHONE, Manifest.permission.READ_PHONE_STATE,
            Manifest.permission.ANSWER_PHONE_CALLS).toTypedArray()

        fun allowed(c: Context) = PERMISSIONS.all { c.checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }
        private val ALWAYS = setOf("112", "911", "999", "113", "115", "118")
    }

    private val telecom = context.getSystemService(TelecomManager::class.java)
    private val telephony = context.getSystemService(TelephonyManager::class.java)

    fun state(): State = if (!allowed(context)) State.FREE else try {
        when (telephony.callState) {
            TelephonyManager.CALL_STATE_RINGING -> State.RINGING
            TelephonyManager.CALL_STATE_OFFHOOK -> State.TALKING
            else -> State.FREE
        }
    } catch (_: RuntimeException) {
        State.FREE
    }

    fun urgent(number: String): Boolean = number in ALWAYS || try {
        if (Build.VERSION.SDK_INT >= 29) telephony.isEmergencyNumber(number) else PhoneNumberUtils.isEmergencyNumber(number)
    } catch (_: RuntimeException) {
        false
    }

    fun call(number: String): Boolean = attempt("call") {
        val extras = Bundle()
        // With two SIM cards the phone may ask which one, on a page under the lock: take the first.
        if (telecom.getDefaultOutgoingPhoneAccount("tel") == null) telecom.callCapablePhoneAccounts.firstOrNull()?.let {
            extras.putParcelable(TelecomManager.EXTRA_PHONE_ACCOUNT_HANDLE, it)
        }
        telecom.placeCall(Uri.fromParts("tel", number, null), extras)
    }

    fun answer() = attempt("answer") { telecom.acceptRingingCall() }

    /** Also refuses a call that is still ringing. */
    fun end() = attempt("hang up") { if (Build.VERSION.SDK_INT >= 28) telecom.endCall() }

    private fun attempt(what: String, action: () -> Unit) = try {
        action()
        true
    } catch (e: RuntimeException) {
        Report.add(context, "$what failed: $e")
        false
    }
}
