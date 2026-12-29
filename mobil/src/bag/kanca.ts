import { useCallback, useSyncExternalStore } from 'react'
import { ANLAMADIM, KUTU, type Not } from '../../cekirdek/defter.ts'
import type { Misola } from '../../cekirdek/misola.ts'
import { cumle, type Soz } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { ayar } from './ayar.ts'
import type { Depo } from './depo.ts'

export const useDepo = <T,>(d: Depo<T>): T => useSyncExternalStore(d.dinle, d.al)

/** Defterden okur. Defter değişince ekran yeniden çizilir; okuma ezberlenirse eski not görünür. */
export function useVeri<T>(f: (m: Misola) => T): T {
  'use no memo'
  return f(useDepo(uygulama).m!)
}

export type Cumle = (k: Soz, p?: Record<string, string | number>) => string

export function useSoz() {
  const { dil } = useDepo(ayar)
  const t: Cumle = useCallback((k, p) => cumle(dil, k, p), [dil])
  return { t, dil, konuAdi: (ad: string) => (ad === KUTU ? t('gelenKutusu') : ad), metni: (n: Not) => (n.metin === ANLAMADIM ? t('bosNot') : n.metin) }
}
