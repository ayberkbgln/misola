import { crc32, harfler, kat, utf8 } from './temel.ts'
import type { Dil, Yon384 } from './temel.ts'

export type HazirKod =
  | 'alisveris' | 'ev' | 'araba' | 'saglik'
  | 'okul' | 'para' | 'yemek' | 'seyahat'
  | 'aile' | 'bahce' | 'spor' | 'kultur'
  | 'hayvan' | 'teknoloji' | 'is' | 'fikir'

export type Sinif = HazirKod | 'yok'
export type Puan<T extends string> = readonly [T, number]

export const KONU: Readonly<Record<HazirKod, Readonly<Record<Dil, string>>>> = {
  alisveris: { tr: 'Alışveriş', en: 'Shopping', de: 'Einkauf', es: 'Compras', fr: 'Courses' },
  ev: { tr: 'Ev', en: 'Home', de: 'Zuhause', es: 'Casa', fr: 'Maison' },
  araba: { tr: 'Araba', en: 'Car', de: 'Auto', es: 'Coche', fr: 'Voiture' },
  saglik: { tr: 'Sağlık', en: 'Health', de: 'Gesundheit', es: 'Salud', fr: 'Santé' },
  okul: { tr: 'Okul', en: 'School', de: 'Schule', es: 'Estudios', fr: 'École' },
  para: { tr: 'Para', en: 'Money', de: 'Finanzen', es: 'Dinero', fr: 'Argent' },
  yemek: { tr: 'Yemek', en: 'Food', de: 'Kochen', es: 'Cocina', fr: 'Cuisine' },
  seyahat: { tr: 'Seyahat', en: 'Travel', de: 'Reisen', es: 'Viajes', fr: 'Voyages' },
  aile: { tr: 'Aile ve arkadaşlar', en: 'Family and friends', de: 'Familie und Freunde', es: 'Familia y amigos', fr: 'Famille et amis' },
  bahce: { tr: 'Bahçe', en: 'Garden', de: 'Garten', es: 'Jardín', fr: 'Jardin' },
  spor: { tr: 'Spor', en: 'Sport', de: 'Sport', es: 'Deporte', fr: 'Sport' },
  kultur: { tr: 'Film ve kitap', en: 'Film and books', de: 'Filme und Bücher', es: 'Cine y libros', fr: 'Films et livres' },
  hayvan: { tr: 'Evcil hayvan', en: 'Pets', de: 'Haustiere', es: 'Mascotas', fr: 'Animaux' },
  teknoloji: { tr: 'Teknoloji', en: 'Tech', de: 'Technik', es: 'Tecnología', fr: 'Technologie' },
  is: { tr: 'İş', en: 'Work', de: 'Arbeit', es: 'Trabajo', fr: 'Travail' },
  fikir: { tr: 'Fikirler', en: 'Ideas', de: 'Ideen', es: 'Ideas', fr: 'Idées' }
}

const es: Partial<Record<HazirKod, string>> = {
  alisveris: 'market pazar alinacaklar groceries lista',
  ev: 'evim house haus wohnung hogar',
  araba: 'otomobil arac arabam auto',
  okul: 'ders dersler universite university',
  para: 'butce faturalar budget finance',
  yemek: 'tarif tarifler mutfak recipes rezepte recetas recettes',
  seyahat: 'tatil gezi trip urlaub vacaciones vacances',
  aile: 'aile arkadaslar family familie familia famille',
  bahce: 'bitkiler cicekler plants pflanzen plantas plantes',
  spor: 'antrenman fitness gym training',
  kultur: 'film filmler dizi kitap kitaplar muzik books movies',
  hayvan: 'kedi kopek kedim kopegim cat dog katze hund',
  teknoloji: 'bilgisayar telefon internet computer',
  is: 'isler ofis office buro job',
  fikir: 'fikir fikirlerim projeler projelerim idea idee projects projekte proyectos projets'
}

export const SAY = 8192
const kodlar = Object.keys(KONU) as HazirKod[]
const sira: Sinif[] = [...kodlar, 'yok']
const adlar = new Map<string, HazirKod>()
for (const k of kodlar) {
  for (const a of Object.values(KONU[k])) adlar.set(kat(a), k)
  for (const a of es[k]?.split(' ') ?? []) adlar.set(a, k)
}

export interface Hazir {
  readonly var: boolean
  readonly sira: readonly Sinif[]
  readonly orta: Float32Array
  kod(ad: string): HazirKod | null
  ad(kod: HazirKod, dil: Dil): string
  pay(v: Yon384, metin: string): Float64Array
  puan(v: Yon384 | null, metin: string): Puan<Sinif>[]
}

export function izler(metin: string): number[] {
  const iz = new Set<number>()
  for (const w of kat(metin).match(harfler) ?? []) {
    const h = [...w]
    if (h.length >= 3) for (const n of [4, 6])
      iz.add(crc32(utf8(n + h.slice(0, n).join(''))) % SAY)
  }
  return [...iz].sort((a,b) => a - b)
}

function agirlik(veri: Uint8Array | null) {
  if (!veri || veri.length !== 584804) return null
  const b = veri.byteOffset % 4 ? new Uint8Array(veri) : veri
  const d = new DataView(b.buffer, b.byteOffset)
  if (String.fromCharCode(...b.subarray(0, 8)) !== 'MISOKON1'
    || [1,384,17,SAY,b.length,crc32(b.subarray(32))].some((x,i) => x !== d.getUint32(8 + i*4, true))) return null
  const w = new Float32Array(b.buffer, b.byteOffset + 32, (b.length - 32) / 4)
  return w.every(Number.isFinite) ? w : null
}

export function hazirOku(veri: Uint8Array | null): Hazir {
  const w = agirlik(veri)
  const orta = w?.subarray(6545, 6929) ?? new Float32Array(384)

  function pay(v: Yon384, metin: string): Float64Array {
    if (!w) return new Float64Array()
    const x = v.map((a,i) => a - orta[i]!)
    const boy = Math.sqrt(x.reduce((s,a) => s + a*a, 0)) + 1e-9
    const z = new Float64Array(17)
    for (let i = 0; i < 384; i++) {
      const a = x[i]! / boy
      for (let j = 0; j < 17; j++) z[j] = z[j]! + a * w[i*17+j]!
    }
    const I = izler(metin)
    for (let j = 0; j < 17; j++) {
      let k = 0
      for (const i of I) k += w[6929 + i*17 + j]!
      z[j] = z[j]! + w[6528+j]! + k / Math.sqrt(I.length || 1)
    }
    const en = Math.max(...z)
    const p = z.map(a => Math.exp(a - en))
    const top = p.reduce((s,a) => s + a, 0)
    return p.map(a => a / top)
  }

  return {
    var: !!w, sira, orta, pay,
    kod: ad => adlar.get(kat(ad)) ?? null,
    ad: (k, dil) => KONU[k][dil],
    puan(v, t) {
      if (!w || !v) return []
      const p = pay(v, t)
      return sira.map((k,i) => [k, p[i]!] as const).sort((a,b) => b[1] - a[1])
    }
  }
}
