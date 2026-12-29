import { getLocales } from 'expo-localization'
import type { KayitAyari } from '../../cekirdek/kayit.ts'
import type { Dil, Vt } from '../../cekirdek/temel.ts'
import type { Duzeltme } from '../../cekirdek/yazi.ts'
import { DILLER } from '../dil/index.ts'
import { depo } from './depo.ts'

export interface Ayar {
  dil: Dil
  sozluk: readonly string[]
  duzeltme: readonly Duzeltme[]
  sesSakla: '30gun' | 'hemen'
  /** İlk açılış bitti. */
  basladi: boolean
}

/** Gerçek seslerle ölçülene kadar whisper.cpp'nin kendi eşikleri. */
const GUVEN = { minLog: -1, maxSessizlik: .6, sessizLog: -.6, minToken: .35, minAnlasilanPay: .5 }
const BITIS = { susMs: 1600, bosMs: 6000, enMs: 300_000, azMs: 200, basEsik: .5, surEsik: .35 }

const telefon = getLocales()[0]?.languageCode ?? ''
const ILK: Ayar = { dil: telefon in DILLER ? (telefon as Dil) : 'en', sozluk: [], duzeltme: [], sesSakla: '30gun', basladi: false }
export const ayar = depo<Ayar>(ILK)
let vt: Vt

export function ayarKur(v: Vt) {
  vt = v
  vt.calistir('create table if not exists ayar(ad text primary key, v text not null)')
  ayar.koy({ ...ILK, ...Object.fromEntries(vt.hepsi<{ ad: string; v: string }>('select ad, v from ayar').filter((r) => r.ad in ILK).map((r) => [r.ad, JSON.parse(r.v)])) })
}

export function ayarla(yeni: Partial<Ayar>) {
  vt.islem(() => {
    for (const [a, b] of Object.entries(yeni)) vt.calistir('insert or replace into ayar values(?,?)', a, JSON.stringify(b))
  })
  ayar.koy({ ...ayar.al(), ...yeni })
}

export function kelimeEkle(soz: string, yanlis?: string) {
  const a = ayar.al(), s = soz.trim()
  if (!s) return
  ayarla({
    sozluk: [...a.sozluk.filter((q) => q !== s), s],
    ...(yanlis ? { duzeltme: [...a.duzeltme.filter(([x]) => x !== yanlis), [yanlis, s] as const] } : null),
  })
}

export function kelimeCikar(soz: string) {
  const a = ayar.al()
  ayarla({ sozluk: a.sozluk.filter((q) => q !== soz), duzeltme: a.duzeltme.filter(([, y]) => y !== soz) })
}

export const kayitAyari = (): KayitAyari => {
  const a = ayar.al()
  return { dil: a.dil, sozluk: a.sozluk, duzeltme: a.duzeltme, sesSakla: a.sesSakla, guven: GUVEN, bitis: BITIS }
}
