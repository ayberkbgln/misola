import { BLOK, HIZ, db, duzey, gurluk, ornekleyiciKur, yorum } from '../../cekirdek/ses.ts'
import { MisolaHata } from '../../cekirdek/temel.ts'
import type { Soz } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { istek } from './istek.ts'
import { mikrofon } from './mikrofon.ts'
import { vad } from './vad.ts'

const SURE = 4 * HIZ

/** Mikrofonu dört saniye dinler, not almaz. Ses dosyası hemen silinir. */
export async function mikrofonDene(seviye: (v: number) => void): Promise<Soz> {
  if (uygulama.al().m!.kayit.durum().asama === 'dinliyor') throw new MisolaHata('mesgul', 'Kayıt sürüyor')
  if (!(await mikrofon.izin(true))) return 'izinKapali'
  await vad.sifirla()
  const olcum: [number, number][] = []
  let kalan = new Int16Array(0), dolu = 0, orn: ReturnType<typeof ornekleyiciKur> | null = null, sira = Promise.resolve(), yeter = () => {}, acik = false
  const bitti = new Promise<void>((r) => (yeter = r)), saat = setTimeout(yeter, 6000), birak = istek.dinle(() => yeter())      // bu sırada not istenirse deneme biter
  try {
    await mikrofon.basla('deneme.wav', (p) => {
      orn ??= ornekleyiciKur(p.hiz, p.kanal)
      const y = orn.ver(p.veri), t = new Int16Array(kalan.length + y.length)
      t.set(kalan)
      t.set(y, kalan.length)
      const n = t.length - (t.length % BLOK)
      for (let i = 0; i < n; i += BLOK) {
        const b = t.subarray(i, i + BLOK)
        seviye(gurluk(b))
        sira = sira.then(async () => void olcum.push([db(b), await vad.ver(b)])).catch(yeter)
      }
      kalan = t.slice(n)
      if ((dolu += n) >= SURE) yeter()
    }, yeter)
    acik = true
    await bitti
  } finally {
    clearTimeout(saat)
    birak()
    if (acik) await mikrofon.vazgec()      // açamadıysak mikrofon süren bir kaydındır
  }
  await sira
  const y = yorum(...duzey(olcum))
  return y === 'iyi' ? 'miIyi' : y === 'kisik' ? 'miKisik' : y === 'gurultu' ? 'miGurultu' : 'miYok'
}
