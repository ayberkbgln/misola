import { useState } from 'react'
import { FlatList, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useSoz } from '../bag/kanca.ts'
import { IKINCI } from '../cizim/renk.ts'
import { Satir } from '../parca/Alt.tsx'
import { Ust } from '../parca/Ust.tsx'
import { Yazi } from '../parca/temel.tsx'

const { metinler, parcalar }: { metinler: string[]; parcalar: [ad: string, lisans: string, metin: number][] } = require('../../veri/lisanslar.json')

export default function Lisanslar() {
  const { t } = useSoz(), ic = useSafeAreaInsets(), [acik, koy] = useState<string | null>(null)
  return (
    <View style={{ flex: 1 }}>
      <Ust />
      <FlatList
        data={parcalar}
        keyExtractor={(q) => q[0]}
        extraData={acik}
        renderItem={({ item: [ad, lisans, no] }) => (
          <View>
            <Satir yazi={ad} sag={lisans} secili={acik === ad} bas={() => koy(acik === ad ? null : ad)} />
            {acik === ad ? <Yazi px={15} renk={IKINCI} selectable style={{ paddingVertical: 16 }}>{metinler[no]}</Yazi> : null}
          </View>
        )}
        ListHeaderComponent={<Yazi baslik px={44} satir={56} accessibilityRole="header" style={{ marginBottom: 20 }}>{t('lisanslar')}</Yazi>}
        contentContainerStyle={{ paddingHorizontal: 24, paddingBottom: ic.bottom + 40 }}
      />
    </View>
  )
}
