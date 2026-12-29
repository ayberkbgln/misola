package app.misola.google

import android.accounts.Account
import android.app.Activity
import com.google.android.gms.auth.api.identity.AuthorizationRequest
import com.google.android.gms.auth.api.identity.AuthorizationResult
import com.google.android.gms.auth.api.identity.ClearTokenRequest
import com.google.android.gms.auth.api.identity.Identity
import com.google.android.gms.common.ConnectionResult
import com.google.android.gms.common.GoogleApiAvailability
import com.google.android.gms.common.api.Scope
import expo.modules.kotlin.Promise
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

class MisolaGoogleModule : Module() {
  private val kapsam = listOf(Scope("https://www.googleapis.com/auth/drive.appdata"))
  private var istek = 4710
  private var bekleyen: Promise? = null
  private var jeton: String? = null
  private var hesap: Account? = null

  private fun reddet(p: Promise) {
    if (bekleyen === p) bekleyen = null
    p.reject("GIRIS", "giris", null)
  }

  private fun bitir(p: Promise, sonuc: AuthorizationResult) {
    if (bekleyen !== p) return
    val t = sonuc.accessToken ?: return reddet(p)
    hesap = sonuc.toGoogleSignInAccount()?.account
    jeton = t
    bekleyen = null
    p.resolve(t)
  }

  private fun al(a: Activity, pencere: Boolean, p: Promise) {
    if (bekleyen !== p) return
    val izin = AuthorizationRequest.builder().setRequestedScopes(kapsam)
    if (pencere) izin.setPrompt(AuthorizationRequest.Prompt.SELECT_ACCOUNT)      // başka hesaba geçebilsin
    else hesap?.let { izin.setAccount(it) }
    Identity.getAuthorizationClient(a).authorize(izin.build())
      .addOnSuccessListener { r ->
        if (bekleyen !== p) return@addOnSuccessListener
        try {
          if (!r.hasResolution()) bitir(p, r)
          else if (pencere) {
            a.startIntentSenderForResult(r.pendingIntent!!.intentSender, istek, null, 0, 0, 0)
          } else reddet(p)
        } catch (_: Exception) { reddet(p) }
      }
      .addOnFailureListener { if (bekleyen === p) reddet(p) }
      .addOnCanceledListener { if (bekleyen === p) reddet(p) }
  }

  override fun definition() = ModuleDefinition {
    Name("MisolaGoogle")

    Function("hazir") {
      val c = appContext.reactContext
      c != null && GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(c) == ConnectionResult.SUCCESS
    }

    AsyncFunction("belirtec") { zorla: Boolean, pencere: Boolean, p: Promise ->
      val a = appContext.currentActivity ?: return@AsyncFunction reddet(p)
      a.runOnUiThread {
        bekleyen?.let {
          if (!pencere) return@runOnUiThread reddet(p)
          reddet(it)
        }
        istek = if (istek == 64000) 4710 else istek + 1
        bekleyen = p
        val t = jeton
        try {
          if (zorla && t != null) {
            jeton = null
            val istek = ClearTokenRequest.builder().setToken(t).build()
            Identity.getAuthorizationClient(a).clearToken(istek)
              .addOnSuccessListener { al(a, pencere, p) }
              .addOnFailureListener { if (bekleyen === p) reddet(p) }
              .addOnCanceledListener { if (bekleyen === p) reddet(p) }
          } else al(a, pencere, p)
        } catch (_: Exception) { reddet(p) }
      }
    }

    OnActivityResult { a, sonuc ->
      if (sonuc.requestCode == istek) {
        val p = bekleyen ?: return@OnActivityResult
        try {
          if (sonuc.resultCode != Activity.RESULT_OK) reddet(p)
          else {
            val veri = sonuc.data ?: return@OnActivityResult reddet(p)
            bitir(p, Identity.getAuthorizationClient(a).getAuthorizationResultFromIntent(veri))
          }
        } catch (_: Exception) { reddet(p) }
      }
    }

    AsyncFunction("vazgec") { p: Promise ->
      val a = appContext.currentActivity ?: return@AsyncFunction reddet(p)
      a.runOnUiThread {
        bekleyen?.let { reddet(it) }
        p.resolve(null)
      }
    }

    AsyncFunction("cik") { p: Promise ->
      val a = appContext.currentActivity ?: return@AsyncFunction reddet(p)
      a.runOnUiThread {
        bekleyen?.let { reddet(it) }
        val t = jeton
        hesap = null
        jeton = null
        // İzin geri çekilmez: Google onu bütün cihazlardan birden kaldırır, öteki cihazların eşitlemesi de durur.
        if (t == null) p.resolve(null)
        else try {
          Identity.getAuthorizationClient(a).clearToken(ClearTokenRequest.builder().setToken(t).build())
            .addOnSuccessListener { p.resolve(null) }
            .addOnFailureListener { reddet(p) }
            .addOnCanceledListener { reddet(p) }
        } catch (_: Exception) { reddet(p) }
      }
    }

    OnDestroy { bekleyen?.let { reddet(it) } }
  }
}
