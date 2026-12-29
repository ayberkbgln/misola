import { SOZ, RAKAM, BIRLESIK, BOSLUK } from './harf.ts'

export type Dil = 'tr' | 'en' | 'de' | 'es' | 'fr'
export type Id = string
export type Hex = string
export type Tarih = string
export type Yon384 = Float32Array

export type Parametre = string | number | null | Uint8Array

export interface Vt {
  calistir(sql: string, ...p: Parametre[]): {
    degisen: number
    sonId: number
  }
  tek<T>(sql: string, ...p: Parametre[]): T | null
  hepsi<T>(sql: string, ...p: Parametre[]): T[]
  islem<T>(f: () => T): T
}

export interface Saat {
  simdi(): number
  tekduze(): number
  tarih(ms: number): Tarih
}

export interface Kimlik {
  hex(bayt: number): Hex
}

export interface Yon {
  readonly surum: number
  readonly var: boolean
  hazir(metin: string): Yon384 | null
  bul(metin: string): Promise<Yon384 | null>
  birak(): Promise<void>
}

export interface Zamanlayici {
  sonra(ms: number, f: () => void): () => void
  nefes(): Promise<void>
}

export type HataKodu =
  | 'bos' | 'degismis' | 'bulunamadi' | 'gecersiz'
  | 'mesgul' | 'izin' | 'mikrofon' | 'disk'
  | 'model' | 'ses' | 'veritabani' | 'iptal'

export class MisolaHata extends Error {
  readonly kod: HataKodu
  readonly id?: Id

  constructor(kod: HataKodu, mesaj: string, id?: Id) {
    super(mesaj)
    this.name = 'MisolaHata'
    this.kod = kod
    if (id !== undefined) this.id = id
  }
}

function sinif(cift: readonly number[]) {
  let bas = 0, s = ''
  const kod = (n: number) => '\\u{' + n.toString(16) + '}'
  for (let i = 0; i < cift.length; i += 2) {
    bas += cift[i]!
    const son = bas + cift[i + 1]! - 1
    s += kod(bas) + (son > bas ? '-' + kod(son) : '')
  }
  return '[' + s + ']'
}

export const soz = sinif(SOZ)
export const bosluk = sinif(BOSLUK)
const isaret = new RegExp(sinif(BIRLESIK), 'gu')
export const rakam = sinif(RAKAM)
export const harfler = new RegExp('(?:(?!_|' + rakam + ')' + soz + ')+', 'gu')
const sayi = new RegExp('^' + rakam + '+$', 'u')
const ara = new RegExp(bosluk + '+', 'gu')
const kelime = new RegExp('(?:(?!_)' + soz + ')+', 'gu')

export function kelimeler(t: string): string[] {
  return t.match(kelime) ?? []
}

export function kat(t: string): string {
  return t.toLowerCase().replace(/ı/g, 'i').replace(/ß/g, 'ss')
    .normalize('NFKD').replace(isaret, '')
}

export function iz(t: string): [string, number[]] {
  const y: number[] = []
  let h = '', i = 0
  for (const c of t) {
    const q = c === '’' ? "'" : kat(c)
    h += q
    for (let j = 0; j < q.length; j++) y.push(i)
    i += c.length
  }
  y.push(i)
  return [h, y]
}

