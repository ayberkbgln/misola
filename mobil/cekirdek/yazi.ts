import { KONU } from './hazir.ts'
import { kat, soz, bosluk, harfler } from './temel.ts'
import type { Dil } from './temel.ts'

export type Duzeltme = readonly [string, string]
export type Kusku = readonly [soz: string, alternatif: string]

export interface Token {
  metin: string
  p: number | null
  plog: number | null
}

export interface Bolum {
  metin: string
  basMs: number
  sonMs: number
  avgLogprob: number | null
  noSpeechProb: number | null
  tokenler: readonly Token[]
}

export interface Cozum {
  metin: string
  dil: Dil
  bolumler: readonly Bolum[]
}

export interface GuvenAyari {
  minLog: number
  maxSessizlik: number
  sessizLog: number
  minToken: number
  minAnlasilanPay: number
}

export interface Guven {
  anladi: boolean
  tahmin: string
  kusku: readonly Kusku[]
  oran: number
}

export interface YaziAyari {
  dil: Dil
  sozluk: readonly string[]
  duzeltme: readonly Duzeltme[]
  guven: GuvenAyari
}

export interface Whisper {
  yukle(yol: string): Promise<void>
  coz(
    pcm: Int16Array,
    ayar: YaziAyari
  ): {
    dur(): void
    sonuc: Promise<Cozum>
  }
  birak(): Promise<void>
}

const kaliplar = [
  '(ceviri ve )?altyazi(lar)?( m k)?',
  'izlediginiz icin (cok )?tesekkur(ler)?( ederim| ederiz| ediyorum)?',
  'bir sonraki videoda (gorusmek uzere|gorusuruz)( hosca ?kal(in)?)?',
  '(kanal[^ ]+ )?abone ol(un|mayi( [^ ]+){0,6} unutmayin)',
  '(bu )?videoyu begen[^ ]*( [^ ]+){0,6} unutmayin',
  '(thanks|thank you)( so much| very much)? for watching( this video)?',
  'please( like and)? subscribe( to (my|our|the) channel)?',
  'subtitles?( made)? by the amara org community',
  'untertitel (der amara org community|im auftrag des zdf.{0,24}|von stephanie geiges)',
  'vielen dank fur( ?s| das) zuschauen',
  'sous titres realises (par|para) la communaute d amara org',
  'sous titrage (societe radio canada|st 501)',
  'merci d avoir regarde (cette |la )?video',
  'subtitulos( realizados)? por la comunidad de amara org',
  'gracias por ver( el| este)? video'
].join('|')
const uydurma = new RegExp('^(?:' + kaliplar + ')(?: (?:' + kaliplar + '))*$', 'u')
const kelime = new RegExp(soz + '+', 'gu')
const ara = new RegExp(bosluk + '+', 'gu')
const harf = new RegExp(soz, 'u')
const tekrar = new RegExp('(^|[^' + soz.slice(1) + ')(' + soz + '[^.!?]{7,}?)(?:[ ,.;!?]+\\2){2,}', 'gu')

export function kalip(t: string): boolean {
  return uydurma.test((kat(t).match(kelime) ?? []).join(' '))
}

// Model kendi adını ancak böyle tanıyor, "bi" gibi sözleri de olduğu gibi yazıyor. 160 kayıtta ölçüldü (MIMARI.md).
const IPUCU: Readonly<Record<Dil,string>> = {
  tr: 'Misola. Misola, bi not al.',
  en: 'Misola. Misola, take a note.',
  de: 'Misola. Misola, mach mal eine Notiz.',
  es: 'Misola. Misola, toma nota.',
  fr: 'Misola. Misola, prends une note.',
}

/** Çözümden önce modele verilen söz: hazır konular, kullanıcının kelimeleri, Misola. Uzunsa model başını atar, en gereklisi sonda durur.
 * Baştaki boşluk şart: modelin sözleri boşlukla başlar, onsuz adı parçalı duyuyor. */
export function ipucu(dil: Dil, sozluk: readonly string[]): string {
  return ' ' + [...Object.values(KONU).map((k) => k[dil]), ...sozluk].join(', ') + '. ' + IPUCU[dil]
}

