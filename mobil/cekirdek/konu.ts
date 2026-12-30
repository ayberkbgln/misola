import type { Dil, Id, Yon, Yon384 } from './temel.ts'
import type { Hazir, HazirKod, Puan, Sinif } from './hazir.ts'
import type { Yorum } from './ses.ts'
import { bosluk, iz, karsilastir, kat, kelimeler, ozellik, soz } from './temel.ts'
import { KONU } from './hazir.ts'
import { bas_harf } from './yazi.ts'

export type Neden =
  | { tur: 'söyledin' }
  | { tur: 'benzer'; sozler: readonly string[] }
  | {
      tur: 'anlasilmadi'
      tahmin: string
      sebep: Yorum | null
    }

export interface Yerlesim {
  metin: string
  konu: string | null
  neden: Neden | null
  oner: readonly string[] | null
}

export interface Ornek {
  id: Id
  konu: string
  metin: string
}

export interface KonuVerisi {
  surum: number
  adlar: readonly string[]
  notlar: readonly Ornek[]
  acma: readonly HazirKod[]
  haric: Readonly<Record<Id, readonly string[]>>
}

export type KelimePuani = readonly [
  konu: string,
  olasilik: number,
  kanit: number,
  kokler: readonly string[]
]

export interface Yer {
  kur(veri: KonuVerisi): void
  yazilar(): string[]
  puan(metin: string): KelimePuani[]
  yerlestir(metin: string, v: Yon384 | null): Yerlesim
  bul(metin: string, bekle?: boolean): Promise<Yerlesim>
  hemen(metin: string): Yerlesim
  oner(metin: string, haric?: readonly string[]): string[]
  bekleyen(konu: string): Id[]
  yakin(id: Id, en?: number): Id[]
}

const kutu = 'Gelen Kutusu'
const seste = new Set(['Anlayamadım, sesi dinle', 'Yazıya çeviremedim, sesi dinle'])
const ekle = '(?:ekle(?:yin|sene|yelim|r misin|yebilir misin)?|kaydet|not (?:al|et))'
const yeri = ' (?:konusuna|notlarina|listesine|klasorune)'
const ek = "(?:'?[yn]?[ae])"
const belirt = "(?:'?[yn]?[iu])"      // küçük model 'Bahçeye ekle' yerine 'Bahçeyi ekle' yazabiliyor. Ancak ardından duraklama gelirse ve başka açık söz yoksa komuttur
const son = '(?!' + soz + ')'
const ara = bosluk + '*'
const kenar = new RegExp('^' + bosluk + '+|' + bosluk + '+$', 'gu')
const almanca = ' (?:hinzufugen|eintragen|notieren)'
const nokta = '(?=' + ara + '[:;,.])'
const ayir = new RegExp('(?:' + bosluk + '|[,.;:-])+$', 'u')

function komutlar(konular: readonly string[], hazir: readonly string[]) {
  const adlar = [...konular,...hazir].sort((a,b) => [...b].length - [...a].length)
  return adlar.map(ad => ({
    ad, sade: iz(ad)[0], kisa: [...ad].length < 4 || hazir.includes(ad)
  }))
}

