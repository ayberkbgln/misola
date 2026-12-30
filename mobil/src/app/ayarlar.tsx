import Constants from 'expo-constants'
import { useRouter } from 'expo-router'
import { useState, type ReactNode } from 'react'
import { Linking, ScrollView, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ayar, ayarla, kelimeCikar, kelimeEkle } from '../bag/ayar.ts'
import { bildirSoz } from '../bag/bildir.ts'
import { esitDurum } from '../bag/esit.ts'
import { HIZLI } from '../bag/hizli.ts'
import { esitSoz } from '../bag/esitSoz.ts'
import { mikrofonDene } from '../bag/dene.ts'
import { useDepo, useSoz } from '../bag/kanca.ts'
import { inis } from '../bag/model.ts'
import { zipPaylas } from '../bag/paylas.ts'
import { IKINCI, KART, SOLUK } from '../cizim/renk.ts'
import type { Soz } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { Satir, Yazilan } from '../parca/Alt.tsx'
import { Diller } from '../parca/Diller.tsx'
import { Inis } from '../parca/Inis.tsx'
import { Ust } from '../parca/Ust.tsx'
import { Dugme, Yazi } from '../parca/temel.tsx'

const GIZLILIK = 'https://github.com/yulewiz/misola/blob/main/docs/gizlilik.md', SURUM = Constants.expoConfig?.version ?? ''

function Bolum({ ad, children }: { ad: Soz; children: ReactNode }) {
  const { t } = useSoz()
  return (
    <View style={{ gap: 12 }}>
      <Yazi px={15} renk={SOLUK} accessibilityRole="header">{t(ad)}</Yazi>
      {children}
    </View>
  )
}

function Dene() {
  const { t } = useSoz(), [hal, koy] = useState<Soz | 'dinliyor' | null>(null), [v, vKoy] = useState(0)
  return (
    <View style={{ gap: 6 }}>
      <Satir son={hal !== null} yazi={t('mikrofonDene')} bas={() => {
        if (hal === 'dinliyor') return
        koy('dinliyor')
        void mikrofonDene(vKoy).then(koy, () => koy('mikrofonMesgul')).finally(() => vKoy(0))
      }} />
      {hal ? (
        <View accessibilityLiveRegion="polite" style={{ gap: 10 }}>
          <Yazi px={17} renk={hal === 'miIyi' ? '#A9F0D3' : IKINCI}>{t(hal === 'dinliyor' ? 'birSeySoyle' : hal)}</Yazi>
          {hal === 'dinliyor' ? <View style={{ height: 3, borderRadius: 2, backgroundColor: '#2A2E37' }}><View style={{ height: 3, borderRadius: 2, width: `${Math.min(1, v) * 100}%`, backgroundColor: '#7CE0B8' }} /></View> : null}
        </View>
      ) : null}
    </View>
  )
}

export default function Ayarlar() {
  const { t, dil } = useSoz(), a = useDepo(ayar), i = useDepo(inis), e = useDepo(esitDurum), git = useRouter(), ic = useSafeAreaInsets()
  return (
    <View style={{ flex: 1 }}>
      <Ust />
      <ScrollView keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets contentContainerStyle={{ paddingHorizontal: 24, paddingBottom: ic.bottom + 40, gap: 32 }}>
        <Yazi baslik px={44} satir={56} accessibilityRole="header">{t('ayarlar')}</Yazi>
        {e.hazir ? <Satir son yazi={t('cihazlarim')} sag={e.acik ? esitSoz(e, t, dil) : undefined} bas={() => git.push('/cihazlar')} /> : null}
        {HIZLI ? <Satir son yazi={t('hizli')} bas={() => git.push('/hizli')} /> : null}
        <Bolum ad="dil"><Diller /></Bolum>
        <Bolum ad="kelimeler">
          <Yazilan zemin={KART} ipucu={t('kelimeEkle')} dugme={t('tamam')} ver={(y) => kelimeEkle(y)} />
          {a.sozluk.length ? (
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
              {a.sozluk.map((s) => <Dugme key={s} yazi={`${s}  ×`} okunur={t('kelimeCikar', { b: s })} cerceve="#4A505C" bas={() => kelimeCikar(s)} />)}
            </View>
          ) : null}
        </Bolum>
        <Bolum ad="sesler">
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
            {([['30gun', 'gun30'], ['hemen', 'hemen']] as const).map(([d, s]) => (
              <Dugme key={d} yazi={t(s)} cerceve={a.sesSakla === d ? '#7CE0B8' : '#4A505C'} renk={a.sesSakla === d ? '#A9F0D3' : IKINCI} bas={() => {
                ayarla({ sesSakla: d })
                void uygulama.al().m!.kayit.bakim()
              }} />
            ))}
          </View>
          <Dene />
        </Bolum>
        {i.hal === 'hazir' ? null : <Bolum ad="modeller"><Inis /></Bolum>}
        <View>
          <Satir yazi={t('notlariAktar')} bas={() => void zipPaylas(uygulama.al().m!.disariAktar(), 'Misola').catch(() => bildirSoz('hata'))} />
          <Satir yazi={t('gizlilik')} bas={() => void Linking.openURL(GIZLILIK)} />
          <Satir son yazi={t('lisanslar')} bas={() => git.push('/lisanslar')} />
        </View>
        <Yazi px={15} renk={SOLUK}>{t('surum', { s: SURUM })}</Yazi>
      </ScrollView>
    </View>
  )
}