/** Boş seste model ipucunun kendisini yazabiliyor: "Misola. Misola, bi not al." ya da bunun yarım kalmış tekrarları. */
export function yanki(t: string, dil: Dil, sozluk: readonly string[]): boolean {
  const ayir = (q: string): string[] => kat(q).match(kelime) ?? []
  const [, ...son] = ayir(IPUCU[dil]), tam = ayir(ipucu(dil, sozluk)), biter = (a: string[], b: string[]) => a.slice(-b.length).join(' ') === b.join(' ')
  let w = ayir(t), i = 0
  while (w.length > tam.length && biter(w, tam)) w = w.slice(0, -tam.length)
  if (w.length && w.every((q) => (i = q === son[i] ? i + 1 : q === 'misola' ? 1 : 0) > 0)) return true
  return w.length > son.length && biter(tam, w)
}

/** Yankıyı çözümden çıkarır: bütünü yankıysa boş kalır, sözün önüne ya da arkasına eklendiyse yalnız o parçası gider. */
export function yankisiz(c: Cozum, sozluk: readonly string[]): Cozum {
  if (yanki(c.metin, c.dil, sozluk)) return { ...c, metin: '', bolumler: [] }
  const bolumler = c.bolumler.filter((q) => !yanki(q.metin, c.dil, sozluk))
  return bolumler.length === c.bolumler.length ? c : { ...c, metin: bolumler.map((q) => q.metin).join(' '), bolumler }
}

export function bas_harf(t: string, dil: Dil = 'tr'): string {
  t = t.replace(/^[ ,.;:!?\u2013…-]+/, '')
  if (/^[^.!?…]+\.$/.test(t)) t = t.slice(0,-1)
  if (!t) return ''
  const c = String.fromCodePoint(t.codePointAt(0)!)
  return (c === 'i' && dil === 'tr' ? 'İ' : c.toUpperCase()) + t.slice(c.length)
}

// SequenceMatcher eşit uzunlukta önce solda, sonra sağda ilk eşleşeni seçer.
function bloklar(a: string[], b: string[], otomatik = false) {
  const yer = new Map<string,number[]>()
  b.forEach((c,i) => {
    if (!yer.has(c)) yer.set(c, [])
    yer.get(c)!.push(i)
  })
  if (otomatik && b.length >= 200) {
    for (const [c,l] of yer) if (l.length > Math.floor(b.length / 100) + 1) yer.delete(c)
  }

  const is: [number,number,number,number][] = [[0,a.length,0,b.length]]
  const sonuc: [number,number,number][] = []
  while (is.length) {
    const [x,u,y,v] = is.pop()!
    let p = x, q = y, n = 0, once = new Map<number,number>()
    for (let i = x; i < u; i++) {
      const satir = new Map<number,number>()
      for (const j of yer.get(a[i]!) ?? []) {
        if (j < y) continue
        if (j >= v) break
        const m = (once.get(j-1) ?? 0) + 1
        satir.set(j,m)
        if (m > n) {
          p = i-m+1
          q = j-m+1
          n = m
        }
      }
      once = satir
    }
    while (p > x && q > y && a[p-1] === b[q-1]) { p--; q--; n++ }
    while (p+n < u && q+n < v && a[p+n] === b[q+n]) n++
    if (!n) continue
    sonuc.push([p,q,n])
    if (p > x && q > y) is.push([x,p,y,q])
    if (p+n < u && q+n < v) is.push([p+n,u,q+n,v])
  }
  sonuc.push([a.length,b.length,0])
  return sonuc.sort((x,y) => x[0] - y[0])
}

function oran(x: string, y: string, otomatik = false) {
  const a = [...x], b = [...y]
  const n = bloklar(a,b,otomatik).reduce((s,q) => s + q[2], 0)
  return a.length + b.length ? 2*n / (a.length + b.length) : 1
}

export function ad_at(t: string, dil: Dil = 'tr'): string {
  const w: [number,string][] = []
  for (const m of t.matchAll(harfler)) {
    w.push([m.index! + m[0].length, kat(m[0]).replace(/[^a-z]/g,'').replace(/z/g,'s').replace(/(.)\\1+/g,'$1')])
    if (w.length === 2) break
  }
  for (let i = 0; i < w.length; i++) {
    const [y,x] = w[i]!
    if (oran(x,'misola') < .8 && (i !== 1 || oran(w[0]![1] + x, 'misola') < .8)) continue
    if (/^m?[a-z]{4,5}a$/.test(kat(t.slice(0,y)).replace(/[^a-z]/g,'')) && t[y] !== "'" && t[y] !== '’')
      return bas_harf(t.slice(y), dil)
    break
  }
  return t
}

