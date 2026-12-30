import { depo } from './depo.ts'

/** Dışarıdan gelen "not al": kestirme, denetim, Eylem Düğmesi, kilit ekranı. 0 ise istek yok. Ekranlar açılana kadar burada bekler. */
export const istek = depo(0)
export const iste = () => istek.koy(istek.al() + 1)
export const istekAlindi = () => istek.koy(0)

/** Kilit ekranındaki düğme misola://dinle adresini açar. Adres de aynı isteğe döner, böylece hepsi tek kuralla işler. */
export const dinleAdresi = (yol: string) => /^(misola:)?\/*dinle\/?([?#].*)?$/.test(yol)

/** İsteğin karşılığı. `surdur`: zaten dinliyor, söz yarıda kesilmez. */
export function karsilik(o: { hazir: boolean; basladi: boolean; yol: string; dinliyor: boolean }): 'bekle' | 'kurulum' | 'ac' | 'yeniden' | 'surdur' {
  if (!o.hazir) return 'bekle'
  if (!o.basladi) return 'kurulum'
  if (o.yol !== '/dinle') return 'ac'
  return o.dinliyor ? 'surdur' : 'yeniden'
}
