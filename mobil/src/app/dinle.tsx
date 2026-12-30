import * as Dokunus from 'expo-haptics'
import { useRouter } from 'expo-router'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { AccessibilityInfo, BackHandler, Linking, ScrollView, StyleSheet, View, useWindowDimensions } from 'react-native'
import Animated, { FadeIn, useDerivedValue, useReducedMotion, useSharedValue, withDelay, withTiming } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import Svg, { Defs, RadialGradient, Rect, Stop } from 'react-native-svg'
import { ANLAMADIM, KUTU } from '../../cekirdek/defter.ts'
import { MisolaHata, type Id } from '../../cekirdek/temel.ts'
import { bildir, izlenen } from '../bag/bildir.ts'
import { istek, istekAlindi, karsilik } from '../bag/istek.ts'
import { useDepo, useSoz, useVeri } from '../bag/kanca.ts'
import { BELIRSIZ, IKINCI, acik, karis } from '../cizim/renk.ts'
import { dinleIzi } from '../cizim/yol.ts'
import { sureAdi, yerine, type Soz } from '../dil/index.ts'
import { kaydaBasla, kayitDinle, uygulama } from '../kur.ts'
import { KonuSec } from '../parca/Alt.tsx'
import { Inis } from '../parca/Inis.tsx'
import { MikCizim, OnayCizim, Yuvar } from '../parca/Mik.tsx'
import { Tel, type Seviye } from '../parca/Tel.tsx'
import { BASLIK, Dugme, Yazi } from '../parca/temel.tsx'

type Evre = { ad: 'aciliyor' } | { ad: 'dinliyor' } | { ad: 'yaziyor' } | { ad: 'bitti'; id: Id } | { ad: 'oldu'; soz: Soz }

const HATA: Partial<Record<MisolaHata['kod'], Soz>> = { izin: 'izinKapali', mikrofon: 'mikrofonMesgul', mesgul: 'mikrofonMesgul', disk: 'diskDolu', model: 'modelBekliyor' }

/** Sözler tek tek belirir. Uzun notta bekletmez, birden gelir. */
function Sozler({ metin }: { metin: string }) {
  const L = metin.split(/\s+/), px = metin.length < 90 ? 37 : metin.length < 200 ? 27 : 21, satir = Math.round(px * 1.3)
  return (
    <View accessible accessibilityLabel={metin} style={{ flexDirection: 'row', flexWrap: 'wrap', columnGap: px * .27 }}>
      {L.length > 45 ? <Yazi baslik px={px} satir={satir}>{metin}</Yazi> : L.map((s, i) => (
        <Animated.Text key={i} entering={FadeIn.duration(260).delay(i * 70)} maxFontSizeMultiplier={1.2} style={{ fontFamily: BASLIK, fontSize: px, lineHeight: satir, letterSpacing: -.02 * px, color: '#ECEEF3', includeFontPadding: false }}>{s}</Animated.Text>
      ))}
    </View>
  )
}

