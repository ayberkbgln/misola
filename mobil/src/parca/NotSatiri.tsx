import { useRouter } from 'expo-router'
import { Pressable, View } from 'react-native'
import type { Not } from '../../cekirdek/defter.ts'
import { useSoz } from '../bag/kanca.ts'
import { saat } from '../bag/saat.ts'
import { SOLUK, acik } from '../cizim/renk.ts'
import { gunAdi, saatAdi } from '../dil/index.ts'
import { Dalga, Yazi } from './temel.tsx'

export function NotSatiri({ n, en, konulu }: { n: Not; en: number; konulu?: boolean }) {
  const { dil, metni, konuAdi } = useSoz(), git = useRouter(), gun = `${gunAdi(dil, n.tarih, saat.tarih(saat.simdi()))} ${saatAdi(dil, n.tarih)}`
  return (
    <Pressable onPress={() => git.push({ pathname: '/not', params: { id: n.id } })} accessibilityRole="button" style={({ pressed }) => ({ paddingHorizontal: 24, paddingVertical: 14, gap: 8, opacity: pressed ? .6 : 1 })}>
      {n.dalga?.length ? <Dalga dalga={n.dalga} en={en - 48} boy={30} renk={n.renk} /> : null}
      <Yazi px={18} satir={26} numberOfLines={4}>{metni(n)}</Yazi>
      <View style={{ flexDirection: 'row', gap: 12 }}>
        {konulu ? <Yazi px={15} kalin={500} renk={acik(n.renk)} numberOfLines={1} style={{ flexShrink: 1 }}>{konuAdi(n.konu)}</Yazi> : null}
        <Yazi px={15} renk={SOLUK} style={{ fontVariant: ['tabular-nums'] }}>{gun}</Yazi>
      </View>
    </Pressable>
  )
}
