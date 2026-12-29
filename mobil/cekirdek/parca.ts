import { MisolaHata, bosluk, crc32, oz, utf8 } from './temel.ts'
import type { Hex, Vt, Yon, Yon384, Zamanlayici } from './temel.ts'

export interface Ayirici {
  readonly adet: number
  readonly en: number
  normalles(t: string): string
  kodla(t: string): number[]
  sorgu(t: string): number[]
}

export interface AnlamYerel {
  yukle(yol: string): Promise<void>
  yon(ids: number[]): Promise<number[]>
  birak(): Promise<void>
}

export interface YonDeposu {
  oku(oz: Hex): Yon384 | null
  yaz(oz: Hex, v: Yon384): void
  temizle(kalan: ReadonlySet<Hex>): void
}

export interface Anlam extends Yon {
  isit(): Promise<void>
  tamamla(
    metinler: readonly string[],
    dur?: () => boolean
  ): Promise<number>
}

function denetle(ok: boolean): asserts ok {
  if (!ok) throw new MisolaHata('model', 'Ayırıcı dosyası uyumsuz ya da bozuk')
}

function metin(b: Uint8Array, i: number, son = b.length) {
  let t = ''
  while (i < son && b[i]) {
    const x = b[i++]!
    let n = x < 128 ? 0 : x < 224 ? 1 : x < 240 ? 2 : 3
    let c = n ? x & (63 >> n) : x
    while (n--) {
      denetle(i < son && (b[i]! & 192) === 128)
      c = c * 64 + (b[i++]! & 63)
    }
    denetle(c <= 0x10ffff)
    t += String.fromCodePoint(c)
  }
  return t
}

function normKur(b: Uint8Array) {
  const boy = new DataView(b.buffer, b.byteOffset).getUint32(0, true)
  denetle(boy > 0 && boy % 4 === 0 && boy + 4 < b.length)
  const agac = new Uint32Array(b.buffer, b.byteOffset + 4, boy / 4)
  const ofset = (x: number) => (x >>> 10) << ((x & 512) >>> 6)

  // SentencePiece Darts tablosu. Birden fazla harfi birleştiren eşleşmeler altı bayttan kısadır.
  return (t: string) => {
    const a = utf8(t)
    let s = ''
    for (let i = 0; i < a.length;) {
      let p = ofset(agac[0]!), y = -1, son = i
      for (let j = i; j < a.length && j < i + 5; j++) {
        p ^= a[j]!
        const x = agac[p]
        if (x === undefined || (x & 0x800000ff) !== a[j]) break
        p ^= ofset(x)
        if (x & 256) {
          y = 4 + boy + (agac[p]! & 0x7fffffff)
          son = j + 1
        }
      }
      if (y >= 0) {
        s += metin(b, y)
        i = son
      } else {
        let j = i + 1
        while ((a[j]! & 192) === 128) j++
        s += a[i] === 0 ? '\0' : metin(a, i, j)
        i = j
      }
    }
    return s.replace(/ {2,}/g, ' ')
  }
}

