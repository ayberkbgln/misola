import { AudioModule, getRecordingPermissionsAsync, requestRecordingPermissionsAsync, type AudioStream } from 'expo-audio'
import { FileMode, Paths, type FileHandle } from 'expo-file-system'
import type { Mikrofon } from '../../cekirdek/kayit.ts'
import type { Pcm } from '../../cekirdek/ses.ts'
import { MisolaHata } from '../../cekirdek/temel.ts'
import Yerli from '../../modules/misola-onnx'
import { kayitYolu } from './dosya.ts'

const BASLIK = 44                    // expo-audio'nun yazdığı WAV başlığı
const YER = 50e6                     // en uzun kayıt 30 MB. Android'de disk kayıt sırasında dolarsa expo-audio uygulamayı düşürür

interface Acik {
  akis: AudioStream
  dosya: ReturnType<typeof kayitYolu>
  tut: FileHandle | null
  yer: number
  veri: (p: Pcm) => void
  birak: () => void
}

let acik: Acik | null = null, kapanis: Promise<unknown> = Promise.resolve()

/** Ses olaydan değil dosyadan okunur: çekirdeğin saydığı her örnek dosyada aynı yerdedir. Olay yalnız "yeni ses var" demektir. */
function ilet(a: Acik) {
  if (!a.tut) return
  const { sampleRate: hiz, channels: kanal } = a.akis
  a.tut.offset = a.yer
  const b = a.tut.readBytesSync(Math.max(0, (a.tut.size ?? 0) - a.yer)), n = b.length - (b.length % (2 * kanal))
  if (!n) return
  a.yer += n
  a.veri({ veri: new Int16Array(b.slice(0, n).buffer), hiz, kanal })
}

const kapat = (son: boolean) => {
  const k = kapat_(son)
  kapanis = k.catch(() => {})
  return k
}

async function kapat_(son: boolean): Promise<Acik | null> {
  const a = acik
  if (!a) return null
  acik = null
  a.birak()
  try {
    await a.akis.stopFileRecordingAsync().catch(() => {})      // akış kendiliğinden durduysa dosya zaten kapanmıştır
    if (son) ilet(a)
  } finally {
    a.tut?.close()
    a.akis.stop()
    a.akis.release()
  }
  return a
}

export const mikrofon: Mikrofon = {
  async izin(iste) {
    const v = await getRecordingPermissionsAsync()
    return v.granted || (iste && v.canAskAgain && (await requestRecordingPermissionsAsync()).granted)
  },

  async basla(ad, veri, kesildi) {
    await kapanis                      // önceki kapanırken açılan mikrofon susar
    if (acik) throw new MisolaHata('mesgul', 'Mikrofon açık')
    if (Paths.availableDiskSpace < YER) throw new MisolaHata('disk', 'Telefonda yer yok')
    const akis = new AudioModule.AudioStream({ sampleRate: 16000, channels: 1, encoding: 'int16' })
    const a: Acik = { akis, dosya: kayitYolu(ad), tut: null, yer: BASLIK, veri, birak: () => L.forEach((d) => d.remove()) }
    const L = [
      akis.addListener('audioStreamBuffer', () => {
        try {
          ilet(a)
        } catch {
          kesildi('kesinti')
        }
      }),
      akis.addListener('audioStreamStatus', (d) => {
        if (!d.isStreaming) kesildi('kesinti')
      }),
      Yerli.addListener('kesinti', (o) => kesildi(o.neden)),
    ]
    acik = a
    try {
      await akis.start()
      await akis.startFileRecordingAsync({ uri: a.dosya.uri, format: 'wav' })
      a.tut = a.dosya.open(FileMode.ReadOnly)
    } catch (e) {
      await kapat(false)
      throw new MisolaHata('mikrofon', String(e))
    }
  },

  async bitir() {
    await kapat(true)
  },

  async vazgec() {
    const a = acik
    try {
      await kapat(false)
    } finally {
      if (a?.dosya.exists) a.dosya.delete()
    }
  },
}