/** Yazıya dönen notun sonucu: sözleri, sonra konusu. */
function Sonuc({ id, ust, alt, eve, tekrar }: { id: Id; ust: number; alt: number; eve: () => void; tekrar: () => void }) {
  const { t, dil, konuAdi, metni } = useSoz(), not = useVeri((m) => m.not(id)), oneri = useVeri((m) => m.oneriler(id)).slice(0, 2), [sec, secKoy] = useState(false)
  const kutuda = not?.konu === KUTU, anlamadi = not?.metin === ANLAMADIM && not.neden?.tur === 'anlasilmadi' ? not.neden : null, dur = sec || !!anlamadi
  useEffect(() => {
    if (!not) return eve()
    if (dur) return
    let s: ReturnType<typeof setTimeout> | undefined, bitti = false
    void AccessibilityInfo.isScreenReaderEnabled().then((e) => {
      if (!e && !bitti) s = setTimeout(eve, (kutuda ? 7000 : 3400) + Math.min(45, metni(not).split(' ').length) * 70)
    })
    return () => {
      bitti = true
      clearTimeout(s)
    }
  }, [not, dur, kutuda, eve, metni])
  if (!not) return null
  const m = uygulama.al().m!, tasi = (ad: string) => {
    bildir(yerine(dil, 'tasindi', ad), m.konuya([id], ad).no)
  }
  return (
    <>
      <Animated.View entering={FadeIn.duration(400).delay(300)} style={{ position: 'absolute', left: 36, right: 14, top: ust - 60, flexDirection: 'row', alignItems: 'flex-end' }}>
        <Yazi baslik px={anlamadi ? 28 : 40} satir={48} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={.5} style={{ flex: 1 }}>{anlamadi ? t('anlamadim') : konuAdi(not.konu)}</Yazi>
        {anlamadi ? null : <Dugme yazi={t('degistir')} renk={acik(not.renk)} bas={() => secKoy(true)} />}
      </Animated.View>
      <ScrollView style={{ position: 'absolute', left: 78, right: 20, top: ust + 40, height: alt - ust - 110 }} contentContainerStyle={{ gap: 16, paddingBottom: 24 }}>
        {anlamadi ? (
          <>
            {anlamadi.sebep === 'kisik' || anlamadi.sebep === 'gurultu' ? <Yazi px={17} renk={IKINCI}>{t(anlamadi.sebep)}</Yazi> : null}
            {anlamadi.tahmin ? <Yazi px={17} renk={IKINCI}>{t('duydum')}</Yazi> : null}
            {anlamadi.tahmin ? <Sozler metin={anlamadi.tahmin} /> : null}
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
              {anlamadi.tahmin ? <Dugme yazi={t('boyleYaz')} cerceve="#7CE0B8" renk="#A9F0D3" bas={() => m.duzenle(id, anlamadi.tahmin, not.rev)} /> : null}
              <Dugme yazi={t('sil')} cerceve={IKINCI} bas={() => {
                bildir(t('silindi'), m.sil([id]))
                eve()
              }} />
            </View>
          </>
        ) : <Sozler metin={metni(not)} />}
        {kutuda && !anlamadi && oneri.length ? (
          <Animated.View entering={FadeIn.duration(400).delay(700)} style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
            {oneri.map((k) => <Dugme key={k.ad} yazi={k.ad} renk={acik(k.renk)} cerceve={k.renk} bas={() => tasi(k.ad)} />)}
          </Animated.View>
        ) : null}
      </ScrollView>
      <Alttaki alt={alt} orta={<Yuvar boy={96} ad={t(anlamadi ? 'tekrar' : 'notSoyle')} bas={tekrar}><MikCizim en={52} /></Yuvar>} sag={<Dugme yazi={t('kapat')} bas={eve} />} />
      <KonuSec acik={sec} kapat={() => secKoy(false)} haric={not.konu} sec={tasi} />
    </>
  )
}

function Alttaki({ alt, sol, orta, sag }: { alt: number; sol?: ReactNode; orta: ReactNode; sag?: ReactNode }) {
  return (
    <View pointerEvents="box-none" style={{ position: 'absolute', left: 10, right: 10, top: alt - 48, height: 96, flexDirection: 'row', alignItems: 'center' }}>
      <View style={{ flex: 1, alignItems: 'flex-start' }}>{sol}</View>
      {orta}
      <View style={{ flex: 1, alignItems: 'flex-end' }}>{sag}</View>
    </View>
  )
}

