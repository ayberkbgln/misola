import { Platform } from 'react-native'
import { DownloadTask, File, Paths, type DownloadPauseState } from 'expo-file-system'
import type { Vt } from '../../cekirdek/temel.ts'
import { MODEL, guclu } from './dosya.ts'
import { depo } from './depo.ts'

export type ModelAdi = 'yazi' | 'anlam'
interface Model {
  dosya: string
  url: string
  boy: number
  sha: string
}

export const KUCUK: Model = {
  dosya: 'whisper-small-q5_1.bin',
  url: 'https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-small-q5_1.bin',
  boy: 190_085_487,
  sha: 'ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb',
}
const BUYUK: Model = {
  dosya: 'whisper-turbo-q5_0.bin',
  url: 'https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo-q5_0.bin',
  boy: 574_041_195,
  sha: '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2',
}
export const MODELLER: Record<ModelAdi, Model> = {
  yazi: guclu() ? BUYUK : KUCUK,
  anlam: {
    dosya: 'e5-small-int8.onnx',
    url: 'https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_int8.onnx',
    boy: 118_054_593,
    sha: '4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c',
  },
}
const ADLAR: ModelAdi[] = ['yazi', 'anlam']
const PAY = 300e6                    // indirdikten sonra telefonda kalması gereken yer
export const mb = (n: number) => Math.ceil(n / 1e6)

/** Dosya yerine ancak özeti tuttuktan sonra konur; boyu tutuyorsa sağlamdır. */
function inmis(m: Model): File | null {
  const f = new File(MODEL, m.dosya)
  return f.exists && f.size === m.boy ? f : null
}

/** Büyük konuşma modeli inene kadar önceden inmiş küçüğü çalışır. */
export const modelYolu = (ad: ModelAdi): File | null => inmis(MODELLER[ad]) ?? (ad === 'yazi' ? inmis(KUCUK) : null)

/** Büyüğü indiyse küçüğün yeri boşalır. Yalnız açılışta: küçüğü o sırada yükleyen olmaz. */
function kucukSil() {
  if (MODELLER.yazi === KUCUK || !inmis(MODELLER.yazi)) return
  for (const ek of ['', '.parca']) {
    const f = new File(MODEL, KUCUK.dosya + ek)
    try { if (f.exists) f.delete() } catch { /* Bir sonraki açılışta yine denenir. */ }
  }
}

export type Inis =
  | { hal: 'yok' | 'iniyor' | 'durdu'; inen: number; toplam: number }
  | { hal: 'hazir' }
  | { hal: 'yer_yok'; gereken: number }

let toplam = MODELLER.yazi.boy + MODELLER.anlam.boy
export const inis = depo<Inis>({ hal: 'yok', inen: 0, toplam })
let vt: Vt, is: DownloadTask | null = null, suren: Promise<void> | null = null
let dur = false, surdur = false, yalnizKontrol = false

type Kayit = DownloadPauseState & { inen?: number }

function durum(ad: ModelAdi) {
  const m = MODELLER[ad], parca = new File(MODEL, m.dosya + '.parca')
  const boy = parca.exists ? parca.size : 0
  let k: Kayit | null = null
  if (Platform.OS === 'android' && boy > 0 && boy < m.boy) {
    k = { url: m.url, fileUri: parca.uri, isDirectory: false, resumeData: String(boy), inen: boy }
  } else if (Platform.OS === 'ios') {
    // iPhone'da URLSession duraklatma verisi bırakmadıysa baştan başlanır.
    const v = vt.tek<{ v: string }>('select v from inis where ad=?', ad)?.v
    if (v) {
      const kayit: Kayit = JSON.parse(v)
      if (kayit?.url === m.url && kayit.resumeData) k = { ...kayit, fileUri: parca.uri }
    }
  }
  const tam = boy === m.boy
  return { ad, m, parca, tam, k, inen: tam ? boy : k?.inen ?? 0 }
}

