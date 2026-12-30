package app.misola.onnx

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.media.AudioManager
import android.os.Build
import android.system.Os
import androidx.lifecycle.Lifecycle.State
import androidx.lifecycle.LifecycleOwner
import expo.modules.kotlin.exception.CodedException
import expo.modules.kotlin.functions.Coroutine
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import expo.modules.kotlin.typedarray.Int16Array
import java.nio.FloatBuffer
import java.nio.LongBuffer
import kotlinx.coroutines.delay
import kotlin.math.sqrt

/** Windows'taki misola/anlam.py ve misola/ses.py Algi ile aynı hesap. */
class MisolaOnnxModule : Module() {
  // Kullanım ölçümü kapalı. Göndereni zaten manifest çıkarıyor, bu ikinci kilit; kitaplık yüklenmeden önce kapanmalı.
  init { Os.setenv("ORT_DISABLE_TELEMETRY", "1", true) }

  private val anlamKilit = Any()
  private val vadKilit = Any()
  private val ortam: OrtEnvironment by lazy { OrtEnvironment.getEnvironment() }
  private var anlam: Oturum? = null
  private var vad: Oturum? = null
  private val hatlar = Array(2) { Hat() }
  private var gozcu: Any? = null
  private val ses get() = appContext.reactContext?.getSystemService(Context.AUDIO_SERVICE) as? AudioManager

  override fun definition() = ModuleDefinition {
    Name("MisolaOnnx")
    Events("kesinti")

    // Android aramada mikrofonu susturur ama haber vermez. 12'den eskilerde kaydı sessizlik kuralı bitirir.
    OnStartObserving("kesinti") {
      if (Build.VERSION.SDK_INT >= 31) {
        val g = AudioManager.OnModeChangedListener {
          if (it == AudioManager.MODE_IN_CALL || it == AudioManager.MODE_IN_COMMUNICATION) sendEvent("kesinti", mapOf("neden" to "arama"))
        }
        ses?.addOnModeChangedListener({ it.run() }, g)
        gozcu = g
      }
    }
    OnStopObserving("kesinti") { gozcuBirak() }

    OnDestroy {
      gozcuBirak()
      synchronized(anlamKilit) { anlam?.close(); anlam = null }
      synchronized(vadKilit) { vad?.close(); vad = null }
    }

    AsyncFunction("anlamYukle") { yol: String ->
      synchronized(anlamKilit) { if (anlam == null) anlam = oturum(yol, 2) }
    }

    AsyncFunction("anlamYon") { kimlikler: List<Int> ->
      synchronized(anlamKilit) {
        val o = anlam?.o ?: throw YuklenmediException("anlam")
        val n = kimlikler.size
        val bicim = longArrayOf(1, n.toLong())
        val ham = mapOf(
          "input_ids" to LongArray(n) { kimlikler[it].toLong() },
          "attention_mask" to LongArray(n) { 1L },
          "token_type_ids" to LongArray(n),
        ).filterKeys { it in o.inputNames }
        val girdi = ham.mapValues { OnnxTensor.createTensor(ortam, LongBuffer.wrap(it.value), bicim) }
        try {
          o.run(girdi, setOf("last_hidden_state")).use { r ->
            val x = (r[0] as OnnxTensor).floatBuffer
            if (x.remaining() != n * 384) throw BicimException("anlam")
            val v = DoubleArray(384)
            for (i in 0 until n) for (j in 0 until 384) v[j] += x.get(i * 384 + j).toDouble()
            val boy = sqrt(v.sumOf { it * it }).coerceAtLeast(Double.MIN_VALUE)
            v.map { (it / boy).toFloat() }
          }
        } finally {
          girdi.values.forEach { it.close() }
        }
      }
    }

    AsyncFunction("anlamBirak") {
      synchronized(anlamKilit) { anlam?.close(); anlam = null }
    }

    AsyncFunction("vadYukle") { yol: String ->
      synchronized(vadKilit) {
        if (vad == null) vad = oturum(yol, 1)
      }
    }

    Function("vadSifirla") { hat: Int -> synchronized(vadKilit) { hatlar[hat] = Hat() } }

    // 512 örnek, 32 ms. Bir çağrı bir milisaniyenin altında sürer, bu yüzden beklemesiz.
    Function("vadVer") { hat: Int, p: Int16Array ->
      synchronized(vadKilit) {
        val s = hatlar[hat]
        val o = vad?.o ?: throw YuklenmediException("vad")
        if (p.length != 512) throw BicimException("vad")
        val x = FloatArray(576) { if (it < 64) s.once[it] else p[it - 64] / 32768f }
        val durum = longArrayOf(1, 1, 128)
        val girdi = mapOf(
          "input" to OnnxTensor.createTensor(ortam, FloatBuffer.wrap(x), longArrayOf(1, 576)),
          "h" to OnnxTensor.createTensor(ortam, FloatBuffer.wrap(s.h), durum),
          "c" to OnnxTensor.createTensor(ortam, FloatBuffer.wrap(s.c), durum),
        )
        try {
          o.run(girdi).use { r ->
            fun oku(ad: String) = (r.get(ad).get() as OnnxTensor).floatBuffer.let { b -> FloatArray(b.remaining()).also(b::get) }
            s.h = oku("hn")
            s.c = oku("cn")
            s.once = x.copyOfRange(512, 576)
            oku("speech_probs")[0].toDouble()
          }
        } finally {
          girdi.values.forEach { it.close() }
        }
      }
    }

    AsyncFunction("arkada") Coroutine { ->
      var sonuc = true
      for (i in 1..30) {
        delay(100)
        val hal = (appContext.currentActivity as? LifecycleOwner)?.lifecycle?.currentState ?: break
        if (hal == State.RESUMED) sonuc = false
        if (hal != State.STARTED) break
      }
      sonuc
    }

    // Android'de yedek dışı klasörler plugins/yedek.js içindeki kurallarla belirlenir
    Function("yedekDisi") { _: String -> }
  }

  private fun gozcuBirak() {
    if (Build.VERSION.SDK_INT >= 31) (gozcu as? AudioManager.OnModeChangedListener)?.let { ses?.removeOnModeChangedListener(it) }
    gozcu = null
  }

  private fun oturum(yol: String, ip: Int): Oturum {
    val a = OrtSession.SessionOptions()
    a.setIntraOpNumThreads(ip)
    a.setInterOpNumThreads(1)
    a.addConfigEntry("session.intra_op.allow_spinning", "0")
    return Oturum(ortam.createSession(yol, a), a)
  }
}

/** Ayarlar oturumdan önce kapatılamaz. */
private class Oturum(val o: OrtSession, private val ayar: OrtSession.SessionOptions) : AutoCloseable {
  override fun close() {
    o.close()
    ayar.close()
  }
}

private class Hat {
  var h = FloatArray(128)
  var c = FloatArray(128)
  var once = FloatArray(64)
}

private class YuklenmediException(ad: String) : CodedException("Model yüklenmedi: $ad")
private class BicimException(ad: String) : CodedException("Beklenmeyen biçim: $ad")