function kucuk(t: string) {
  let s = ''
  for (const c of t) {
    const u = c.toUpperCase()
    s += c === 'İ' || c === 'ı' ? 'i' : (u.length === c.length ? u : c).toLowerCase()
  }
  return s
}

export function duzelt(t: string, dil: Dil, sozluk: readonly Duzeltme[]): string {
  t = t.replace(ara, ' ').replace(/^ | $/g,'')
  let s = '', i = 0
  for (const m of kucuk(t).matchAll(tekrar)) {
    s += t.slice(i,m.index! + m[1]!.length + m[2]!.length)
    i = m.index! + m[0].length
  }
  t = s + t.slice(i)
  if (kalip(t)) return ''
  let x = kucuk(t)
  for (const [a,b] of sozluk) {
    if (!a) continue
    const y = kucuk(a)
    let sonuc = '', son = 0
    for (let j = x.indexOf(y); j >= 0; j = x.indexOf(y,j+1)) {
      const k = j + y.length
      if (harf.test(t.slice(Math.max(0,j-2),j).match(/.$/u)?.[0] ?? '') ||
          harf.test(t.slice(k,k+2).match(/^./u)?.[0] ?? '')) continue
      sonuc += t.slice(son,j) + b
      son = k
      j = k-1
    }
    if (son) {
      t = sonuc + t.slice(son)
      x = kucuk(t)
    }
  }
  return bas_harf(t,dil)
}

export function kelime_farki(eski: string, yeni: string): Duzeltme[] {
  const a = eski.split(ara).filter(Boolean), b = yeni.split(ara).filter(Boolean)
  const kes = (w: string[]) => w.join(' ').replace(/^[.,;:!?"“”()]+|[.,;:!?"“”()]+$/g,'')
  const o: Duzeltme[] = []
  let i = 0, j = 0
  for (const [p,q,n] of bloklar(a,b)) {
    if (p > i && q > j && p-i <= 2 && q-j <= 2) {
      const x = kes(a.slice(i,p)), y = kes(b.slice(j,q))
      if (x && [...y].length > 2 && kat(x) !== kat(y) && oran(kat(x),kat(y),true) >= .5)
        o.push([x,y])
    }
    i = p+n
    j = q+n
  }
  return o.length <= 2 ? o : []
}

function pay(b: readonly (readonly [number, boolean])[]) {
  let tum = 0, iyi = 0
  for (const [n,ok] of b) {
    tum += n
    if (ok) iyi += n
  }
  return tum > 0 ? iyi / tum : 0
}

export function anlasildi(b: readonly (readonly [number, boolean])[], esik = .5): boolean {
  return pay(b) > esik
}

export function degerlendir(sonuc: Cozum, ayar: YaziAyari): Guven {
  const g = ayar.guven, dil = sonuc.dil
  const tahmin = yanki(sonuc.metin, dil, ayar.sozluk) ? '' : ad_at(duzelt(sonuc.metin, dil, ayar.duzeltme), dil)
  const kusku: Kusku[] = []
  const sureler = sonuc.bolumler.map(b => {
    const { avgLogprob: log, noSpeechProb: ses } = b
    let iyi = log != null && Number.isFinite(log) && log <= 0 && log >= g.minLog
      && ses != null && ses >= 0 && ses <= 1 && !(ses > g.maxSessizlik && log < g.sessizLog)
    let guvenilir = false, soz = '', zayif = false
    function bitir() {
      if (soz && zayif && kusku.length < 3) kusku.push([soz,''])
      soz = ''
      zayif = false
    }
    for (const q of b.tokenler) {
      const p = q.p ?? (q.plog != null && Number.isFinite(q.plog) ? Math.exp(q.plog) : NaN)
      for (const c of q.metin) {
        if (!harf.test(c)) { bitir(); continue }
        soz += c
        if (p >= g.minToken && p <= 1) guvenilir = true
        else zayif = true
        if (!(p >= 0 && p <= 1)) iyi = false
      }
    }
    bitir()
    return [Math.max(0,b.sonMs-b.basMs), iyi && guvenilir && harf.test(b.metin)] as const
  })
  const oran = pay(sureler)
  return { anladi: !!tahmin && oran > g.minAnlasilanPay, tahmin, oran, kusku }
}
