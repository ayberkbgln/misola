import { Platform } from 'react-native'
import { Yerli } from '../../modules/misola-kisayol'
import { iste } from './istek.ts'

/** iPhone'un ana sürümü. Kestirme olmayan telefonda 0, o zaman Hızlı başlat sayfası da yoktur. */
export const HIZLI = Yerli ? Number.parseInt(String(Platform.Version), 10) : 0

/** Uygulama açılırken bekleyen isteği alır, açıkken gelenleri dinler. */
export function hizliKur() {
  if (!Yerli) return
  const y = Yerli, bak = () => {
    if (y.al()) iste()
  }
  const d = y.addListener('istek', bak)
  bak()
  return () => d.remove()
}
