import { MisolaHata } from './temel.ts'

export const HIZ = 16000
export const BLOK = 512

export type Yorum = 'iyi' | 'kisik' | 'gurultu'

export type Bitis =
  | 'elle' | 'sessizlik' | 'bos' | 'sinir'
  | 'arama' | 'kilit' | 'arka_plan' | 'kesinti'

export interface Pcm {
  veri: Int16Array
  hiz: number
  kanal: number
}

export interface WavBilgi {
  hiz: number
  kanal: number
  bit: number
  bas: number
  bayt: number
  sure: number
}

export interface Ornekleyici {
  ver(p: Int16Array): Int16Array
  bitir(): Int16Array
}

export interface Vad {
  sifirla(): Promise<void>
  ver(pcm16: Int16Array): Promise<number>
  birak(): Promise<void>
}

export interface SesDurumu {
  toplam: number
  sozlu: number
  ilkSes: number | null
  sonSes: number | null
  konusuyor: boolean
}

export interface BitisAyari {
  susMs: number
  bosMs: number
  enMs: number
  azMs: number
  basEsik: number
  surEsik: number
}

export interface Algilayici {
  durum(): SesDurumu
  ver(ornek: number, olasilik: number): Bitis | null
  sifirla(): void
}

export function wavOku(b: Uint8Array, dosyaBoyu: number): WavBilgi {
  const v = new DataView(b.buffer, b.byteOffset, b.length)
  const u = (i: number) => v.getUint32(i, true)
  const k = (i: number) => v.getUint16(i, true)
  const ad = (i: number) => String.fromCharCode(...b.subarray(i, i + 4))
  let kanal = 0, hiz = 0
  if (ad(0) === 'RIFF' && ad(8) === 'WAVE') {
    for (let i = 12; i + 8 <= b.length;) {
      const n = u(i + 4), bas = i + 8
      if (ad(i) === 'fmt ') {
        if (n < 16 || bas + 16 > b.length || k(bas) !== 1 || k(bas+14) !== 16) break
        kanal = k(bas+2)
        hiz = u(bas+4)
        if (k(bas+12) !== kanal * 2) break
      }
      if (ad(i) === 'data' && kanal && hiz && dosyaBoyu >= bas) {
        // Kesintide RIFF ve data uzunlukları henüz güncellenmemiş olabilir.
        const boy = dosyaBoyu - bas
        const bayt = boy - boy % (2 * kanal)
        return { hiz, kanal, bit: 16, bas, bayt, sure: bayt / (2 * kanal * hiz) }
      }
      i = bas + n + n % 2
    }
  }
  throw new MisolaHata('ses', 'PCM16 WAV başlığı okunamadı')
}

export function ornekleyiciKur(hiz: number, kanal: number): Ornekleyici {
  if (!Number.isInteger(hiz) || hiz < 8000 || hiz > 192000 ||
      !Number.isInteger(kanal) || kanal < 1 || kanal > 32)
    throw new MisolaHata('ses', 'Geçersiz ses biçimi')
  const pay = hiz === HIZ ? 0 : 48
  const kes = .93 * Math.min(1, HIZ / hiz)
  const filtre = new Map<number, Float32Array>()
  let kalan: number[] = [], konum = 0, toplam = 0, say = 0
  function agirlik(faz: number) {
    const eski = filtre.get(faz)
    if (eski) return eski
    const h = new Float32Array(2 * pay + 1)
    let s = 0
    for (let j = -pay; j <= pay; j++) {
      const t = (j - faz / HIZ) * Math.PI
      s += h[j + pay] = (t ? Math.sin(kes * t) / t : kes) * (.54 + .46 * Math.cos(t / pay))
    }
    for (let i = 0; i < h.length; i++) h[i] = h[i]! / s
    filtre.set(faz, h)
    return h
  }
  function al(son: boolean) {
    const c: number[] = []
    while (konum < (kalan.length - (son ? 0 : pay)) * HIZ) {
      const i = Math.floor(konum / HIZ)
      let y = 0
      if (!pay) y = kalan[i]!
      else {
        const h = agirlik(konum % HIZ)
        for (let j = 0; j < h.length; j++) y += (kalan[i + j - pay] ?? 0) * h[j]!
      }
      c.push(Math.max(-32768, Math.min(32767, Math.round(y))))
      konum += hiz
    }
    const at = Math.min(kalan.length, Math.max(0, Math.floor(konum / HIZ) - pay))
    kalan = kalan.slice(at)
    konum -= at * HIZ
    return Int16Array.from(c)
  }
  return {
    ver(p) {
      if (!pay && kanal === 1) return p
      for (const x of p) {
        toplam += x
        if (++say === kanal) {
          kalan.push(toplam / kanal)
          toplam = say = 0
        }
      }
      return al(false)
    },
    bitir: () => al(true)
  }
}

