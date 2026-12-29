import { ScrollView } from 'react-native'
import type { Dil } from '../../cekirdek/temel.ts'
import { ayar, ayarla } from '../bag/ayar.ts'
import { useDepo } from '../bag/kanca.ts'
import { IKINCI } from '../cizim/renk.ts'
import { DIL_ADI } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { Dugme } from './temel.tsx'

export function Diller() {
  const { dil } = useDepo(ayar)
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, paddingHorizontal: 24 }} style={{ marginHorizontal: -24, flexGrow: 0 }}>
      {(Object.keys(DIL_ADI) as Dil[]).map((d) => (
        <Dugme key={d} yazi={DIL_ADI[d]} cerceve={d === dil ? '#7CE0B8' : '#4A505C'} renk={d === dil ? '#A9F0D3' : IKINCI} bas={() => {
          ayarla({ dil: d })
          void uygulama.al().m!.dilDegisti()
        }} />
      ))}
    </ScrollView>
  )
}
