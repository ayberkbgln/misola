import { useEffect } from 'react'
import { AccessibilityInfo, View } from 'react-native'
import Animated, { FadeInDown, FadeOutDown } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { bildirimiKaldir, bildirimler, geriAl, type Bildirim } from '../bag/bildir.ts'
import { useDepo, useSoz } from '../bag/kanca.ts'
import { Dugme, Yazi } from './temel.tsx'

export function Bildir() {
  const L = useDepo(bildirimler), ic = useSafeAreaInsets()
  return L.length ? (
    <View pointerEvents="box-none" style={{ position: 'absolute', left: 12, right: 12, bottom: Math.max(ic.bottom + 104, 124), alignItems: 'center', gap: 8 }}>
      {L.map((b) => <Tek key={b.sira} b={b} />)}
    </View>
  ) : null
}

function Tek({ b }: { b: Bildirim }) {
  const { t } = useSoz(), { no, sira, yazi } = b
  useEffect(() => {
    let s: ReturnType<typeof setTimeout> | undefined, bitti = false
    AccessibilityInfo.announceForAccessibility(yazi)
    void AccessibilityInfo.isScreenReaderEnabled().then((e) => {
      if (!bitti) s = setTimeout(() => bildirimiKaldir(sira), no ? (e ? 20000 : 6000) : 3200)      // ekran okuyucuyla düğmeye varmak uzun sürer
    })
    return () => {
      bitti = true
      clearTimeout(s)
    }
  }, [no, sira, yazi])
  return (
    <Animated.View entering={FadeInDown.duration(220)} exiting={FadeOutDown.duration(180)} style={{ maxWidth: 420, minHeight: 52, borderRadius: 26, backgroundColor: '#1B1F28', borderWidth: 1, borderColor: 'rgba(255,255,255,.1)', flexDirection: 'row', alignItems: 'center', paddingLeft: 20, paddingRight: no ? 6 : 20 }}>
      <Yazi px={16} style={{ flexShrink: 1, paddingVertical: 8 }}>{b.yazi}</Yazi>
      {no ? <Dugme yazi={t('geriAl')} renk="#A9F0D3" bas={() => geriAl(b)} /> : null}
    </Animated.View>
  )
}
