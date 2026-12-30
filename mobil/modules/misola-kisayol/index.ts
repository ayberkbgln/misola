import { NativeModule, requireNativeView, requireOptionalNativeModule } from 'expo'
import type { ComponentType } from 'react'
import type { ViewProps } from 'react-native'

type Olaylar = { istek: () => void }

declare class MisolaKisayol extends NativeModule<Olaylar> {
  /** Bekleyen "not al" isteğini alır. Her istek bir kez döner. */
  al(): boolean
}

/** Yalnız iPhone'da var. */
export const Yerli = requireOptionalNativeModule<MisolaKisayol>('MisolaKisayol')

/** Kestirmeler'de Misola'nın sayfasını açan, Apple'ın çizdiği düğme. */
export const KestirmeDugmesi: ComponentType<ViewProps & { ad: string }> | null = Yerli && requireNativeView('MisolaKisayol')
