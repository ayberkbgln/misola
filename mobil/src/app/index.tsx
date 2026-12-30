import { useIsFocused, useRouter } from 'expo-router'
import { useMemo, useState } from 'react'
import { FlatList, Image, Pressable, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import Svg, { Defs, LinearGradient, RadialGradient, Rect, Stop } from 'react-native-svg'
import { KUTU, type Konu, type Not } from '../../cekirdek/defter.ts'
import { KONU } from '../../cekirdek/hazir.ts'
import { bildir } from '../bag/bildir.ts'
import { useSoz, useVeri } from '../bag/kanca.ts'
import { BELIRSIZ, GRI, IKINCI, KART, ZEMIN, acik } from '../cizim/renk.ts'
import { anaIzi } from '../cizim/yol.ts'
import { sayiAdi, yerine } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { KonuSec } from '../parca/Alt.tsx'
import { Inis } from '../parca/Inis.tsx'
import { AltMik, useAltYer } from '../parca/Mik.tsx'
import { Tel } from '../parca/Tel.tsx'
import { CIZIM, Catal, Dugme, Isaret, KucukIz, Simge, Yazi } from '../parca/temel.tsx'

const BAHCE: readonly string[] = Object.values(KONU.bahce)

/** Konunun sahnesi. Bahçe’nin kendi resmi var, ötekiler renginin ışığını alır. */
function Sahne({ en, renk, bahce }: { en: number; renk: string; bahce: boolean }) {
  const X = en / 390
  return (
    <View pointerEvents="none" style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 400, overflow: 'hidden' }}>
      {bahce ? <Image source={require('../../varlik/bahce.webp')} style={{ position: 'absolute', left: -178 * X, top: -44, width: 592 * X, height: 370 * X }} /> : null}
      <Svg width={en} height={400}>
        <Defs>
          <RadialGradient id="isik" gradientUnits="userSpaceOnUse" cx={en * .78} cy={40} rx={en * .95} ry={300} fx={en * .78} fy={40}>
            <Stop offset="0" stopColor={renk} stopOpacity={.34} />
            <Stop offset="0.5" stopColor={renk} stopOpacity={.1} />
            <Stop offset="1" stopColor={renk} stopOpacity={0} />
          </RadialGradient>
          <RadialGradient id="ad" gradientUnits="userSpaceOnUse" cx={96} cy={190} rx={270} ry={130} fx={96} fy={190}>
            <Stop offset="0" stopColor="#06100F" stopOpacity={.72} />
            <Stop offset="0.45" stopColor="#06100F" stopOpacity={.5} />
            <Stop offset="1" stopColor="#06100F" stopOpacity={0} />
          </RadialGradient>
          <LinearGradient id="yer" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0.32" stopColor={ZEMIN} stopOpacity={0} />
            <Stop offset="0.6" stopColor={ZEMIN} stopOpacity={.8} />
            <Stop offset="0.72" stopColor={ZEMIN} />
          </LinearGradient>
        </Defs>
        {bahce ? <Rect width={en} height={400} fill="url(#ad)" /> : <Rect width={en} height={400} fill="url(#isik)" />}
        <Rect width={en} height={400} fill="url(#yer)" />
      </Svg>
    </View>
  )
}

/** Yerini bekleyen en yeni not ve önerilen konular. */
function Bekleyen({ not }: { not: Not }) {
  const { t, dil, metni } = useSoz(), git = useRouter(), [sec, secKoy] = useState(false)
  const L = useVeri((m) => m.oneriler(not.id)).slice(0, 2)
  const tasi = (ad: string) => {
    const s = uygulama.al().m!.konuya([not.id], ad)
    bildir(yerine(dil, 'tasindi', ad), s.no)
  }
  return (
    <View style={{ borderRadius: 26, backgroundColor: KART, borderWidth: 1, borderColor: 'rgba(255,255,255,.08)', paddingVertical: 13, paddingLeft: 13, paddingRight: 11 }}>
      <Pressable onPress={() => git.push({ pathname: '/not', params: { id: not.id } })} accessibilityRole="button">
        <Yazi px={17} satir={24} numberOfLines={2}>{metni(not)}</Yazi>
      </Pressable>
      <View style={{ flexDirection: 'row', gap: 8, marginTop: 8 }}>
        <Catal a={L[0]?.renk ?? GRI} b={L[1]?.renk} />
        {L.map((k) => <Dugme key={k.ad} yazi={k.ad} renk={acik(k.renk)} cerceve={k.renk} bas={() => tasi(k.ad)} style={{ flex: 1 }} />)}
        {L.length ? <Simge d={CIZIM.diger} ad={t('baskaKonu')} boy={44} kalin={2.6} zemin="transparent" bas={() => secKoy(true)} /> : <Dugme yazi={t('baskaKonu')} cerceve={GRI} bas={() => secKoy(true)} style={{ flex: 1 }} />}
      </View>
      <KonuSec acik={sec} kapat={() => secKoy(false)} haric={KUTU} sec={tasi} />
    </View>
  )
}

