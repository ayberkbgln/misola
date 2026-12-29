import { useRouter } from 'expo-router'
import type { ReactNode } from 'react'
import { View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useSoz } from '../bag/kanca.ts'
import { CIZIM, Simge } from './temel.tsx'

/** Üstte geri oku, sağda ekranın kendi düğmeleri. */
export function Ust({ children }: { children?: ReactNode }) {
  const git = useRouter(), { t } = useSoz(), ic = useSafeAreaInsets()
  return (
    <View style={{ paddingTop: ic.top + 4, paddingHorizontal: 12, minHeight: ic.top + 54, flexDirection: 'row', alignItems: 'center', gap: 4 }}>
      <Simge d={CIZIM.geri} ad={t('geri')} bas={() => (git.canGoBack() ? git.back() : git.replace('/'))} />
      <View style={{ flex: 1 }} />
      {children}
    </View>
  )
}
