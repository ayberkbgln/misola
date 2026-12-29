import { View } from 'react-native'
import { indir, durdur, inis, mb } from '../bag/model.ts'
import { useDepo, useSoz } from '../bag/kanca.ts'
import { IKINCI, KART } from '../cizim/renk.ts'
import { CIZIM, Dugme, Simge, Yazi } from './temel.tsx'

/** Modellerin inişi. Hepsi telefondaysa hiçbir şey çizmez. */
export function Inis() {
  const i = useDepo(inis), { t } = useSoz()
  if (i.hal === 'hazir') return null
  const iniyor = i.hal === 'iniyor', oran = 'inen' in i ? i.inen / i.toplam : 0
  return (
    <View style={{ borderRadius: 26, backgroundColor: KART, borderWidth: 1, borderColor: 'rgba(255,255,255,.08)', paddingLeft: 18, paddingRight: 8, paddingVertical: 8, minHeight: 64, justifyContent: 'center' }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
        <View style={{ flex: 1, gap: 2 }}>
          <Yazi px={16} kalin={500}>{i.hal === 'yer_yok' ? t('yerYok', { mb: i.gereken }) : iniyor ? t('indiriliyor') : t('birKez')}</Yazi>
          {iniyor ? <Yazi px={15} renk={IKINCI} style={{ fontVariant: ['tabular-nums'] }}>{`${mb(i.inen)} / ${mb(i.toplam)} MB`}</Yazi> : null}
        </View>
        {iniyor
          ? <Simge d={CIZIM.kapat} kutu={16} ad={t('dur')} bas={() => void durdur()} />
          : <Dugme yazi={i.hal === 'yok' ? t('indir', { mb: mb(i.toplam) }) : i.hal === 'durdu' ? t('yeniden') : t('yineDene')} renk="#A9F0D3" bas={() => void indir()} />}
      </View>
      {iniyor ? (
        <View accessibilityRole="progressbar" accessibilityLabel={t('indiriliyor')} accessibilityValue={{ min: 0, max: 100, now: Math.round(oran * 100) }} style={{ height: 3, borderRadius: 2, marginTop: 8, marginRight: 10, backgroundColor: '#2A2E37', overflow: 'hidden' }}>
          <View style={{ width: `${oran * 100}%`, height: 3, backgroundColor: '#7CE0B8' }} />
        </View>
      ) : null}
    </View>
  )
}
