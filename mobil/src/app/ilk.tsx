import { getRecordingPermissionsAsync } from 'expo-audio'
import { useEffect, useMemo, useState } from 'react'
import { AppState, Linking, ScrollView, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ayarla } from '../bag/ayar.ts'
import { useDepo, useSoz } from '../bag/kanca.ts'
import { mikrofon } from '../bag/mikrofon.ts'
import { indir, inis, mb } from '../bag/model.ts'
import { IKINCI } from '../cizim/renk.ts'
import { izKur } from '../cizim/tel.ts'
import { Diller } from '../parca/Diller.tsx'
import { MikCizim, Yuvar } from '../parca/Mik.tsx'
import { Tel } from '../parca/Tel.tsx'
import { Dugme, Isaret, Yazi } from '../parca/temel.tsx'

/** Dil, mikrofon, model. Model inerken de kullanılabilir. */
export default function Ilk() {
  const { t } = useSoz(), ic = useSafeAreaInsets(), { width: en, height } = useWindowDimensions(), boy = Math.min(220, Math.round(height * .26)), i = useDepo(inis), [izin, izinKoy] = useState<'sor' | 'kapali' | 'var'>('sor')
  const iz = useMemo(() => izKur(100, (q) => [en * q, boy / 2 + 14 * Math.sin(q * 5.2)], (q) => 6 + boy * .28 * Math.pow(Math.sin(q * Math.PI), 2)), [en, boy])
  useEffect(() => {
    const bak = () => void getRecordingPermissionsAsync().then((v) => izinKoy(v.granted ? 'var' : v.canAskAgain ? 'sor' : 'kapali'))
    bak()
    const d = AppState.addEventListener('change', (h) => h === 'active' && bak())
    return () => d.remove()
  }, [])
  const basla = () => ayarla({ basladi: true }), hazir = i.hal === 'hazir'
  return (
    <ScrollView alwaysBounceVertical={false} contentContainerStyle={{ flexGrow: 1, paddingTop: ic.top + 20, paddingBottom: ic.bottom + 24, paddingHorizontal: 24, gap: 24, justifyContent: 'space-between' }}>
      <Isaret en={44} />
      <View>
        <Tel en={en} boy={boy} iz={iz} n={30} tur={2} renk="#7CE0B8" sicak akis={.7} style={{ marginHorizontal: -24 }} />
        <Yazi baslik px={44} satir={54} accessibilityRole="header">{t('ilkBaslik')}</Yazi>
      </View>
      <View style={{ gap: 20 }}>
        <Diller />
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 18 }}>
          <Yuvar boy={76} ad={izin === 'var' ? t(hazir ? 'basla' : 'indir', { mb: 'toplam' in i ? mb(i.toplam) : 0 }) : t('mikrofonIzni')} bas={() => {
            if (izin === 'kapali') return void Linking.openSettings()
            if (izin === 'sor') return void mikrofon.izin(true).then((v) => izinKoy(v ? 'var' : 'kapali'))
            if (!hazir) void indir()
            basla()
          }}><MikCizim /></Yuvar>
          <View style={{ flex: 1, gap: 2 }}>
            <Yazi px={18} kalin={500}>{izin === 'sor' ? t('mikrofonIzni') : izin === 'kapali' ? t('ayarlariAc') : hazir ? t('basla') : t('indir', { mb: 'toplam' in i ? mb(i.toplam) : 0 })}</Yazi>
            <Yazi px={15} renk={IKINCI}>{izin === 'kapali' ? t('izinKapali') : izin === 'var' && !hazir ? t('birKez') : ' '}</Yazi>
          </View>
          {izin !== 'sor' && !hazir ? <Dugme yazi={t('basla')} renk="#A9F0D3" bas={basla} /> : null}
        </View>
      </View>
    </ScrollView>
  )
}
