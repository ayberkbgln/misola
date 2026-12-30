import { Asset } from 'expo-asset'
import { Directory, File, FileMode, Paths } from 'expo-file-system'
import type { SesDosyasi } from '../../cekirdek/kayit.ts'
import Yerli from '../../modules/misola-onnx'
import { Platform } from 'react-native'
import { eskiyenler } from './eskit.ts'

/** Telefonun yedeğine yalnız NOTLAR girer: plugins/yedek.js. Sesler ve modeller bu telefonda kalır. */
export const NOTLAR = new Directory(Paths.document, 'notlar')
export const YEREL = new Directory(Paths.document, 'yerel')
export const MODEL = new Directory(YEREL, 'model')
const SES = new Directory(YEREL, 'ses')
const KAYIT = new Directory(YEREL, 'kayit')

export function klasorler() {
  for (const k of [NOTLAR, YEREL, MODEL, SES, KAYIT]) k.create({ intermediates: true, idempotent: true })
  Yerli.yedekDisi(YEREL.uri)
}

/** Büyük konuşma modeli bu telefonda yürür mü? Yalnız belleği 6 GB ve üstü iPhone'da: orada işi ekran kartı yapıyor. Android'de iş işlemciye kalıyor, çok bekletir. */
export const guclu = () => Platform.OS === 'ios' && Yerli.bellek() > 5e9

/** Yerli modüllerin beklediği düz yol. */
export const yolu = (f: { uri: string }) => decodeURIComponent(f.uri.replace(/^file:\/\//, ''))

/** Uygulamayla gelen dosyanın telefondaki adresi. */
export async function gomulu(modul: number): Promise<File> {
  const a = await Asset.fromModule(modul).downloadAsync()
  return new File(a.localUri!)
}

export const kayitYolu = (ad: string) => new File(KAYIT, ad)
const sesi = (id: string) => new File(SES, id + '.wav')
const at = (f: File) => {
  if (f.exists) f.delete()
}

export const sesDosyasi: SesDosyasi = {
  tara: async () => KAYIT.list().filter((f) => f instanceof File).map((f) => f.name),
  async boyut(ad) {
    const f = kayitYolu(ad)
    return f.exists ? f.size : 0
  },
  async oku(ad, bas, adet) {
    const h = kayitYolu(ad).open(FileMode.ReadOnly)
    try {
      h.offset = bas
      return await h.readBytes(adet)
    } finally {
      h.close()
    }
  },
  // Kaydın aslı not yazılana kadar durur: arada kapanırsa kurtarma onu bulur
  async sakla(id, ad) {
    await kayitYolu(ad).copy(sesi(id), { overwrite: true })
  },
  sesYolu: async (id) => (sesi(id).exists ? sesi(id).uri : null),
  sil: async (yol) => at(yol.startsWith(SES.uri) ? new File(yol) : kayitYolu(yol)),
  async eskit(koru, gun, mb) {
    const L = SES.list().filter((f) => f instanceof File).map((f) => ({ id: f.name.slice(0, -4), boy: f.size, an: f.modificationTime ?? Date.now() }))
    for (const id of eskiyenler(L, koru, Date.now(), gun, mb)) at(sesi(id))
  },
}
