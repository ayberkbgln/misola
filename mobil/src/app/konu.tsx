import { useIsFocused, useLocalSearchParams, useNavigation, useRouter } from 'expo-router'
import { useState } from 'react'
import { FlatList, View, useWindowDimensions } from 'react-native'
import { KUTU } from '../../cekirdek/defter.ts'
import { bildir, bildirSoz } from '../bag/bildir.ts'
import { useSoz, useVeri } from '../bag/kanca.ts'
import { zipPaylas } from '../bag/paylas.ts'
import { BELIRSIZ, IKINCI, SOLUK, acik } from '../cizim/renk.ts'
import { sayiAdi } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { Alt, KonuListesi, Satir, Yazilan, kapaninca } from '../parca/Alt.tsx'
import { AltMik, useAltYer } from '../parca/Mik.tsx'
import { NotSatiri } from '../parca/NotSatiri.tsx'
import { Ust } from '../parca/Ust.tsx'
import { CIZIM, Simge, Yazi } from '../parca/temel.tsx'

export default function KonuSayfasi() {
  const { ad } = useLocalSearchParams<{ ad: string }>(), git = useRouter(), { t, dil, konuAdi } = useSoz(), { width: en } = useWindowDimensions(), alt = useAltYer(), gorunur = useIsFocused()
  const [kac, kacKoy] = useState(60), [kart, kartKoy] = useState<null | 'secenek' | 'ad' | 'birlestir'>(null), [olmaz, olmazKoy] = useState(false), bu = useNavigation()
  const k = useVeri((m) => m.konular().find((q) => q.ad === ad)), L = useVeri((m) => m.notlar({ konu: ad, en: kac })), renk = k?.renk ?? BELIRSIZ
  const m = () => uygulama.al().m!, kapat = () => {
    kartKoy(null)
    olmazKoy(false)
  }
  const adiKoy = (y: string) => {                         // geri alınınca konu eski adına döner, sayfa da onunla döner
    const eski = ad
    git.setParams({ ad: y })
    return () => bu.setParams({ ad: eski } as never)
  }
  return (
    <View style={{ flex: 1 }}>
      <Ust>{k ? <Simge d={CIZIM.diger} kalin={2.6} ad={t('adDegis')} bas={() => kartKoy('secenek')} /> : null}</Ust>
      <FlatList
        data={L}
        keyExtractor={(n) => n.id}
        renderItem={({ item }) => <NotSatiri n={item} en={en} />}
        onEndReached={() => void (L.length === kac && kacKoy(kac + 60))}
        contentContainerStyle={{ paddingBottom: alt + 96 }}
        ListHeaderComponent={
          <View style={{ paddingHorizontal: 22, paddingTop: 8, paddingBottom: 12, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
            <Yazi baslik px={52} satir={66} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={.45} maxFontSizeMultiplier={1} accessibilityRole="header" style={{ flex: 1, letterSpacing: -1.8 }}>{konuAdi(ad)}</Yazi>
            {k?.sayi ? <Yazi px={16} renk={acik(renk)} style={{ fontVariant: ['tabular-nums'] }}>{sayiAdi(dil, k.sayi)}</Yazi> : null}
          </View>
        }
        ListEmptyComponent={<Yazi px={18} renk={SOLUK} style={{ marginHorizontal: 24 }}>{t('bosKonu')}</Yazi>}
      />
      <AltMik renk={renk} dur={!gorunur} />
      <Alt acik={!!kart} kapat={kapat} baslik={kart === 'ad' ? t('adDegis') : kart === 'birlestir' ? t('hangi', { ad: konuAdi(ad) }) : konuAdi(ad)}>
        {kart === 'secenek' ? (
          <>
            {ad === KUTU ? null : <Satir yazi={t('adDegis')} bas={() => kartKoy('ad')} />}
            {ad === KUTU ? null : <Satir yazi={t('birlestir')} bas={() => kartKoy('birlestir')} />}
            <Satir son yazi={t('aktar')} bas={() => {
              kapat()
              kapaninca(() => void zipPaylas(m().disariAktar(m().notlar({ konu: ad, en: -1 }).map((n) => n.id)), konuAdi(ad)).catch(() => bildirSoz('hata')))
            }} />
          </>
        ) : kart === 'ad' ? (
          <>
            <Yazilan odak ipucu={t('yeniAd')} ilk={ad} dugme={t('tamam')} ver={(y) => {
              if (y === ad) return kapat()
              let no: number | null
              try {
                no = m().adlandir(ad, y)
              } catch {
                olmazKoy(true)
                return false
              }
              kapat()
              const yeni = m().defter.konuAdi(y), don = adiKoy(yeni)
              if (no) bildir(yeni, no, don)
            }} />
            {olmaz ? <Yazi px={16} renk={IKINCI} accessibilityLiveRegion="polite" style={{ marginTop: 12 }}>{t('adOlmaz')}</Yazi> : null}
          </>
        ) : kart === 'birlestir' ? (
          <KonuListesi haric={ad} sec={(hedef) => {
            kapat()
            const no = m().birlestir(ad, hedef)
            bildir(t('birlesti', { ad, hedef }), no, adiKoy(hedef))
          }} />
        ) : null}
      </Alt>
    </View>
  )
}
