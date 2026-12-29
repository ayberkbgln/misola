/** Ses izi: dönen bir tel demeti. Windows'taki arayuz/tel.py ile aynı hesap.
 *  Yolun kendisi bir kez hesaplanır, her karede yalnız teller bükülür. */

export interface Kalem {
  moveTo(x: number, y: number): unknown
  lineTo(x: number, y: number): unknown
  quadTo(x1: number, y1: number, x2: number, y2: number): unknown
}

export interface Iz {
  x: number[]
  y: number[]
  /** Yola dik yön. */
  u: number[]
  v: number[]
  guc: number[]
  /** Demetten ayrılan birkaç telin sapması. */
  kac: number[]
}

export interface TelAyari {
  an: number
  n: number
  bas?: number
  son?: number
  tur?: number
  acik?: number
  hiz?: number
  ince?: number
  /** Her noktadaki gürlük, 0 ile 1 arası. Yoksa demet sakin durur. */
  ses?: number[] | null
  kat?: number
}

export function gec(a: number, b: number, x: number): number {
  'worklet'
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

export function egri(p: readonly (readonly [number, number])[], t: number): [number, number] {
  'worklet'
  const s = 1 - t, a = s * s * s, b = 3 * s * s * t, c = 3 * s * t * t, d = t * t * t
  return [
    a * p[0]![0] + b * p[1]![0] + c * p[2]![0] + d * p[3]![0],
    a * p[0]![1] + b * p[1]![1] + c * p[2]![1] + d * p[3]![1],
  ]
}

export function izKur(adim: number, yol: (t: number) => [number, number], guc: (t: number) => number, kac?: (t: number) => number): Iz {
  const z: Iz = { x: [], y: [], u: [], v: [], guc: [], kac: [] }
  for (let i = 0; i <= adim; i++) {
    const [x, y] = yol(i / adim)
    z.x.push(x)
    z.y.push(y)
    z.guc.push(guc(i / adim))
    z.kac.push(kac ? kac(i / adim) : 0)
  }
  for (let i = 0; i <= adim; i++) {
    const a = Math.max(0, i - 1), b = Math.min(adim, i + 1)
    const dx = z.x[b]! - z.x[a]!, dy = z.y[b]! - z.y[a]!, l = Math.hypot(dx, dy) || 1
    z.u.push(-dy / l)
    z.v.push(dx / l)
  }
  return z
}

/** İnce teller üç koyulukta toplanır, iki parlak tel ayrı durur: 0 ana tel, 1 ikinci tel, 2..4 ince teller. */
export const KATMAN = 5
export const KOYU = [1, .7, .5, .34, .19]

export function katman(k: number, n: number): number {
  'worklet'
  if (k === Math.floor(n * .5)) return 0
  if (k === Math.floor(n * .12)) return 1
  const o = .14 + .4 * Math.pow(Math.sin((k / (n - 1)) * Math.PI), 1.5)
  return o > .42 ? 2 : o > .26 ? 3 : 4
}

export function telCiz(z: Iz, o: TelAyari, kalem: readonly Kalem[]): void {
  'worklet'
  const A = z.x.length - 1, i0 = Math.round((o.bas ?? 0) * A), i1 = Math.round((o.son ?? 1) * A)
  if (i1 - i0 < 2) return
  const n = o.n, an = o.an, tur = (o.tur ?? 1.7) * 6.2832, hiz = an * (o.hiz ?? 1.5), acik = o.acik ?? 3.3, ince = o.ince ?? 3, kat = o.kat ?? 1
  const G: number[] = [], E: number[] = []
  for (let i = i0; i <= i1; i++) {
    G.push(z.guc[i]! * kat * (.22 + .78 * (o.ses ? o.ses[i]! : .45)))
    E.push((i1 < A ? gec(0, A * .16, i1 - i) : 1) * (i0 > 0 ? gec(0, A * .12, i - i0) : 1))
  }
  for (let k = 0; k < n; k++) {
    const u = k / (n - 1), q = k % 6 === 2 ? 1 + Math.floor(k / 6) : 0, p = kalem[katman(k, n)]!
    let px = 0, py = 0
    for (let i = i0; i <= i1; i++) {
      const t = i / A, a = u * acik + t * tur - hiz, j = i - i0
      const kac = q ? z.kac[i]! * kat * Math.sin(t * (3.4 + q * .9) - an * (.55 + q * .12) + q * 2.1) : 0
      const w = (G[j]! * (.78 * Math.sin(a) + .34 * Math.sin(a * 1.7 + t * 5 - an * 2.3 + u * 2.2)) + (u - .5) * ince + kac) * E[j]!
      const x = z.x[i]! + z.u[i]! * w, y = z.y[i]! + z.v[i]! * w
      if (i === i0) p.moveTo(x, y)
      else if (i === i0 + 1) p.lineTo((px + x) / 2, (py + y) / 2)
      else p.quadTo(px, py, (px + x) / 2, (py + y) / 2)
      px = x
      py = y
    }
    p.lineTo(px, py)
  }
}

/** Durağan demet, liste satırları için SVG yolu olarak. */
export function telSvg(z: Iz, o: TelAyari): string[] {
  const d = Array.from({ length: KATMAN }, () => '')
  const s = (q: number) => Math.round(q * 10) / 10
  telCiz(z, o, d.map((_, i) => ({
    moveTo: (x, y) => (d[i] += `M${s(x)} ${s(y)}`),
    lineTo: (x, y) => (d[i] += `L${s(x)} ${s(y)}`),
    quadTo: (a, b, x, y) => (d[i] += `Q${s(a)} ${s(b)} ${s(x)} ${s(y)}`),
  })))
  return d
}

/** Ölçümler 100 ms'lik parçalarla gelir. Bu kadar geriden gösterilince parça arası sıçrama görünmez. */
const PAY = 3.2

/** Son gürlükler, yolun başından sonuna `gecikme` saniyede akar. Saniyede 31,25 ölçüm gelir, `gecen` son gelenden bu yana geçen saniye. */
export function akan(son: readonly number[], adim: number, gecikme: number, gecen = PAY / 31.25): number[] {
  'worklet'
  const c: number[] = [], L = son.length
  if (!L) return Array.from({ length: adim + 1 }, () => 0)      // ilk ölçüm daha gelmedi
  for (let i = 0; i <= adim; i++) {
    const k = L - 1 + (gecen - (i / adim) * gecikme) * 31.25 - PAY
    if (k < 0 || k >= L + 4) {
      c.push(0)
      continue
    }
    const a = Math.min(L - 1, Math.floor(k)), b = Math.min(L - 1, a + 1)
    c.push(son[a]! + (son[b]! - son[a]!) * (k - Math.floor(k)))
  }
  return c
}