export default function Dinle() {
  const { width: en, height: boy } = useWindowDimensions(), ic = useSafeAreaInsets(), git = useRouter(), { t, dil } = useSoz(), sakin = useReducedMotion()
  const [tur, turKoy] = useState(0), [evre, evreKoy] = useState<Evre>({ ad: 'aciliyor' }), [sn, snKoy] = useState(0), [ara, araKoy] = useState('')
  const seviye = useSharedValue<Seviye>({ son: [], say: 0 }), son = useSharedValue(0), gecis = useSharedValue(0), hedef = useSharedValue(BELIRSIZ)
  const renk = useDerivedValue(() => karis(BELIRSIZ, hedef.get(), gecis.get()))
  const ust = 132 + Math.max(ic.top, 20) - 47, alt = boy - Math.max(92, ic.bottom + 60), iz = useMemo(() => dinleIzi(en, ust, alt), [en, ust, alt])
  const id = useRef<Id | null>(null)
  const eve = useCallback(() => (git.canGoBack() ? git.back() : git.replace('/')), [git])

  useEffect(() => {
    let cikti = false
    const sure = sakin ? 0 : 700, L: number[] = []
    const oldu = (e: Evre) => {
      evreKoy(e)
      if (e.ad === 'oldu') son.set(withTiming(0, { duration: sure }))
    }
    const hata = (e: unknown, korundu = false) => {
      const kod = e instanceof MisolaHata ? e.kod : null
      if (!cikti) oldu({ ad: 'oldu', soz: kod === 'iptal' ? 'duymadim' : (kod && HATA[kod]) ?? (korundu ? 'sesDurdu' : 'hata') })
    }
    id.current = izlenen.id = null
    seviye.set({ son: [], say: 0 })
    gecis.set(0)
    son.set(withTiming(.78, { duration: sure }))
    const birak = kayitDinle((o) => {
      if (o.tur === 'durum') {
        if (o.durum.id && o.durum.id === id.current && o.durum.asama === 'kapatiliyor') evreKoy({ ad: 'yaziyor' })
        return
      }
      if (!id.current || o.id !== id.current) return
      if (o.tur === 'seviye') {
        L.push(o.deger)
        if (L.length > 96) L.shift()
        seviye.set({ son: [...L], say: seviye.get().say + 1 })
        snKoy(Math.floor(o.sure))
      } else if (o.tur === 'ara') araKoy(o.metin)
      else if (o.tur === 'bos') oldu({ ad: 'oldu', soz: 'duymadim' })
      else if (o.tur === 'hata') hata(o.hata, o.sesKorundu)
      else if (o.tur === 'bitti') {
        const n = uygulama.al().m!.not(o.id)
        if (!n) return eve()
        hedef.set(o.anladi ? n.renk : BELIRSIZ)
        const bekle = sakin ? 0 : 300
        gecis.set(withDelay(bekle, withTiming(1, { duration: sure })))
        son.set(withDelay(bekle, withTiming(1, { duration: sure })))
        void Dokunus.notificationAsync(o.anladi ? Dokunus.NotificationFeedbackType.Success : Dokunus.NotificationFeedbackType.Warning)
        if (o.geriNo && o.tasinan) bildir(yerine(dil, 'tasindi', n.konu), o.geriNo)
        AccessibilityInfo.announceForAccessibility(`${n.metin}. ${n.konu}`)
        oldu({ ad: 'bitti', id: o.id })
      }
    })
    kaydaBasla(() => cikti).then((i) => {
      if (cikti) return
      id.current = izlenen.id = i
      const { durum } = uygulama.al().m!.kayit
      evreKoy({ ad: durum().asama === 'dinliyor' && durum().id === i ? 'dinliyor' : 'yaziyor' })
      AccessibilityInfo.announceForAccessibility(t('dinliyorum'))
    }).catch(hata)
    return () => {
      cikti = true
      birak()
      izlenen.id = null
      const { kayit } = uygulama.al().m!
      if (id.current && kayit.durum().id === id.current && kayit.durum().asama === 'dinliyor') void kayit.bitir()      // ekran nasıl kapanırsa kapansın söylenen kaybolmaz
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- her tur yeni bir kayıttır
  }, [tur])

  const bitir = () => void uygulama.al().m!.kayit.bitir('elle')
  const tekrar = () => {
    snKoy(0)
    araKoy('')
    evreKoy({ ad: 'aciliyor' })
    turKoy((n) => n + 1)
  }
  // Kestirme bu ekran açıkken de gelir: dinliyorsa sürer, bitmişse yeni not başlar
  const n = useDepo(istek)
  useEffect(() => {
    if (!n) return
    istekAlindi()
    const dinliyor = evre.ad === 'aciliyor' || (evre.ad === 'dinliyor' && uygulama.al().m!.kayit.durum().asama === 'dinliyor')
    if (karsilik({ hazir: true, basladi: true, yol: '/dinle', dinliyor }) === 'yeniden') tekrar()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- yalnız istek gelince bakılır
  }, [n])
  useEffect(() => {
    const d = BackHandler.addEventListener('hardwareBackPress', () => {
      if (evre.ad !== 'dinliyor' || !id.current) return false
      void uygulama.al().m!.kayit.bitir('elle')
      return true
    })
    return () => d.remove()
  }, [evre.ad])
  useEffect(() => {                                      // kısayola bir daha basıldı, ekranda önceki not duruyor
    const d = Linking.addEventListener('url', ({ url }) => {
      if (/^misola:\/+dinle\/?$/.test(url) && evre.ad !== 'aciliyor' && uygulama.al().m!.kayit.durum().asama !== 'dinliyor') tekrar()
    })
    return () => d.remove()
  }, [evre.ad])

  return (
    <View style={{ flex: 1, backgroundColor: '#07090B' }}>
      <Svg width={en} height={boy} style={StyleSheet.absoluteFill}>
        <Defs>
          <RadialGradient id="d" gradientUnits="userSpaceOnUse" cx={en / 2} cy={boy * .92} rx={480 * en / 390} ry={460} fx={en / 2} fy={boy * .92}>
            <Stop offset="0" stopColor="#10241F" />
            <Stop offset="0.78" stopColor="#07090B" />
          </RadialGradient>
        </Defs>
        <Rect width={en} height={boy} fill="url(#d)" />
      </Svg>
      <Tel en={en} boy={boy} iz={iz} n={42} tur={2.4} gecikme={2.4} ince={3} renk={renk} sicak seviye={seviye} son={son} isik={[en / 2, alt - 52, 190]} style={StyleSheet.absoluteFill} />
      {evre.ad === 'bitti' ? <Sonuc id={evre.id} ust={ust} alt={alt} eve={eve} tekrar={tekrar} /> : (
        <>
          <View accessibilityLiveRegion="polite" style={{ position: 'absolute', left: 78, right: 24, top: ust + 44, gap: 14, alignItems: 'flex-start' }}>
            <Yazi baslik px={27} satir={36} renk={evre.ad === 'oldu' ? undefined : IKINCI}>{evre.ad === 'aciliyor' ? ' ' : t(evre.ad === 'dinliyor' ? 'dinliyorum' : evre.ad === 'yaziyor' ? 'ceviriyorum' : evre.soz)}</Yazi>
            {ara && evre.ad !== 'oldu' ? <Yazi px={20} satir={29} numberOfLines={7} ellipsizeMode="head">{ara}</Yazi> : null}
            {evre.ad === 'oldu' && evre.soz === 'izinKapali' ? <Dugme yazi={t('ayarlariAc')} cerceve="#7CE0B8" renk="#A9F0D3" bas={() => void Linking.openSettings()} /> : null}
            {evre.ad === 'oldu' && evre.soz === 'modelBekliyor' ? <View style={{ alignSelf: 'stretch', marginLeft: -62, marginRight: -8 }}><Inis /></View> : null}
          </View>
          <Alttaki
            alt={alt}
            sol={evre.ad === 'oldu' ? null : <Dugme yazi={t('vazgec')} renk="#B4C0BB" bas={() => {
              if (id.current) void uygulama.al().m!.kayit.vazgec(id.current)
              eve()
            }} />}
            orta={evre.ad === 'dinliyor' || evre.ad === 'aciliyor' ? <Yuvar boy={96} ad={t('bitir')} bas={bitir} kapali={evre.ad === 'aciliyor'}><OnayCizim /></Yuvar> : <Yuvar boy={96} ad={t(evre.ad === 'oldu' ? 'tekrar' : 'notSoyle')} bas={tekrar}><MikCizim en={52} /></Yuvar>}
            sag={evre.ad === 'dinliyor' || evre.ad === 'aciliyor'
              ? <Yazi px={16} kalin={500} accessibilityLabel={sureAdi(dil, sn)} style={{ paddingRight: 14, fontVariant: ['tabular-nums'] }}>{sureAdi(dil, sn)}</Yazi>
              : <Dugme yazi={t('kapat')} bas={eve} />}
          />
        </>
      )}
    </View>
  )
}