function komut(t: string, liste: ReturnType<typeof komutlar>): [string,string] | null {
  const [h,y] = iz(t)
  for (const {ad,sade,kisa} of liste) {
    if (!h.includes(sade)) continue
    const a = sade.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const yer = a + '(?:' + ek + '?' + yeri + '|' + ek + ')'
    const isaret = kisa ? ':' : '(?::|,(?!(?: [^ ,]+){1,2},))'
    const on = [
      '(?:(?:bunu |sunu )?' + yer + ' ' + ekle + '|bunu ' + yer + ' yaz|' +
        a + yeri + ' (?:yaz|koy)|(?:add|save|note|anade|apunta|guarda|ajoute) ' +
        '(?:this |it |esto |ceci )?(?:to|in|under|a|en|dans)(?: the| my| la| el| le| mi| mon| ma)? ' + a + ')' + son,
      yer + ' yaz' + nokta,
      '(?:zu[mr]? |in )?' + a + almanca + nokta,
      a + '(?=' + ara + isaret + ')'
    ]
    const arka = [
      '(?:bunu|bunlari|sunu|onu) ' + yer + ' (?:' + ekle + '|yaz)',
      '(?:add|save|note) (?:this|it|that) (?:to|in|under)(?: the| my)? ' + a,
      '(?:das|dies) (?:zu[mr]?|in|bei) ' + a + almanca
    ]
    const bas = new RegExp('^(?:' + on.join('|') + ')' + ara + '[:;,.!-]*' + ara, 'u')
    const bit = new RegExp('(^|[^' + soz.slice(1) + ')(?:' + arka.join('|') + ')' + ara + '[.!]*\\n?$', 'u')
    const m = bas.exec(h)
    if (m && [...h.slice(m[0].length)].length > 3) return [ad,t.slice(y[m[0].length])]
    const r = bit.exec(h)
    if (r) {
      const sol = h.slice(0,r.index + r[1]!.length).replace(ayir,'')
      if ([...sol].length > 3) return [ad,t.slice(0,y[sol.length])]
    }
  }
  for (const {ad,sade} of liste) {
    if (!h.startsWith(sade)) continue
    const m = new RegExp('^' + sade.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + belirt + ' ekle' + ara + '[:;,.][:;,.!-]*' + ara, 'u').exec(h)
    if (m && [...h.slice(m[0].length)].length > 3) return [ad,t.slice(y[m[0].length])]
  }
  return null
}

export function acik_soz(t: string, konular: readonly string[], hazir: readonly string[] = []): [string,string] | null {
  return komut(t,komutlar(konular,hazir))
}

type YonBilgi = { bir: Float64Array, pay: Float64Array }
type Kayit = Ornek & { kok: Set<string>, bilgi: YonBilgi | null }
type Konu = {
  ad: string
  kod: HazirKod | null
  f: Map<string,number>
  n: number
  top: number
  isim: YonBilgi | null
  adet: number
  toplam: Float64Array
  dagilim: Float64Array
  merkez: Float64Array
  pay: Float64Array
}

function say(d: Map<string,number>, x: string, n: number) {
  const v = (d.get(x) ?? 0) + n
  if (v) d.set(x,v)
  else d.delete(x)
  return v
}

function carp(a: Float64Array, b: Float64Array) {
  let s = 0
  for (let i = 0; i < a.length; i++) s += a[i]! * b[i]!
  return s
}

function bir(v: Float64Array) {
  const n = Math.sqrt(carp(v,v)) + 1e-9
  return v.map(a => a/n)
}

function fark(x: number[]) {
  if (x.length < 2) return x
  const [a,b] = [...x].sort((a,b) => b-a)
  return x.map(v => v - (v === a ? b! : a!))
}

function sozler(t: string, kok: readonly string[]) {
  const o = new Set<string>()
  for (const w of kelimeler(t))
    if (kok.includes([...kat(w)].slice(0,4).join(''))) o.add(w.toLowerCase())
  return [...o].slice(0,3)
}

type Sira = Puan<string>[]
type Karar = { sira: Sira, konu: string | null, kok: readonly string[], puan: KelimePuani[] }

