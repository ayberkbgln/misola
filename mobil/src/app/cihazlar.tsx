import { Redirect } from 'expo-router'
import { useEffect, useMemo, useState } from 'react'
import { ScrollView, Share, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { bildirSoz } from '../bag/bildir.ts'
import { esitDurum, esitleme, type Sonuc, type Yon } from '../bag/esit.ts'
import { SORUN, esitSoz } from '../bag/esitSoz.ts'
import { useDepo, useSoz, useVeri } from '../bag/kanca.ts'
import { IKINCI, KUSKU } from '../cizim/renk.ts'
import { izKur } from '../cizim/tel.ts'
import { sayiAdi } from '../dil/index.ts'
import { Alt, Satir, Yazilan, kapaninca } from '../parca/Alt.tsx'
import { Kamera } from '../parca/Kamera.tsx'
import { Karekod } from '../parca/Karekod.tsx'
import { Tel } from '../parca/Tel.tsx'
import { Ust } from '../parca/Ust.tsx'
import { Dugme, Yazi } from '../parca/temel.tsx'

/** İki cihazın teli tek uçta birleşir. */
function Birlesen({ en, boy = 150 }: { en: number; boy?: number }) {
  const [a, b] = useMemo(() => [-1, 1].map((y) => izKur(90, (q) => [en * q, boy / 2 + y * boy * .24 * Math.pow(1 - q, 1.6)], (q) => 3 + boy * .16 * Math.pow(Math.sin(q * Math.PI), 1.4) * (1 - q * .6))), [en, boy])
  return (
    <View style={{ height: boy, marginHorizontal: -24 }}>
      <View style={{ position: 'absolute' }}><Tel en={en} boy={boy} iz={a!} n={16} tur={2} renk="#7CE0B8" akis={.6} /></View>
      <View style={{ position: 'absolute' }}><Tel en={en} boy={boy} iz={b!} n={16} tur={2} renk="#8FB8FF" akis={.6} /></View>
    </View>
  )
}

function Esles({ okut, anlat }: { okut: () => void; anlat: (s: Sonuc) => void }) {
  const { t } = useSoz(), { width } = useWindowDimensions(), [kod, koy] = useState('')
  useEffect(() => {
    let k = esitleme.kodGoster((y) => {
      k = y
      koy(y.yazi)
    })
    koy(k.yazi)
    return () => k.kapat()
  }, [])
  return (
    <View style={{ gap: 24 }}>
      <Yazi px={18}>{t('kodGoster')}</Yazi>
      {kod ? <Karekod yazi={kod} en={Math.min(300, width - 48)} ad={t('eslemeKodu')} /> : null}
      <View>
        <Satir yazi={t('kodOkutPc')} bas={okut} />
        <Yazi px={15} renk={IKINCI} style={{ marginTop: 20, marginBottom: 8 }}>{t('kamerasiz')}</Yazi>
        <Yazilan ipucu={t('kurtarma')} dugme={t('tamam')} ver={(y) => {
          void esitleme.anahtarYaz(y).then(anlat)
          return false
        }} />
        <Satir son yazi={t('vazgec')} bas={esitleme.vazgec} />
      </View>
    </View>
  )
}

export default function Cihazlar() {
  const { t, dil } = useSoz(), d = useDepo(esitDurum), ic = useSafeAreaInsets(), { width } = useWindowDimensions()
  const sayi = useVeri((m) => m.konular().reduce((n, k) => n + k.sayi, 0))
  const [ac, koy] = useState<Yon | 'kes' | 'kurtarma' | null>(null), [kez, say] = useState(0), kapat = () => koy(null)
  useEffect(() => () => {
    if (!esitleme.durum().acik) esitleme.vazgec()
  }, [])
  const anlat = (s: Sonuc) => {
    if (s === 'tamam') return bildirSoz('baglandi')
    say((n) => n + 1)                                     // ekrandaki kodun beklemesi durdu, yenisi çıksın
    if (s !== 'iptal' && s !== 'kasaVar') bildirSoz(s === 'anahtar' ? 'kodTutmadi' : s === 'giris' ? 'baglanamadim' : SORUN[s] ?? 'hata')
  }
  const sorunlu = !!SORUN[d.hal] && !d.mesgul && !(d.hal === 'bekle' && !d.bekle), eslesiyor = !d.acik && !!d.eslestir
  const yon = d.acik ? 'ekle' : eslesiyor ? 'katil' : null
  useEffect(() => {
    if ((ac === 'katil' || ac === 'ekle') && ac !== yon) koy(null)
  }, [ac, yon])
  if (!d.hazir) return <Redirect href="/" />
  return (
    <View style={{ flex: 1 }}>
      <Ust />
      <ScrollView keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets contentContainerStyle={{ paddingHorizontal: 24, paddingBottom: ic.bottom + 40, gap: 28 }}>
        <Yazi baslik px={44} satir={56} accessibilityRole="header">{t('cihazlarim')}</Yazi>
        {eslesiyor ? <Esles key={kez} okut={() => koy('katil')} anlat={anlat} /> : <Birlesen en={width} />}
        {d.acik ? (
          <View>
            <Yazi px={18} renk={sorunlu ? KUSKU : undefined} accessibilityLiveRegion="polite" style={{ marginBottom: 12 }}>{esitSoz(d, t, dil)}</Yazi>
            {d.hal === 'giris' ? <Satir yazi={t('googleBaglan')} bas={() => void esitleme.ac().then(anlat)} /> : <Satir yazi={t('simdiEsitle')} bas={() => void esitleme.simdi()} />}
            <Satir yazi={t('cihazEkle')} bas={() => koy('ekle')} />
            <Satir yazi={t('kurtarma')} bas={() => koy('kurtarma')} />
            <Satir son yazi={t('baglantiKes')} bas={() => koy('kes')} />
          </View>
        ) : null}
        {!d.acik && !eslesiyor ? (
          <View style={{ gap: 20 }}>
            {d.hal === 'kasa' ? (
              <View>
                <Yazi px={18} renk={KUSKU}>{t('esitKasa')}</Yazi>
                <Satir son yazi={t('baglantiKes')} bas={() => koy('kes')} />
              </View>
            ) : <Yazi px={18}>{t('esitAnlat')}</Yazi>}
            {sayi ? <Yazi px={16} renk={IKINCI}>{t('esitGidecek', { n: sayiAdi(dil, sayi) })}</Yazi> : null}
            <Dugme yazi={d.mesgul ? t('esitleniyor') : t('googleBaglan')} cerceve="#7CE0B8" renk="#A9F0D3" kapali={!!d.mesgul} bas={() => void esitleme.ac().then(anlat)} />
          </View>
        ) : null}
      </ScrollView>
      {ac && ac === yon ? (
        <Kamera yazi={t(ac === 'ekle' ? 'yeniCihazKodu' : 'pcKodu')} kapat={kapat} okundu={(kod) => {
          kapat()
          void esitleme.kodOkundu(kod, ac).then((s) => (s === 'tamam' && ac === 'ekle' ? bildirSoz('cihazEklendi') : anlat(s)))
        }} />
      ) : null}
      <Alt acik={ac === 'kurtarma'} kapat={kapat} baslik={t('kurtarma')}>
        <Yazi px={22} kalin={500} selectable style={{ letterSpacing: 1 }}>{ac === 'kurtarma' ? esitleme.anahtar()?.replace(/-/g, ' ') : ''}</Yazi>
        <Yazi px={16} renk={IKINCI} style={{ marginVertical: 14 }}>{t('kurtarmaAnlat')}</Yazi>
        <Satir son yazi={t('paylas')} bas={() => {
          const a = esitleme.anahtar()
          kapat()
          if (a) kapaninca(() => void Share.share({ message: a }).catch(() => {}))
        }} />
      </Alt>
      <Alt acik={ac === 'kes'} kapat={kapat} baslik={t('baglantiKes')}>
        <Yazi px={17} renk={IKINCI} style={{ marginBottom: 8 }}>{t('kesAnlat')}</Yazi>
        <Satir yazi={t('baglantiKes')} bas={() => {
          kapat()
          esitleme.kapat()
        }} />
        <Satir son yazi={t('vazgec')} bas={kapat} />
      </Alt>
    </View>
  )
}