// NumPy float32 toplamayı sekiz kolda, uzun dizilerde ikili bölerek yapar.
function rms(p: Int16Array): number {
  const f = Math.fround
  function topla(i: number, n: number): number {
    if (n > 128) {
      const m = Math.floor(n / 16) * 8
      return f(topla(i, m) + topla(i + m, n - m))
    }
    const a = new Float32Array(8)
    let j = 0
    for (; j < n - n % 8; j++) a[j%8] = a[j%8]! + f(p[i+j]! ** 2)
    const c = (k: number) => f(a[k]! + a[k+1]!)
    let s = f(f(c(0) + c(2)) + f(c(4) + c(6)))
    for (; j < n; j++) s = f(s + f(p[i+j]! ** 2))
    return s
  }
  return p.length ? f(Math.sqrt(f(topla(0, p.length) / p.length))) / 32768 : 0
}

export function db(p: Int16Array) { return 20 * Math.log10(rms(p) + 1e-7) }
export function gurluk(p: Int16Array) { return Math.min(1, Math.max(0, (db(p) + 52) / 36)) }

function yuzde(a: number[], q: number) {
  a.sort((x,y) => x-y)
  const t = (a.length - 1) * q, i = Math.floor(t), k = t - i
  const x = a[i]!, y = a[i+1] ?? x
  return k < .5 ? x + (y-x)*k : y - (y-x)*(1-k)
}

export function duzey(olcumler: readonly (readonly [number, number])[]): [number | null, number | null] {
  const soz: number[] = [], oda: number[] = []
  for (const [g,q] of olcumler) {
    if (q >= .6) soz.push(g)
    if (q < .05) oda.push(g)
  }
  return [soz.length >= 5 ? yuzde(soz,.7) : null, oda.length >= 5 ? yuzde(oda,.3) : null]
}

export function yorum(soz: number | null, oda: number | null): Yorum | null {
  if (soz === null) return null
  if (soz < -55 || soz < -48 && oda !== null && soz - oda < 10) return 'kisik'
  return oda !== null && soz - oda < 8 ? 'gurultu' : 'iyi'
}

export function dalga(p: Int16Array, n = 96): number[] {
  const d = dalgaKur(p.length,n)
  d.ver(p)
  return d.son()
}

export function dalgaKur(boy:number,n=96) {
  const e:number[]=[]
  const parca=new Int16Array(Math.ceil(boy/n))
  let i=0
  return {
    ver(p:Int16Array) {
      let j=0
      while(j<p.length && e.length<n && boy>=n) {
        const en=Math.floor(boy/n)+Number(e.length<boy%n)
        const adet=Math.min(en-i,p.length-j)
        parca.set(p.subarray(j,j+adet),i)
        i+=adet
        j+=adet
        if(i===en) {
          e.push(rms(parca.subarray(0,i)))
          i=0
        }
      }
    },
    son():number[] {
      if(boy<n) return Array(n).fill(0)
      const bol=yuzde([...e],.97)+1e-6
      return e.map(x=>Math.round(100*Math.min(1,x/bol)**.7))
    }
  }
}

export function algilayiciKur(a?: Partial<BitisAyari>): Algilayici {
  const {susMs, bosMs, enMs, azMs, basEsik, surEsik} = {
    susMs:1600, bosMs:6000, enMs:300000, azMs:200, basEsik:.5, surEsik:.35, ...a
  }
  const bos = (): SesDurumu => ({ toplam:0, sozlu:0, ilkSes:null, sonSes:null, konusuyor:false })
  let d = bos()
  return {
    durum: () => ({...d}),
    sifirla() { d = bos() },
    ver(n,q) {
      if (!(q >= 0 && q <= 1)) throw new MisolaHata('model', 'Geçersiz konuşma olasılığı')
      d.konusuyor = q >= (d.konusuyor ? surEsik : basEsik)
      d.toplam += n
      if (d.konusuyor) {
        d.ilkSes ??= d.toplam - n
        d.sonSes = d.toplam
        d.sozlu += n
      }
      if (d.toplam >= enMs * 16) return 'sinir'
      if (d.sozlu < azMs * 16) return d.toplam >= bosMs * 16 ? 'bos' : null
      return d.sonSes !== null && d.toplam - d.sonSes >= susMs * 16 ? 'sessizlik' : null
    }
  }
}