export function yerKur(o: {
  hazir: Hazir
  anlam: () => Yon | null
  dil: () => Dil
}): Yer & { karar(t: string, v: Yon384 | null): Karar } {
  const { hazir, anlam, dil } = o
  const konular = new Map<string,Konu>(), notlar = new Map<Id,Kayit>()
  const df = new Map<string,number>(), dizin = new Map<string,Set<Id>>()
  const anahtar = new Map<HazirKod,string>(), ortak = new Set<HazirKod>()
  const eksik = new Set<Kayit>(), degisen = new Set<Konu>()
  let veri: KonuVerisi = { surum: 0, adlar: [], notlar: [], acma: [], haric: {} }
  let liste: Konu[] = [], kendi = 0, yon = false, surum = -1
  let emir: ReturnType<typeof komutlar> = [], dilSon: Dil | null = null

  function bilgi(t: string) {
    const v = hazir.var && anlam()?.hazir(t)
    if (!v) return null
    const x = Float64Array.from(v,(a,i) => a - hazir.orta[i]!)
    return { bir: bir(x), pay: hazir.pay(v,t) }
  }

  function cikar(r: Kayit) {
    for (const x of r.kok) {
      const ids = dizin.get(x)!
      ids.delete(r.id)
      if (!ids.size) dizin.delete(x)
    }
  }

  function kelime(k: Konu, kok: Set<string>, n: number) {
    for (const x of kok) {
      const v = say(k.f,x,n)
      if (v === n) say(df,x,1)
      if (!v) say(df,x,-1)
      k.top += n
    }
  }

  // Sabit ölçekle toplama ve çıkarma kayıpsızdır. Taşıma sırası sonucu değiştirmez.
  const olcek = 2 ** 38
  function katki(k: Konu, v: YonBilgi, n: number) {
    for (let i = 0; i < v.bir.length; i++)
      k.toplam[i] = k.toplam[i]! + n * Math.round(v.bir[i]! * olcek)
    for (let i = 0; i < v.pay.length; i++)
      k.dagilim[i] = k.dagilim[i]! + n * Math.round(v.pay[i]! * olcek)
    k.adet += n
    degisen.add(k)
  }

  function isle(r: Kayit, n: number) {
    const k = konular.get(r.konu)
    if (!k) return
    k.n += n
    kelime(k,r.kok,n)
    if (n > 0 && !r.bilgi) r.bilgi = bilgi(r.metin)
    if (r.bilgi) katki(k,r.bilgi,n)
    else if (n > 0 && hazir.var) eksik.add(r)
    else eksik.delete(r)
  }

  function yenile() {
    const m = anlam()
    if (m && hazir.var && surum !== m.surum) {
      surum = m.surum
      for (const k of liste) {
        if (k.isim) continue
        k.isim = bilgi(k.ad)
        if (k.isim) katki(k,k.isim,1)
      }
      for (const r of eksik) {
        r.bilgi = bilgi(r.metin)
        if (r.bilgi) {
          katki(konular.get(r.konu)!,r.bilgi,1)
          eksik.delete(r)
        }
      }
    }
    for (const k of degisen) {
      k.merkez = bir(k.toplam.map(a => a/olcek))
      k.pay = k.dagilim.map(a => Math.sqrt(a/olcek/(k.adet || 1)))
    }
    degisen.clear()
    yon = liste.length > 0 && liste.every(k => !!k.isim)
  }

  function kur(v: KonuVerisi) {
    veri = v
    const adlar = v.adlar.filter(a => a !== kutu)
    const yeni = new Set(adlar.filter(a => !konular.has(a)))
    for (const ad of yeni) {
      const k: Konu = {
        ad, kod: hazir.kod(ad), f: new Map(), n: 0, top: 0, adet: 0, isim: bilgi(ad),
        toplam: new Float64Array(384), dagilim: new Float64Array(hazir.sira.length),
        merkez: new Float64Array(), pay: new Float64Array()
      }
      konular.set(ad,k)
      kelime(k,new Set(ozellik(ad)),2)
      if (k.isim) katki(k,k.isim,1)
    }

    const kalan = new Set<Id>()
    for (const q of v.notlar) {
      if (seste.has(q.metin)) continue
      kalan.add(q.id)
      let r = notlar.get(q.id)
      if (r && r.metin === q.metin && r.konu === q.konu) {
        if (yeni.has(q.konu)) isle(r,1)
        continue
      }
      if (r && !yeni.has(r.konu)) isle(r,-1)
      if (!r || r.metin !== q.metin) {
        if (r) cikar(r)
        r = { ...q, kok: new Set(ozellik(q.metin)), bilgi: null }
        for (const x of r.kok) {
          if (!dizin.has(x)) dizin.set(x,new Set())
          dizin.get(x)!.add(r.id)
        }
        notlar.set(q.id,r)
      } else r.konu = q.konu
      isle(r,1)
    }
    for (const [id,r] of notlar) if (!kalan.has(id)) {
      if (!yeni.has(r.konu)) isle(r,-1)
      cikar(r)
      notlar.delete(id)
    }
    for (const [ad,k] of konular) if (!adlar.includes(ad)) {
      for (const x of k.f.keys()) say(df,x,-1)
      konular.delete(ad)
      // Ad listeden kalksa da girdide ona bağlı notlar kalabilir.
      for (const r of eksik) if (r.konu === ad) eksik.delete(r)
    }

    if (liste.length !== adlar.length || liste.some((k,i) => k.ad !== adlar[i])) {
      liste = adlar.map(a => konular.get(a)!)
      kendi = 0
      anahtar.clear()
      ortak.clear()
      for (const {ad,kod} of liste) {
        if (!kod) kendi++
        else if (anahtar.has(kod)) ortak.add(kod)
        else anahtar.set(kod,ad)
      }
      dilSon = null
    }
    yenile()
  }

  function puan(t: string): KelimePuani[] {
    const w = [...new Set(ozellik(t))].filter(x => df.has(x)).sort(karsilastir)
    if (!w.length) return []
    const sozluk = Math.max(50,df.size)
    const l = liste.map(k => {
      let s = 0, guc = 0
      const kok: string[] = []
      for (const x of w) {
        const f = k.f.get(x) ?? 0
        s += Math.log((f+.25)/(k.top+.25*sozluk))
        if (f) kok.push(x)
        guc = Math.max(guc,f)
      }
      return { ad: k.ad, s: .3*Math.log(k.n+1)+s, guc: guc+kok.length-1, kok }
    })
    const en = Math.max(...l.map(q => q.s))
    let z = 0
    for (const q of l) z += q.s = Math.exp(q.s-en)
    return l.map(q => [q.ad,q.s/z,q.guc,q.kok] as const).sort((a,b) => b[1]-a[1])
  }

  function benzer(t: string, v: Yon384, p: KelimePuani[]): Sira {
    const kanit = new Map(p.map(q => [q[0],Math.min(3,q[2])] as const))
    const x = v.map((a,i) => a - hazir.orta[i]!)
    const pay = hazir.pay(x.map((a,i) => a + hazir.orta[i]!),t).map(Math.sqrt)
    const u = bir(Float64Array.from(x))
    const m = fark(liste.map(k => carp(k.merkez,u)))
    const d = liste.map(k => carp(k.pay,pay)), f = fark(d)
    return liste.map((k,i) => {
      const z = 1.7*carp(k.isim!.bir,u) + .65*(kanit.get(k.ad) ?? 0)
        + 3.05*m[i]! + 5.02*d[i]! + .24*f[i]! - 5.22
      return [k.ad,1/(1+Math.exp(-z))] as const
    }).sort((a,b) => b[1]-a[1])
  }

  function karar(t: string, v: Yon384 | null): Karar {
    if (surum !== (anlam()?.surum ?? -1)) yenile()
    const p = puan(t)
    let ilk = p[0] && p[0][1] >= .8 && p[0][2] >= 2 ? p[0] : null
    let sira: Sira
    if (!v || !yon) sira = p.filter(q => q[2] > 0).map(q => [q[0],.4])
    else {
      sira = benzer(t,v,p)
      if (ilk && (ilk[0] !== sira[0]![0] || sira[0]![1] < .2)) ilk = null
    }
    return { sira, konu: ilk?.[0] ?? null, kok: ilk?.[3] ?? [], puan: p }
  }

  function payi(ad: string, kod: Sinif) {
    return yon ? (konular.get(ad)?.pay[hazir.sira.indexOf(kod)] ?? 0) ** 2 : 0
  }

  function ad(k: HazirKod) {
    return anahtar.get(k) ?? hazir.ad(k,dil())
  }

  function aday(sira: Sira, h: Puan<Sinif>[], haric: readonly string[]) {
    const yok = h[0]?.[0] === 'yok' && h[0][1] >= .5
    let l = sira.filter(([a,g]) => {
      const kod = konular.get(a)?.kod
      return (!h.length || !kod || ortak.has(kod)) && g >= (yok ? .4 : .15)
    })
    const gun = h.filter((q): q is Puan<HazirKod> => q[0] !== 'yok')
    if (!yok && gun.length && gun[0]![1] >= .4) {
      for (const [k,p] of gun)
        if (!ortak.has(k) && p >= (anahtar.has(k) ? .2 : .4)) l.push([ad(k),p])
      for (const [k,p] of gun) {
        if (anahtar.has(k) || p < .4) continue
        const b = l.find(([a]) => !haric.includes(a) && payi(a,k) >= .3)
        if (b) l = [[b[0],Math.max(p,b[1])], ...l.filter(([a]) => a !== b[0] && a !== ad(k))]
      }
    }
    return l.filter(([a]) => !haric.includes(a)).sort((a,b) => b[1]-a[1])
  }

  function iki(l: Sira) {
    return l.slice(0,l[0] && l[0][1] >= .9 ? 1 : 2).map(q => q[0])
  }

  function yerlestir(t: string, v: Yon384 | null): Yerlesim {
    const r = karar(t,v)
    let { konu, kok } = r
    const h = hazir.puan(v,t), ilk = h[0]
    if (konu) {
      const k = konular.get(konu)!.kod
      const onay = !ilk ? kok.length >= 2 : k
        ? (h.find(q => q[0] === k)?.[1] ?? 0) >= (yon ? .6 : .9)
        : yon && (ilk[1] < .6 || payi(konu,ilk[0]) >= .15)
      if (!onay) konu = null
    }
    const emin = ilk && ilk[1] >= .9 && ilk[0] !== 'yok' ? ilk[0] : null
    let l: Sira | undefined
    if (!konu && emin && !ortak.has(emin)) {
      const a = anahtar.get(emin), p = r.puan.filter(q => q[2] > 0)
      if (a && (!p[0] || p[0][0] === a || p[0][2] < 2)) {
        konu = a
        kok = p[0]?.[3] ?? []
      } else if (!a && kendi <= anahtar.size && (yon || !kendi)
        && !veri.acma.includes(emin) && p.every(q => q[2] < 2)) {
        l = aday(r.sira,h,[])
        if (l.length === 1 && l[0]![0] === ad(emin)) {
          konu = ad(emin)
          kok = []
        }
      }
    }
    if (konu) return { metin: t, konu, neden: { tur: 'benzer', sozler: sozler(t,kok) }, oner: null }
    return { metin: t, konu: null, neden: null, oner: iki(l ?? aday(r.sira,h,[])) }
  }

  function acik(t: string): Yerlesim | null {
    if (dilSon !== dil()) {
      dilSon = dil()
      const kodlar = Object.keys(KONU) as HazirKod[]
      emir = komutlar(liste.map(k => k.ad),kodlar.filter(k => !anahtar.has(k)).map(ad))
    }
    const a = komut(t,emir)
    return a && { metin: bas_harf(a[1].replace(kenar,''),dilSon), konu: a[0],
      neden: { tur: 'söyledin' }, oner: null }
  }

  function hemen(t: string) {
    return acik(t) ?? yerlestir(t,anlam()?.hazir(t) ?? null)
  }

  function yakin(id: Id, en = 2) {
    const bu = notlar.get(id)
    if (!bu) return []
    const agirlik = (x: string) => Math.log(1 + notlar.size/dizin.get(x)!.size)
    const boy = (r: Kayit) => {
      let s = 0
      for (const x of r.kok) s += agirlik(x) ** 2
      return Math.sqrt(s) || 1
    }
    const b = boy(bu), p: Puan<Id>[] = []
    const ortaklar = new Set<Id>()
    for (const x of bu.kok) for (const j of dizin.get(x)!) if (j !== id) ortaklar.add(j)
    for (const j of ortaklar) {
      const r = notlar.get(j)!
      let s = 0
      const n = boy(r)
      for (const x of bu.kok) if (r.kok.has(x)) {
        const a = agirlik(x)
        s += (a/b)*(a/n)
      }
      if (s >= .16) p.push([r.id,s])
    }
    return p.sort((a,b) => b[1]-a[1] || karsilastir(b[0],a[0])).slice(0,en).map(q => q[0])
  }

  return {
    kur, puan, karar, yerlestir, hemen, yakin,
    yazilar: () => [...veri.notlar.filter(r => notlar.has(r.id)).map(r => r.metin), ...liste.map(k => k.ad)],
    async bul(t,bekle = true) {
      if (!bekle) return hemen(t)
      return acik(t) ?? yerlestir(t,await anlam()?.bul(t) ?? null)
    },
    oner(t,haric = []) {
      const v = anlam()?.hazir(t) ?? null
      return iki(aday(karar(t,v).sira,hazir.puan(v,t),haric))
    },
    bekleyen(konu) {
      return veri.notlar.filter(r => r.konu === kutu && notlar.has(r.id)
        && !veri.haric[r.id]?.includes(konu) && hemen(r.metin).konu === konu).map(r => r.id)
    }
  }
}
