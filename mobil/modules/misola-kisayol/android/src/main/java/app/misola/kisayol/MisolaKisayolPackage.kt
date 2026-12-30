package app.misola.kisayol

import android.app.Activity
import android.app.Application
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.ShortcutInfo
import android.content.pm.ShortcutManager
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.util.Log
import android.widget.RemoteViews
import expo.modules.core.interfaces.ApplicationLifecycleListener
import expo.modules.core.interfaces.Package
import expo.modules.core.interfaces.ReactActivityLifecycleListener
import kotlin.concurrent.thread

private fun Context.dinle() = Intent(Intent.ACTION_VIEW, Uri.parse("misola:///dinle"))
  .setClassName(packageName, "$packageName.MainActivity")
  .setPackage(packageName)
  .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)

private fun Context.dinlemeIstegi() =
  PendingIntent.getActivity(this, 0, dinle(), PendingIntent.FLAG_IMMUTABLE)

class NotKutucugu : TileService() {
  override fun onStartListening() {
    qsTile?.run {
      state = Tile.STATE_INACTIVE        // açık kalan bir ayar değil, düğme
      updateTile()
    }
  }

  override fun onClick() {
    if (isLocked) unlockAndRun { ac() } else ac()
  }

  @Suppress("DEPRECATION")
  private fun ac() {
    if (Build.VERSION.SDK_INT >= 34) startActivityAndCollapse(dinlemeIstegi())
    else startActivityAndCollapse(dinle())
  }
}

private fun Context.dugmeyiBagla(yonetici: AppWidgetManager, ids: IntArray) {
  val dugme = RemoteViews(packageName, R.layout.misola_dugme)
  dugme.setOnClickPendingIntent(R.id.misola_not_al, dinlemeIstegi())
  yonetici.updateAppWidget(ids, dugme)
}

class NotDugmesi : AppWidgetProvider() {
  override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) = context.dugmeyiBagla(manager, ids)
}

/** Son uygulamalardan dönünce Android eski isteği yeniden verir, kayıt kendiliğinden başlamasın.
 * MainActivity eski durumu onCreate'e geçirmiyor ve expo-linking isteği orada okuyor, bu yüzden ondan önce bakılır (Android 10 ve sonrası). */
private object EskiIstek : Application.ActivityLifecycleCallbacks {
  private fun temizle(a: Activity, geriGeldi: Boolean) {
    val i = a.intent ?: return
    if (i.action == Intent.ACTION_VIEW && (geriGeldi || (i.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0))
      a.intent = Intent(i).setAction(Intent.ACTION_MAIN).setData(null)
  }

  override fun onActivityPreCreated(activity: Activity, savedInstanceState: Bundle?) = temizle(activity, savedInstanceState != null)
  override fun onActivityCreated(activity: Activity, savedInstanceState: Bundle?) = temizle(activity, false)
  override fun onActivityStarted(activity: Activity) = Unit
  override fun onActivityResumed(activity: Activity) = Unit
  override fun onActivityPaused(activity: Activity) = Unit
  override fun onActivityStopped(activity: Activity) = Unit
  override fun onActivitySaveInstanceState(activity: Activity, outState: Bundle) = Unit
  override fun onActivityDestroyed(activity: Activity) = Unit
}

class MisolaKisayolPackage : Package {
  override fun createApplicationLifecycleListeners(context: Context) = listOf(object : ApplicationLifecycleListener {
    override fun onCreate(application: Application) = application.registerActivityLifecycleCallbacks(EskiIstek)
  })

  override fun createReactActivityLifecycleListeners(activityContext: Context) = listOf(object : ReactActivityLifecycleListener {
    override fun onCreate(activity: Activity, savedInstanceState: Bundle?) = kur(activity)

    // Android uygulamayı arkada kapattıysa yeni istek JS uyanmadan gelir ve kaybolur. Ekranın isteği yapılır, JS açılınca oradan okur.
    override fun onNewIntent(intent: Intent?): Boolean {
      if (intent != null) (activityContext as? Activity)?.intent = intent
      return false
    }
  })

  private fun kur(activity: Activity) {
    val c = activity.applicationContext
    thread {
      // Uygulama zorla kapatılınca Android 15 düğmenin isteğini iptal ediyor, her açılışta yeniden bağlanır.
      try {
        AppWidgetManager.getInstance(c)?.run {
          val ids = getAppWidgetIds(ComponentName(c, NotDugmesi::class.java))
          if (ids.isNotEmpty()) c.dugmeyiBagla(this, ids)
        }
      } catch (e: RuntimeException) {
        Log.w("Misola", "Düğme bağlanamadı", e)
      }
      val yonetici = c.getSystemService(ShortcutManager::class.java) ?: return@thread
      val kisayol = ShortcutInfo.Builder(c, "dinle")
        .setShortLabel(c.getString(R.string.misola_not_al))
        .setIcon(Icon.createWithResource(c, R.drawable.misola_kisayol))
        .setIntent(c.dinle())
        .build()
      try {
        yonetici.addDynamicShortcuts(listOf(kisayol))
      } catch (e: RuntimeException) {
        Log.w("Misola", "Kısayol eklenemedi", e)
      }
    }
  }
}