export function ayiriciOku(veri: Uint8Array): Ayirici {
  const b = veri.byteOffset % 8 ? new Uint8Array(veri) : veri
  denetle(b.length >= 80 && metin(b,0,8) === 'MISOTOK1')
  const h = new Uint32Array(b.buffer, b.byteOffset, 20)
  const adet = h[4]!, en = h[5]!, yok = h[6]!, bas = h[7]!, son = h[8]!
  denetle(h[2] === 1 && h[3] === b.length && en === 256 && h[19] === 0
    && Math.max(yok,bas,son) < adet && (h[9] === 0xffffffff || h[9]! < adet) && crc32(b.subarray(80)) === h[18])
  let bit = 80
  for (const [i,n] of [[10,4*(adet+1)], [11,8*adet], [12,h[13]!], [14,h[15]!], [16,h[17]!]] as const) {
    denetle(h[i]! >= bit && h[i]! % 8 === 0 && n > 0)
    bit = h[i]! + n
  }
  denetle(bit <= b.length && h[15]! >= 4)
  const konum = new Uint32Array(b.buffer, b.byteOffset + h[10]!, adet + 1)
  const puan = new Float64Array(b.buffer, b.byteOffset + h[11]!, adet)
  const soz = b.subarray(h[12], h[12]! + h[13]!)
  const normalles = normKur(b.subarray(h[14], h[14]! + h[15]!))
  let ayar
  try {
    ayar = JSON.parse(metin(b, h[16]!, bit))
  } catch {
    throw new MisolaHata('model', 'Ayırıcı ayarı okunamadı')
  }
  const kurallar = ayar?.normalizer?.normalizers
  denetle(ayar?.model === 'Unigram' && ayar.byteFallback === false
    && kurallar?.[0]?.precompiled_charsmap === '$binary' && kurallar[1]?.pattern?.Regex === ' {2,}'
    && kurallar[1].content === ' ' && ayar.preTokenizer?.type === 'Metaspace'
    && ayar.preTokenizer.replacement === '▁' && ayar.preTokenizer.add_prefix_space
    && ayar.truncation?.direction === 'Right' && ayar.truncation.maxLength === en
    && Array.isArray(ayar.addedTokens) && konum[0] === 0 && konum[adet] === soz.length)
  const sabit = ayar.postProcessor?.special_tokens
  const tek = ayar.postProcessor?.single
  denetle(tek?.length === 3 && tek[1]?.Sequence?.id === 'A'
    && sabit?.[tek[0]?.SpecialToken?.id]?.ids?.[0] === bas
    && sabit?.[tek[2]?.SpecialToken?.id]?.ids?.[0] === son)
  const ozel = new Map<string, number>()
  for (const q of ayar.addedTokens) {
    denetle(q?.special === true && typeof q.content === 'string' && q.content.length > 0 && !q.normalized && !q.lstrip && !q.rstrip && !q.single_word
      && Number.isInteger(q.id) && q.id >= 0 && q.id < adet && q.content === metin(soz, konum[q.id]!, konum[q.id+1]!))
    ozel.set(q.content, q.id)
  }
  const ayir = new RegExp('(' + [...ozel.keys()].map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'u')

  // Önek özeti çakışsa da karar her zaman özgün baytlarla verilir.
  const goz = new Int32Array(2 ** Math.ceil(Math.log2(adet * 2))).fill(-1)
  const maske = goz.length - 1
  const ek = (x: number, c: number) => Math.imul(x ^ c, 16777619)
  let uzun = 0, dusuk = 0
  for (let k = 0; k < adet; k++) {
    const i = konum[k]!, j = konum[k+1]!
    denetle(i < j && j <= soz.length && Number.isFinite(puan[k]))
    uzun = Math.max(uzun, j-i)
    dusuk = Math.min(dusuk, puan[k]!)
    let x = 2166136261
    for (let p = i; p < j; p++) x = ek(x, soz[p]!)
    let g = x & maske
    while (goz[g] !== -1) g = (g+1) & maske
    goz[g] = k
  }

  function bol(t: string, ids: number[]) {
    const a = utf8('▁' + t), n = a.length
    const skor = new Float64Array(n+1).fill(-Infinity)
    const once = new Uint32Array(n+1), kim = new Uint32Array(n+1)
    skor[0] = 0
    for (let i = 0; i < n;) {
      let ilk = i + 1
      while ((a[ilk]! & 192) === 128) ilk++
      let tek = false, x = 2166136261
      for (let j = i+1; j <= n && j <= i+uzun; j++) {
        x = ek(x, a[j-1]!)
        if ((a[j]! & 192) === 128) continue
        for (let g = x & maske; goz[g] !== -1; g = (g+1) & maske) {
          const k = goz[g]!, p = konum[k]!
          if (konum[k+1]! - p !== j-i) continue
          let u = i
          while (u < j && a[u] === soz[p+u-i]) u++
          if (u !== j) continue
          if (j === ilk) tek = true
          const s = skor[i]! + puan[k]!
          if (s > skor[j]!) {
            skor[j] = s
            once[j] = i
            kim[j] = k
          }
          break
        }
      }
      if (!tek && skor[i]! + dusuk - 10 > skor[ilk]!) {
        skor[ilk] = skor[i]! + dusuk - 10
        once[ilk] = i
        kim[ilk] = yok
      }
      i = ilk
    }
    const yol: number[] = []
    for (let i = n; i > 0; i = once[i]!)
      if (kim[i] !== yok || yol[yol.length-1] !== yok) yol.push(kim[i]!)
    while (yol.length && ids.length < en-1) ids.push(yol.pop()!)
  }

  function kodla(t: string) {
    const ids = [bas]
    for (const q of t.split(ayir)) {
      if (ids.length >= en-1) break
      const id = ozel.get(q)
      if (id !== undefined) ids.push(id)
      else {
        const s = normalles(q)
        if (!s) continue
        for (const w of (s.startsWith(' ') ? s.slice(1) : s).split(' ')) {
          if (ids.length >= en-1) break
          bol(w,ids)
        }
      }
    }
    ids.push(son)
    return ids
  }
  return { adet, en, normalles, kodla, sorgu: t => kodla('query: ' + t) }
}