export function temiz_ad(t: string, en = 60): string {
  const kes = (s: string) => s.replace(/^[ .]+|[ .]+$/g, '')
  t = kes(t.normalize('NFC').replace(/[<>:"/\\|?*#^\[\]\x00-\x1f]/g, ' ').replace(ara, ' '))
  t = kes([...t].slice(0, en).join(''))
  return /^(con|prn|aux|nul|(?:com|lpt)[1-9])$/.test(t.split('.')[0]!.toLowerCase()) ? t + '_' : t
}

const bos = new Set(`acaba ama ancak artik asla aslinda ayni bana bazi belki ben beni benim ben bir biraz biri
birkac bizim boyle bu buna bunu bunun bunlar burada cok cunku daha dahi de degil diye dolayi
en fakat gene gibi gore hala hangi hem hemen hep hepsi her icin ile ilgili ise iste kadar
kendi kez ki kim lazim mi mu ne neden nasil o olan olarak oldu olsa olsun olacak olur ona
once onu onun onlar orada oyle pek sadece sanki sen sey seyi simdi sonra sana su suna sunu
tam tekrar tum uzere var ve veya ya yani yine yok yoksa zaten gerek gerekiyor falan filan
unutma unutmayayim bugun yarin dun hafta aksam sabah gun saat ay yil bakayim alayim olabilir
istiyorum lazim yapayim bakmam edeyim gelsin kalsin guzel iyi yeni eski ilk son iki uc dort
bes
about after again all also and any are because been before but can could did does for from
get had has have her him his how into its just like make maybe more must need needs new not
now off one only our out over really remember should some that the their them then there
these they thing this those through too two under until very want was way were what when
where which while who will with would you your today tomorrow tonight week morning next last
first try ask check don
aber alle als also am an auch auf aus bei bis bitte da dann das dass dem den der des die dies
diese diesen doch ein eine einem einen einer erst es fur ganz gut haben hat heute hier ich
ihr im immer in ist ja jetzt kann kein keine konnen lieber mal man mehr mein meine mit morgen
muss mussen nach nicht noch nur oder ohne schon sehr sich sie sind so soll sollte sollten
uber um und uns unser vom von vor war was weil wenn werden wie wieder wir wird wo woche zu
zum zur zwei vielleicht unbedingt nachste letzte einfach beim etwas
algo antes aqui asi cada como con cual cuando dar del desde despues donde dos ella entre era
esa ese eso esta este esto hacer hasta hay las los mas mejor mucho muy nada nos otra otro
para pero poco por porque puede que quiero ser sin sobre solo son tambien tengo tiene todo
una uno voy hoy manana semana
alors apres aussi autre avant avec bien cela ces cette chez comme dans des deux donc elle
encore est etre fait faire faut fois ici jour leur les mais meme mes moi mon notre nous par
pas peu plus pour quand que qui sans ses son sont sur tout tous tres une vous demain semaine
buy change bring take send call tell finish start kaufen wechseln holen bringen anrufen
comprar cambiar llamar acheter changer appeler`.split(/[ \n]+/))
// Yalnız tek kelimede sınandığından nokta her zaman bir sözcük karakteridir.
const eylem = /^(?:al|yap|et|ed|ol|git|gid|gel|ver|bak|koy|at|kal|sor|bul|gor|yaz|ekle|dusun|unut|hatirla|degis|degistir|iste|basla|bit|bitir|hallet|halled|cikar|cikart|getir|gotur|goster|kullan|soyle|konus|gonder|birak|dene)(?:[iu]?l)?m?(?:y?[aeiu]?c[ae][kgm].*|[iuae]?yor.*|[ae]?m[ae]li.*|m[ae]li.*|[ae]y[iu]m|[ae]lim|[dt][iu][mk]?|s[iu]n|m[ae](?:[kym].{0,3})?|m[iu]s.*)$/u

export function ozellik(t: string): string[] {
  const o: string[] = []
  for (const w of kelimeler(kat(t))) {
    const h = [...w]
    if (h.length >= 3 && !bos.has(w) && !sayi.test(w) && !eylem.test(w))
      o.push(h.slice(0, 4).join(''))
  }
  return o
}

export function karsilastir(a: string, b: string): number {
  for (let i = 0; i < a.length && i < b.length;) {
    const x = a.codePointAt(i)!, y = b.codePointAt(i)!
    if (x !== y) return x - y
    i += x > 65535 ? 2 : 1
  }
  return a.length - b.length
}

export function utf8(t: string): Uint8Array {
  const b = new Uint8Array(t.length * 3)
  let i = 0
  for (const c of t) {
    let n = c.codePointAt(0)!
    if (n >= 0xd800 && n <= 0xdfff) n = 0xfffd
    if (n < 128) b[i++] = n
    else {
      if (n < 2048) b[i++] = 192 | (n >> 6)
      else {
        if (n < 65536) b[i++] = 224 | (n >> 12)
        else {
          b[i++] = 240 | (n >> 18)
          b[i++] = 128 | ((n >> 12) & 63)
        }
        b[i++] = 128 | ((n >> 6) & 63)
      }
      b[i++] = 128 | (n & 63)
    }
  }
  return b.subarray(0, i)
}

const tablo = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let j = 0; j < 8; j++) n = (n >>> 1) ^ (n & 1 ? 0xedb88320 : 0)
  return n
})

export function crc32(b: Uint8Array): number {
  let c = -1
  for (let i = 0; i < b.length; i++) c = (c >>> 8) ^ tablo[(c ^ b[i]!) & 255]!
  return ~c >>> 0
}

const K = [
  0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
  0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
  0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
  0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
  0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
  0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
  0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
  0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
]

function don(x: number, n: number) {
  return (x >>> n) | (x << (32 - n))
}

export function sha256(veri: Uint8Array): Hex {
  const blok = new DataView(new ArrayBuffer(Math.ceil((veri.length + 9) / 64) * 64))
  new Uint8Array(blok.buffer).set(veri)
  blok.setUint8(veri.length, 128)
  blok.setUint32(blok.byteLength - 8, veri.length >>> 29)
  blok.setUint32(blok.byteLength - 4, veri.length * 8)
  const durum = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
  const w = new Uint32Array(64)
  for (let j = 0; j < blok.byteLength; j += 64) {
    let a = durum[0]!, b = durum[1]!, c = durum[2]!, d = durum[3]!
    let e = durum[4]!, f = durum[5]!, g = durum[6]!, h = durum[7]!
    for (let i = 0; i < 64; i++) {
      if (i < 16) w[i] = blok.getUint32(j + 4 * i)
      else {
        const x = w[i - 15]!, y = w[i - 2]!
        w[i] = w[i - 16]! + (don(x,7) ^ don(x,18) ^ (x >>> 3))
          + w[i - 7]! + (don(y,17) ^ don(y,19) ^ (y >>> 10))
      }
      const t = h + (don(e,6) ^ don(e,11) ^ don(e,25)) + ((e & f) ^ (~e & g)) + K[i]! + w[i]!
      const u = (don(a,2) ^ don(a,13) ^ don(a,22)) + ((a & b) ^ (b & c) ^ (a & c))
      h = g; g = f; f = e; e = (d + t) | 0
      d = c; c = b; b = a; a = (t + u) | 0
    }
    const son = [a,b,c,d,e,f,g,h]
    for (let i = 0; i < 8; i++) durum[i] = (durum[i]! + son[i]!) >>> 0
  }
  return durum.map(n => n.toString(16).padStart(8, '0')).join('')
}

export function oz(t: string): Hex {
  return sha256(utf8(t)).slice(0, 32)
}

export function ozet(t: string): Hex {
  return oz(t).slice(0, 24)
}
