import { Redirect } from 'expo-router'
import type { ReactNode } from 'react'
import { ScrollView, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { KestirmeDugmesi } from '../../modules/misola-kisayol'
import { HIZLI } from '../bag/hizli.ts'
import { useSoz } from '../bag/kanca.ts'
import { IKINCI, KART, SOLUK } from '../cizim/renk.ts'
import type { Soz } from '../dil/index.ts'
import { DenetimCizim, EylemCizim, KilitCizim, SozCizim } from '../parca/HizliCizim.tsx'
import { Ust } from '../parca/Ust.tsx'
import { Yazi } from '../parca/temel.tsx'

/** Bir yol: resmi, adı, adımları. */
function Yol({ ad, alt, adimlar, not, children }: { ad: Soz; alt?: Soz; adimlar: readonly Soz[]; not?: Soz; children: ReactNode }) {
  const { t } = useSoz()
  return (
    <View style={{ borderRadius: 26, backgroundColor: KART, borderWidth: 1, borderColor: 'rgba(255,255,255,.08)', overflow: 'hidden' }}>
      {children}
      <View style={{ paddingHorizontal: 20, paddingTop: 16, paddingBottom: 22, gap: 14 }}>
        <View>
          <Yazi baslik px={25} satir={34} accessibilityRole="header">{t(ad)}</Yazi>
          {alt ? <Yazi px={15} renk={SOLUK}>{t(alt)}</Yazi> : null}
        </View>
        {adimlar.map((s, i) => (
          <View key={s} accessible accessibilityLabel={`${i + 1}. ${t(s)}`} style={{ flexDirection: 'row', gap: 12 }}>
            <Yazi px={17} kalin={600} renk="#A9F0D3" style={{ minWidth: 14, fontVariant: ['tabular-nums'] }}>{i + 1}</Yazi>
            <Yazi px={17} style={{ flex: 1 }}>{t(s)}</Yazi>
          </View>
        ))}
        {not ? <Yazi px={15} renk={IKINCI}>{t(not)}</Yazi> : null}
      </View>
    </View>
  )
}

/** Not almanın telefondaki kısa yolları. Menü adları iOS'un kendi çevirileriyle aynıdır. */
export default function Hizli() {
  const { t } = useSoz(), ic = useSafeAreaInsets(), { width } = useWindowDimensions(), en = width - 34, yeni = HIZLI >= 18
  if (!HIZLI) return <Redirect href="/ayarlar" />
  return (
    <View style={{ flex: 1 }}>
      <Ust />
      <ScrollView contentContainerStyle={{ paddingHorizontal: 16, paddingBottom: ic.bottom + 40, gap: 16 }}>
        <View style={{ paddingHorizontal: 8, paddingBottom: 12, gap: 14 }}>
          <View style={{ gap: 4 }}>
            <Yazi baslik px={44} satir={56} accessibilityRole="header">{t('hizli')}</Yazi>
            <Yazi px={18} renk={IKINCI}>{t('hizliAnlat')}</Yazi>
          </View>
          {KestirmeDugmesi ? <KestirmeDugmesi ad={t('kestirmeler')} style={{ height: 54 }} /> : null}
          <Yazi px={15} renk={SOLUK}>{t('kestirmeHazir')}</Yazi>
        </View>
        {HIZLI >= 17 ? <Yol ad="eylemDugmesi" alt="eylemModel" adimlar={['eylem1', yeni ? 'eylem2' : 'eylemEski2', 'eylem3']}><EylemCizim en={en} /></Yol> : null}
        <Yol ad="kilitEkrani" adimlar={yeni ? ['kilit1', 'kilit2', 'kilit3'] : ['kilit1', 'kilitEski2', 'kilitEski3']}><KilitCizim en={en} eski={!yeni} /></Yol>
        {yeni ? <Yol ad="denetimMerkezi" adimlar={['denetim1', 'denetim2', 'denetim3']}><DenetimCizim en={en} /></Yol> : null}
        {yeni ? <Yol ad="misolaDeyince" adimlar={['soz1', 'soz2', 'soz3', 'soz4']} not="sozNot"><SozCizim en={en} /></Yol> : null}
      </ScrollView>
    </View>
  )
}