function gecerli(v: Yon384) {
  return v.length === 384 && v.every(Number.isFinite)
    && Math.abs(v.reduce((s,a) => s + a*a, 0) - 1) < .001
}

export function yonDeposuKur(vt: Vt, modelOz: Hex): YonDeposu {
  vt.islem(() => {
    vt.calistir('create table if not exists yon (oz text primary key, model text not null, v blob not null) without rowid')
    vt.calistir('delete from yon where model <> ?', modelOz)
  })
  return {
    oku(k) {
      const b = vt.tek<{v: Uint8Array}>('select v from yon where oz=? and model=?', k, modelOz)?.v
      if (b?.length !== 1536) return null
      const v = new Float32Array(new Uint8Array(b).buffer)
      return gecerli(v) ? v : null
    },
    yaz(k,v) {
      if (!gecerli(v)) throw new MisolaHata('model', 'Geçersiz yön')
      vt.calistir('insert or replace into yon values(?,?,?)', k, modelOz,
        new Uint8Array(v.buffer, v.byteOffset, v.byteLength))
    },
    temizle(kalan) {
      vt.islem(() => {
        for (const { oz } of vt.hepsi<{oz: string}>('select oz from yon'))
          if (!kalan.has(oz)) vt.calistir('delete from yon where oz=?', oz)
      })
    }
  }
}

export function anlamKur(o: {
  ayirici: Ayirici
  yerel: AnlamYerel
  yol: string
  depo: YonDeposu
  zaman: Zamanlayici
}): Anlam {
  const { ayirici, yerel, yol, depo, zaman } = o
  let varMi = true, yuklu = false, surum = 0, ilk = true
  let son = Promise.resolve()
  const bos = new RegExp('^' + bosluk + '*$', 'u')

  function sirala<T>(is: () => Promise<T>) {
    const p = son.then(is)
    son = p.then(() => {}, () => {})
    return p
  }

  async function yukle() {
    if (yuklu || !varMi) return
    try {
      await yerel.yukle(yol)
      yuklu = true
    } catch {
      varMi = false
    }
  }

  function hazir(t: string) {
    return depo.oku(oz(t))
  }

  async function hesapla(t: string, k: Hex) {
    const eski = depo.oku(k)
    if (eski || !varMi || bos.test(t)) return eski
    await yukle()
    if (!yuklu) return null
    let v: Yon384
    try {
      v = Float32Array.from(await yerel.yon(ayirici.sorgu(t)))
      if (!gecerli(v)) throw new MisolaHata('model', 'Geçersiz yön')
    } catch {
      varMi = false
      return null
    }
    depo.yaz(k,v)
    surum++
    return v
  }

  return {
    get surum() { return surum },
    get var() { return varMi },
    hazir,
    isit: () => sirala(yukle),
    bul: t => sirala(() => hesapla(t, oz(t))),
    birak: () => sirala(async () => {
      if (yuklu) await yerel.birak()
      yuklu = false
    }),
    async tamamla(metinler, dur) {
      let n = 0, i = 0
      const kalan = new Set<Hex>()
      for (const t of new Set(metinler)) {
        if (!varMi || dur?.()) return n
        const k = oz(t)
        if (ilk) kalan.add(k)
        if (++i % 64 === 0) await zaman.nefes()
        if (depo.oku(k)) continue
        n += await sirala(async () => {
          const once = surum
          if (!dur?.()) await hesapla(t, k)
          return surum - once
        })
        await zaman.nefes()
      }
      // İlk tamamlamaya defterin bütün canlı yazıları gelir.
      if (ilk && !dur?.()) {
        depo.temizle(kalan)
        ilk = false
      }
      return n
    }
  }
}
