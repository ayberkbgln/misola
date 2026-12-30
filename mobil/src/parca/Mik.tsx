import * as Dokunus from 'expo-haptics'
import { useRouter } from 'expo-router'
import { useId, type ReactNode } from 'react'
import { Pressable, StyleSheet, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import Svg, { Circle, Defs, LinearGradient, Path, RadialGradient, Rect, Stop } from 'react-native-svg'
import { ZEMIN } from '../cizim/renk.ts'
import { izKur } from '../cizim/tel.ts'
import { useSoz } from '../bag/kanca.ts'
import { Tel } from './Tel.tsx'

const KOYU_YESIL = '#072019'

export function MikCizim({ en = 44 }: { en?: number }) {
  return (
    <Svg width={en} height={(en * 36) / 44} viewBox="0 0 44 36" fill="none">
      <Path d="M3 18h.01M9.3 13v10M15.6 7v22M22 2v32M28.4 9v18M34.7 14v8M41 18h.01" stroke={KOYU_YESIL} strokeWidth={2.6} strokeLinecap="round" />
    </Svg>
  )
}

export function OnayCizim() {
  return (
    <Svg width={34} height={34} viewBox="0 0 30 30" fill="none">
      <Path d="m6 16 6 6L24 8" stroke={KOYU_YESIL} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  )
}

/** Büyük yeşil düğme. */
export function Yuvar({ boy, ad, bas, kapali, children }: { boy: number; ad: string; bas: () => void; kapali?: boolean; children: ReactNode }) {
  const id = useId()
  return (
    <Pressable
      onPress={() => {
        void Dokunus.impactAsync(Dokunus.ImpactFeedbackStyle.Medium)
        bas()
      }}
      disabled={kapali}
      accessibilityRole="button"
      accessibilityLabel={ad}
      style={({ pressed }) => ({ width: boy, height: boy, borderRadius: boy / 2, alignItems: 'center', justifyContent: 'center', boxShadow: '0px 14px 40px rgba(20,90,66,0.75)', opacity: kapali ? .5 : 1, transform: [{ scale: pressed ? .95 : 1 }] })}
    >
      <Svg width={boy} height={boy} viewBox="0 0 100 100" style={StyleSheet.absoluteFill}>
        <Defs>
          <RadialGradient id={id} cx="50%" cy="28%" r="78%">
            <Stop offset="0" stopColor="#A6F2D3" />
            <Stop offset="1" stopColor="#63CDA2" />
          </RadialGradient>
        </Defs>
        <Circle cx={50} cy={50} r={50} fill={`url(#${id})`} />
      </Svg>
      {children}
    </Pressable>
  )
}

/** Aşağı doğru zemine karışan örtü. */
export function Karart({ en, boy }: { en: number; boy: number }) {
  const id = useId()
  return (
    <Svg width={en} height={boy} pointerEvents="none">
      <Defs>
        <LinearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0" stopColor={ZEMIN} stopOpacity={0} />
          <Stop offset="0.36" stopColor={ZEMIN} />
          <Stop offset="1" stopColor={ZEMIN} />
        </LinearGradient>
      </Defs>
      <Rect width={en} height={boy} fill={`url(#${id})`} />
    </Svg>
  )
}

export const useAltYer = () => Math.max(68, useSafeAreaInsets().bottom + 52)      // düğmenin ortası ekranın altından bu kadar yukarıda

/** Ekranın altındaki mikrofon ve ondan iki yana açılan tel. */
export function AltMik({ renk, dur }: { renk: string; dur: boolean }) {
  const { width: en } = useWindowDimensions(), git = useRouter(), { t } = useSoz(), yer = useAltYer()
  const iz = izKur(80, (q) => [en * q, 30], (q) => 2 + 13 * Math.pow(Math.sin(q * Math.PI), 6))
  return (
    <View pointerEvents="box-none" style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: yer + 88 }}>
      <View pointerEvents="none" style={StyleSheet.absoluteFill}><Karart en={en} boy={yer + 88} /></View>
      <Tel en={en} boy={60} iz={iz} n={13} tur={2} ince={2} renk={renk} opak={.75} akis={.6} kare={32} dur={dur} style={{ position: 'absolute', bottom: yer - 30 }} />
      <View pointerEvents="box-none" style={{ position: 'absolute', left: 0, right: 0, bottom: yer - 38, alignItems: 'center' }}>
        <Yuvar boy={76} ad={t('notSoyle')} bas={() => git.push('/dinle')}><MikCizim /></Yuvar>
      </View>
    </View>
  )
}
