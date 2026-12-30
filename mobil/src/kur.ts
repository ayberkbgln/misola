import { AppState, Platform } from 'react-native'
import { defterAc } from '../cekirdek/defter.ts'
import { hazirOku } from '../cekirdek/hazir.ts'
import { kayitKur, type Kayit, type KayitOlay } from '../cekirdek/kayit.ts'
import { yerKur } from '../cekirdek/konu.ts'
import { misolaKur, type Misola } from '../cekirdek/misola.ts'
import { anlamKur, ayiriciOku, yonDeposuKur, type Anlam, type AnlamYerel } from '../cekirdek/parca.ts'
import { MisolaHata, type Id } from '../cekirdek/temel.ts'
import Yerli from '../modules/misola-onnx'
import { ayar, ayarKur, kayitAyari } from './bag/ayar.ts'
import { depo } from './bag/depo.ts'
import { esitlemeKur } from './bag/esit.ts'
import { NOTLAR, YEREL, gomulu, klasorler, sesDosyasi, yolu } from './bag/dosya.ts'
import { mikrofon } from './bag/mikrofon.ts'
import { MODELLER, inis, modelKur, modelYolu } from './bag/model.ts'
import { kimlik, saat, zaman } from './bag/saat.ts'
import { taramaVad, vad, vadYukle } from './bag/vad.ts'
import { vtAc } from './bag/vt.ts'
import { whisper } from './bag/whisper.ts'

const anlamYerel: AnlamYerel = { yukle: (y) => Yerli.anlamYukle(y), yon: (i) => Yerli.anlamYon([...i]), birak: () => Yerli.anlamBirak() }

/** nesil, defter her değiştiğinde artar; ekranlar buna bakar. */
export const uygulama = depo<{ m: Misola | null; nesil: number }>({ m: null, nesil: 0 })
const dinleyen = new Set<(o: KayitOlay) => void>()

export function kayitDinle(f: (o: KayitOlay) => void) {
  dinleyen.add(f)
  return () => void dinleyen.delete(f)
}

let acilis: Promise<void> | null = null

/** İki çekirdek aynı kayıtları işlemesin: kaç kez çağrılırsa çağrılsın bir kez açılır. Açılamazsa bir daha denenebilir. */
export const ac = () => (acilis ??= kur().catch((e) => {
  acilis = null
  throw e
}))

async function kur() {
  klasorler()
  const not = vtAc('misola.db', NOTLAR.uri), yerel = vtAc('yerel.db', YEREL.uri), anlamVt = vtAc('anlam.db', YEREL.uri)
  ayarKur(not)
  modelKur(yerel)
  const hazir = hazirOku(await (await gomulu(require('../veri/konular.bin'))).bytes()), dil = () => ayar.al().dil

  let anlam: Anlam | null = null
  async function anlamAc() {
    const f = modelYolu('anlam')
    if (!f || anlam) return
    const ayirici = ayiriciOku(await (await gomulu(require('../veri/parca.bin'))).bytes())
    anlam = anlamKur({ ayirici, yerel: anlamYerel, yol: yolu(f), depo: yonDeposuKur(anlamVt, MODELLER.anlam.sha), zaman })
  }
  await anlamAc()

  const defter = defterAc({ vt: not, yerel, saat, kimlik }), yer = yerKur({ hazir, anlam: () => anlam, dil })
  not.calistir("insert into ara(ara, rank) values('secure-delete', 1)")      // silinen notun sözleri arama dizininde de kalmaz
  const kayit = kayitKur({ defter, yer, saat, kimlik, zaman, mikrofon, yerel, depo: sesDosyasi, vad, taramaVad, whisper, ayar: kayitAyari })
  const m = misolaKur({ defter, kayit, yer, anlam: () => anlam, hazir, saat, zaman, dil })
  const yenile = () => uygulama.koy({ m, nesil: uygulama.al().nesil + 1 })
  defter.dinle(yenile)
  kayit.dinle((o) => dinleyen.forEach((f) => f(o)))
  yenile()
  esitlemeKur(defter)
  void vadYukle().catch(() => {})
  let bakildi = 0
  const bakim = async () => {
    bakildi = Date.now()
    await kayit.bakim()
    defter.bakim()
  }
  // Yarım kalan kayıtlar arkada yazıya döner, yeni kayıt bunu beklemez
  void m.baslat().then(bakim).catch(() => {})

  let yazi = !!modelYolu('yazi')
  inis.dinle(() => {
    if (!yazi && modelYolu('yazi')) {
      yazi = true
      void kayit.kurtar().then(() => kayit.kurtar())      // süren tarama model yokken geçtiklerine dönmez
    }
    if (!anlam && inis.al().hal === 'hazir') void anlamAc().then(() => m.anlamGeldi()).catch(() => {})
  })
  // Android'de kutucuk açık ekrana gelirken uygulama bir an duraklar. Gerçekten arkaya gitmediyse kayıt sürer.
  const arkaya = async () => {
    if (Platform.OS === 'android' && (!(await Yerli.arkada().catch(() => true)) || AppState.currentState !== 'background')) return
    await kayit.arkaPlan('arka_plan').finally(() => not.topla())
  }
  AppState.addEventListener('change', (h) => {
    if (h === 'background') void arkaya()
    if (h === 'active') void kayit.onPlan()
    if (h === 'active' && bakildi && Date.now() - bakildi > 864e5) void bakim().catch(() => {})
  })
  AppState.addEventListener('memoryWarning', () => {
    void m.bellekUyarisi()
    void whisper.birak()
  })
}

const onPlanda = () => new Promise<void>((r) => {
  if (AppState.currentState === 'active') return r()
  const d = AppState.addEventListener('change', (h) => {
    if (h !== 'active') return
    d.remove()
    r()
  })
})

/** Önceki kaydın mikrofonu kapanıyorsa bitmesini bekler. */
const serbest = (kayit: Kayit) => new Promise<void>((r) => {
  if (kayit.durum().asama !== 'kapatiliyor') return r()
  const birak = kayit.dinle((o) => {
    if (o.tur !== 'durum' || o.durum.asama === 'kapatiliyor') return
    birak()
    setTimeout(r, 0)                                     // kayıt, bildirimin hemen ardından serbest kalıyor
  })
})

/** İzin penceresi Android'de uygulamayı arka plana atar; geri dönmeden kayıt başlamaz. Bu arada ekrandan çıkıldıysa hiç başlamaz. */
export async function kaydaBasla(vazgecti: () => boolean): Promise<Id> {
  if (!(await mikrofon.izin(true))) throw new MisolaHata('izin', 'Mikrofon izni yok')
  await onPlanda()
  if (vazgecti()) throw new MisolaHata('iptal', 'Ekrandan çıkıldı')
  const { kayit } = uygulama.al().m!
  await serbest(kayit)
  if (vazgecti()) throw new MisolaHata('iptal', 'Ekrandan çıkıldı')
  void kayit.onPlan()
  const id = await kayit.basla()
  if (!vazgecti()) return id
  await kayit.vazgec(id)                                 // mikrofon açılırken çıkıldı, daha bir şey söylenmedi
  throw new MisolaHata('iptal', 'Ekrandan çıkıldı', id)
}
