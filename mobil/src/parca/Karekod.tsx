import { useMemo } from 'react'
import { View } from 'react-native'
import Svg, { Path } from 'react-native-svg'
import { matris } from '../../cekirdek/karekod.ts'
import { YAZI, ZEMIN } from '../cizim/renk.ts'

/** Kod her kamerada okunsun diye açık zeminde koyu durur; çevresindeki dört karelik boşluk da kodun parçasıdır. */
export function Karekod({ yazi, en, ad }: { yazi: string; en: number; ad: string }) {
  const { d, n } = useMemo(() => {
    const m = matris(yazi)
    let d = ''
    m.forEach((s, y) => {
      for (let x = 0; x < s.length; x++) {
        const b = x
        while (s[x]) x++
        if (x > b) d += `M${b} ${y}h${x - b}v1H${b}z`
      }
    })
    return { d, n: m.length + 8 }
  }, [yazi])
  const boy = Math.floor(en / n) * n      // kareler tam noktaya oturur, aralarında ince çizgi kalmaz
  return (
    <View accessible accessibilityRole="image" accessibilityLabel={ad} style={{ alignSelf: 'center', borderRadius: 22, overflow: 'hidden', backgroundColor: YAZI }}>
      <Svg width={boy} height={boy} viewBox={`-4 -4 ${n} ${n}`}><Path d={d} fill={ZEMIN} /></Svg>
    </View>
  )
}
