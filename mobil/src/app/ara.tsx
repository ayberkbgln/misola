import { useRouter } from 'expo-router'
import { useDeferredValue, useState } from 'react'
import { FlatList, TextInput, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useSoz, useVeri } from '../bag/kanca.ts'
import { SOLUK, YAZI } from '../cizim/renk.ts'
import { NotSatiri } from '../parca/NotSatiri.tsx'
import { CIZIM, Simge, Yazi } from '../parca/temel.tsx'

export default function Ara() {
  const { t } = useSoz(), ic = useSafeAreaInsets(), git = useRouter(), { width: en } = useWindowDimensions(), [y, koy] = useState(''), ara = useDeferredValue(y.trim())
  const L = useVeri((m) => (ara ? m.notlar({ ara, en: 60 }) : []))
  return (
    <View style={{ flex: 1, paddingTop: ic.top + 4 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', paddingHorizontal: 12, gap: 4 }}>
        <Simge d={CIZIM.geri} ad={t('geri')} bas={() => git.back()} />
        <TextInput value={y} onChangeText={koy} autoFocus placeholder={t('ara')} placeholderTextColor={SOLUK} accessibilityLabel={t('ara')} returnKeyType="search" autoCorrect={false} maxFontSizeMultiplier={1.4} style={{ flex: 1, minHeight: 52, color: YAZI, fontFamily: 'Geologica-Light', fontSize: 24 }} />
        {y ? <Simge d={CIZIM.kapat} kutu={16} ad={t('sil')} bas={() => koy('')} /> : null}
      </View>
      <FlatList
        data={L}
        keyExtractor={(n) => n.id}
        renderItem={({ item }) => <NotSatiri n={item} en={en} konulu />}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        contentContainerStyle={{ paddingTop: 10, paddingBottom: ic.bottom + 24 }}
        ListEmptyComponent={ara ? <Yazi px={18} renk={SOLUK} style={{ margin: 24 }}>{t('bulunamadi')}</Yazi> : undefined}
      />
    </View>
  )
}
