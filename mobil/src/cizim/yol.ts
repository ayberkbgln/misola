import { egri, izKur, type Iz } from './tel.ts'

/** Dinlerken düğmeden kalkan tel: yukarı kıvrılır, konu belli olunca adının altına uzanır.
 *  Ölçüler 390x844'lük çizimden. `ust` ad çizgisinin, `alt` düğme ortasının yeri. */
export function dinleIzi(en: number, ust: number, alt: number): Iz {
  const b = (L: readonly (readonly [number, number])[]) => L.map(([x, y]) => [(x * en) / 390, ust + ((y - 132) * (alt - 36 - ust)) / 584] as const)
  const govde = b([[195, 716], [205, 560], [24, 520], [30, 350]]), donus = b([[30, 350], [34, 240], [30, 132], [128, 132]]), k = donus[3]![0]
  return izKur(160, (t) => {
    const s = t / .78
    return s >= 1 ? [k + ((en - 24 - k) * (t - .78)) / .22, ust] : s < .6 ? egri(govde, s / .6) : egri(donus, (s - .6) / .4)
  }, (t) => {
    const s = t / .78
    return s >= 1 ? 0 : 7 * (1 - s) + 88 * Math.pow(Math.sin(Math.min(1, s * 1.3 + .05) * Math.PI), 1.3) * (1 - s * .7)
  }, (t) => 30 * Math.pow(Math.sin(Math.min(1, t / .62) * Math.PI), 1.2))
}

/** Ana ekranda konunun altından geçen tel. */
export const anaIzi = (en: number): Iz =>
  izKur(90, (t) => [en * t, 44 + 4 * Math.sin(4.2 * t + .4)], (t) => 4 + 25 * Math.pow(Math.sin(t * Math.PI), 2))