function KonuSatiri({ k, sira, en }: { k: Konu; sira: number; en: number }) {
  const { dil, konuAdi, t } = useSoz(), git = useRouter(), ad = konuAdi(k.ad), iz = (ad.length > 11 ? 84 : 160) * en / 390
  return (
    <Pressable onPress={() => git.push({ pathname: '/konu', params: { ad: k.ad } })} accessibilityRole="button" accessibilityLabel={`${ad}, ${sayiAdi(dil, k.sayi)}`} style={({ pressed }) => ({ minHeight: 71, marginHorizontal: 24, opacity: pressed ? .6 : 1 })}>
      <View style={{ flexDirection: 'row', alignItems: 'center', height: 40 }}>
        <Yazi baslik px={25} satir={34} numberOfLines={1} style={{ flex: 1 }}>{ad}</Yazi>
        <KucukIz en={iz} sayi={k.sayi} sira={sira} renk={k.renk} />
        <Yazi px={16} renk={k.renk} style={{ width: 46, textAlign: 'right', fontVariant: ['tabular-nums'] }}>{k.sayi}</Yazi>
      </View>
      <Yazi px={16} satir={24} renk={IKINCI} numberOfLines={1}>{k.son === '' ? t('bosKonu') : k.son}</Yazi>
    </Pressable>
  )
}

export default function Ana() {
  const { width: en } = useWindowDimensions(), ic = useSafeAreaInsets(), git = useRouter(), { t, dil, metni } = useSoz(), gorunur = useIsFocused(), alt = useAltYer()
  const konular = useVeri((m) => m.konular()), bekleyen = useVeri((m) => m.notlar({ konu: KUTU, en: 1 }))[0]
  const bas = konular.find((k) => k.ad !== KUTU && k.sayi), son = useVeri((m) => (bas ? m.notlar({ konu: bas.ad, en: 1 })[0] : undefined))
  const kutu = konular.find((k) => k.ad === KUTU), renk = bas?.renk ?? BELIRSIZ, ust = Math.max(ic.top, 20) - 47
  const iz = useMemo(() => anaIzi(en), [en])
  return (
    <View style={{ flex: 1 }}>
      <FlatList
        data={konular.filter((k) => k !== bas && (k.ad !== KUTU || k.sayi > 0))}
        keyExtractor={(k) => k.ad}
        renderItem={({ item, index }) => <KonuSatiri k={item} sira={index} en={en} />}
        contentContainerStyle={{ paddingBottom: alt + 96 }}
        showsVerticalScrollIndicator={false}
        ListHeaderComponent={
          <View style={{ marginBottom: 14 }}>
            <View style={{ height: 288 + ust }}>
              <Sahne en={en} renk={renk} bahce={!!bas && BAHCE.includes(bas.ad)} />
              <Pressable onPress={() => git.push('/ayarlar')} accessibilityRole="button" accessibilityLabel={t('ayarlar')} hitSlop={8} style={{ position: 'absolute', left: 16, top: 56 + ust, width: 50, height: 46, alignItems: 'center', justifyContent: 'center' }}><Isaret /></Pressable>
              <View style={{ position: 'absolute', right: 24, top: 56 + ust }}><Simge d={CIZIM.ara} ad={t('ara')} zemin="rgba(8,14,14,.6)" bas={() => git.push('/ara')} /></View>
              <Tel en={en} boy={88} iz={iz} n={22} tur={1.6} ince={3} renk={renk} sicak akis={.6} kare={32} dur={!gorunur} style={{ position: 'absolute', left: 0, top: 220 + ust }} />
              {bas ? (
                <Pressable onPress={() => git.push({ pathname: '/konu', params: { ad: bas.ad } })} accessibilityRole="button" accessibilityLabel={`${bas.ad}, ${sayiAdi(dil, bas.sayi)}`} style={{ position: 'absolute', left: 22, right: 24, top: 128 + ust }}>
                  <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
                    <Yazi baslik px={62} satir={76} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={.45} maxFontSizeMultiplier={1} style={{ flex: 1, letterSpacing: -2.2 }}>{bas.ad}</Yazi>
                    <Yazi px={16} renk={acik(bas.renk)} style={{ fontVariant: ['tabular-nums'] }}>{sayiAdi(dil, bas.sayi)}</Yazi>
                  </View>
                  {son ? <Yazi px={18} satir={26} kalin={500} numberOfLines={1} style={{ marginLeft: 2 }}>{metni(son)}</Yazi> : null}
                </Pressable>
              ) : <Yazi baslik px={38} satir={46} style={{ position: 'absolute', left: 24, right: 80, top: 124 + ust }}>{t('basSoyle')}</Yazi>}
            </View>
            <View style={{ marginHorizontal: 12, marginTop: 6, gap: 10 }}>
              <Inis />
              {bekleyen ? <Bekleyen key={bekleyen.id} not={bekleyen} /> : null}
              {kutu && kutu.sayi > 1 ? <Yazi px={15} renk={IKINCI} style={{ marginLeft: 12 }}>{t('bekleyen', { n: kutu.sayi })}</Yazi> : null}
            </View>
          </View>
        }
      />
      <AltMik renk={renk} dur={!gorunur} />
    </View>
  )
}