const eksikler = () => ADLAR.filter(ad => !inmis(MODELLER[ad])).map(durum)
const kalan = (liste: ReturnType<typeof eksikler>) => liste.reduce((n, q) => n + q.m.boy - q.inen, 0)

export function modelKur(v: Vt) {
  vt = v
  vt.calistir('create table if not exists inis(ad text primary key, v text not null)')
  kucukSil()
  const liste = eksikler()
  if (!liste.length) return inis.koy({ hal: 'hazir' })
  toplam = liste.reduce((n, q) => n + q.m.boy, 0)      // inmiş olan sayılmaz: düğme gerçekten ineni yazar
  if (liste.some(q => q.tam)) return void baslat(true)
  const inen = toplam - kalan(liste)
  inis.koy({ hal: inen || liste.some(q => q.k) ? 'durdu' : 'yok', inen, toplam })
}

/** Durdurma daha bitmemişse bitmesini bekler, yoksa "sürdür" boşa gider. */
export function indir(): Promise<void> {
  if (!suren || !dur) return baslat(false)
  surdur = true
  return suren.then(() => surdur ? baslat(false) : undefined)
}

function baslat(kontrol: boolean) {
  if (suren) {
    if (!kontrol) yalnizKontrol = false
    return suren
  }
  yalnizKontrol = kontrol
  dur = false
  suren = Promise.resolve().then(indir_).catch(durdu).finally(() => {
    suren = is = null
  })
  return suren
}

async function indir_(): Promise<void> {
  const liste = eksikler()
  let once = toplam - kalan(liste), atlandi = false
  for (const { ad, m, parca, tam, k, inen } of liste) {
    if (dur) return durdu()
    if (!tam && yalnizKontrol) { atlandi = true; continue }
    const gereken = m.boy - inen + PAY
    if (!tam && Paths.availableDiskSpace < gereken) return inis.koy({ hal: 'yer_yok', gereken: mb(gereken) })
    inis.koy({ hal: 'iniyor', inen: once, toplam })
    if (dur) return durdu()
    vt.calistir('delete from inis where ad=?', ad)
    if (!tam) {
      let yazilan = inen
      const ayar = { sessionType: 'background' as const, onProgress: (p: { bytesWritten: number }) => {
        if (dur || is !== gorev) return
        yazilan = p.bytesWritten
        inis.koy({ hal: 'iniyor', inen: once - inen + yazilan, toplam })
      } }
      if (!k && parca.exists) parca.delete()
      const gorev = is = k ? DownloadTask.fromSavable(k, ayar) : File.createDownloadTask(m.url, parca, ayar)
      const son = await (k ? gorev.resumeAsync() : gorev.downloadAsync())
      is = null
      if (!son) {
        if (gorev.state === 'paused' && Platform.OS === 'ios') {
          const bilgi = gorev.savable()
          if (bilgi.resumeData) vt.calistir('insert or replace into inis values(?,?)', ad, JSON.stringify({ ...bilgi, inen: yazilan }))
        }
        return durdu()
      }
      if (dur) return durdu()
    }
    if (parca.size !== m.boy || (await parca.digest('SHA-256')).toLowerCase() !== m.sha) {
      parca.delete()
      return durdu()
    }
    if (dur) return durdu()
    parca.moveSync(new File(MODEL, m.dosya), { overwrite: true })
    once += m.boy - inen
  }
  if (atlandi && !yalnizKontrol) return indir_()
  if (atlandi) return durdu()
  inis.koy({ hal: 'hazir' })
}

function durdu() {
  is = null
  const s = inis.al()
  inis.koy({ hal: 'durdu', inen: 'inen' in s ? s.inen : 0, toplam })
}

export async function durdur() {
  surdur = false
  if (!suren || dur) return
  dur = true
  const i = is
  durdu()
  if (i?.state === 'active') {
    try { await i.pauseAsync() } catch { /* Görev bu sırada bitebilir. */ }
  }
}
