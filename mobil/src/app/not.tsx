import { useLocalSearchParams, useNavigation, useRouter } from 'expo-router'
import { useEffect, useRef, useState } from 'react'
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, Share, TextInput, View, useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ANLAMADIM, KUTU, type Not } from '../../cekirdek/defter.ts'
import { kelimeEkle } from '../bag/ayar.ts'
import { bildir, bildirSoz } from '../bag/bildir.ts'
import { useSoz, useVeri } from '../bag/kanca.ts'
import { saat } from '../bag/saat.ts'
import { IKINCI, KART, KUSKU, SOLUK, YAZI, acik } from '../cizim/renk.ts'
import { gunAdi, saatAdi, yerine } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { Alt, KonuSec, Yazilan } from '../parca/Alt.tsx'
import { Cal } from '../parca/Cal.tsx'
import { Ust } from '../parca/Ust.tsx'
import { Dugme, Simge, Yazi } from '../parca/temel.tsx'

const PAYLAS = 'M10 12.5V2.8M6.4 6 10 2.6 13.600 6M4 10.500V17h12v-6.500', SIL = 'M3.500 5.500h13M8 5.500V3h4v2.500M5.300 5.500 6.200 17h7.600l.9-11.500'

/** Emin olunmayan sözler metnin içinde kendi yerinde durur. */
function parcala(metin: string, sozler: readonly string[]) {
  const L: { y: string; k: boolean }[] = []
  let kalan = metin
  for (const s of sozler) {
    const i = kalan.indexOf(s)
    if (i < 0) continue
    L.push({ y: kalan.slice(0, i), k: false }, { y: s, k: true })
    kalan = kalan.slice(i + s.length)
  }
  return [...L, { y: kalan, k: false }].filter((p) => p.y)
}

function Neden({ n }: { n: Not }) {
  const { t } = useSoz(), d = n.neden
  if (!d || n.konu === KUTU || d.tur === 'anlasilmadi') return null
  const soz = d.tur === 'söyledin' ? t('soyledin') : d.sozler.length ? t('gecen', { sozler: d.sozler.join(', ') }) : null
  return soz ? (
    <View style={{ gap: 2 }}>
      <Yazi px={15} renk={SOLUK}>{t('nedenBurada')}</Yazi>
      <Yazi px={16} renk={IKINCI}>{soz}</Yazi>
    </View>
  ) : null
}

export default function NotSayfasi() {
  const { id } = useLocalSearchParams<{ id: string }>(), git = useRouter(), ic = useSafeAreaInsets(), { width: en } = useWindowDimensions(), { t, dil, konuAdi, metni } = useSoz()
  const n = useVeri((m) => m.not(id)), yakin = useVeri((m) => m.yakin(id, 3))
  const [yazi, yaziKoy] = useState<string | null>(null), [sec, secKoy] = useState(false), [soz, sozKoy] = useState<{ eski: string; yeni?: string } | null>(null)
  const acikYazi = useRef<{ metin: string; ilk: string; asil: string; konu: string } | null>(null), m = () => uygulama.al().m!, bu = useNavigation()

  /** Dönen: ekran kapanabilir mi. `elle`: "Tamam"a basıldı, yalnız o zaman hiç dokunulmamış tahmin de onaylanmış sayılır. */
  function kaydet(elle: boolean) {
    const a = acikYazi.current, y = a?.metin.trim()
    if (a && y && (elle || y !== a.ilk) && y !== a.asil) {
      try {
        const s = m().not(id)
        if (s && !s.sil && s.metin === a.asil) m().duzenle(id, y, s.rev)
        else {                                           // açıkken başka cihazda değişmiş ya da silinmiş
          void m().yaz(y, a.konu).catch(() => bildirSoz('hata'))
          bildirSoz('baskaYerde')
        }
      } catch {
        bildirSoz('kaydedemedim')
        return false
      }
    }
    acikYazi.current = null
    yaziKoy(null)
    return true
  }
  const birak = useRef(kaydet)
  useEffect(() => void (birak.current = kaydet))
  useEffect(() => bu.addListener('beforeRemove', (e) => {      // geri dönmek de kaydetmektir
    if (acikYazi.current && !birak.current(false)) e.preventDefault()
  }), [bu])

  if (!n || n.sil) return <View style={{ flex: 1 }}><Ust /><Yazi px={18} renk={SOLUK} style={{ margin: 24 }}>{t('bulunamadi')}</Yazi></View>
  const anlamadi = n.metin === ANLAMADIM && n.neden?.tur === 'anlasilmadi' ? n.neden : null, boy = n.metin.length < 90 ? 30 : n.metin.length < 260 ? 23 : 19, bicim = { fontFamily: 'Geologica-Light', fontSize: boy, lineHeight: Math.round(boy * 1.36), color: YAZI, letterSpacing: -.015 * boy } as const
  const duzenle = () => {
    const y = anlamadi ? anlamadi.tahmin : n.metin
    acikYazi.current = { metin: y, ilk: y, asil: n.metin, konu: n.konu }
    yaziKoy(y)
  }
  return (
    <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={{ flex: 1 }}>
      <Ust>
        {yazi !== null ? <Dugme yazi={t('tamam')} renk="#A9F0D3" bas={() => void kaydet(true)} /> : (
          <>
            <Simge d={PAYLAS} ad={t('paylas')} bas={() => void Share.share({ message: metni(n) }).catch(() => {})} />
            <Simge d={SIL} ad={t('sil')} bas={() => {
              const no = m().sil([id])
              git.back()
              bildir(t('silindi'), no)
            }} />
          </>
        )}
      </Ust>
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingHorizontal: 24, paddingBottom: ic.bottom + 32, gap: 22 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <Dugme yazi={konuAdi(n.konu)} renk={acik(n.renk)} cerceve={n.renk} bas={() => secKoy(true)} style={{ flexShrink: 1 }} />
          <Yazi px={15} renk={SOLUK} style={{ fontVariant: ['tabular-nums'] }}>{`${gunAdi(dil, n.tarih, saat.tarih(saat.simdi()))} ${saatAdi(dil, n.tarih)}`}</Yazi>
        </View>
        {yazi !== null ? (
          <TextInput multiline autoFocus defaultValue={yazi} onChangeText={(y) => {
            if (acikYazi.current) acikYazi.current.metin = y
          }} accessibilityLabel={metni(n)} maxFontSizeMultiplier={1.4} scrollEnabled={false} style={[bicim, { padding: 0, textAlignVertical: 'top' }]} />
        ) : (
          <Pressable onPress={duzenle} accessibilityRole="button">
            <Yazi baslik style={bicim}>
              {parcala(metni(n), n.kusku.map((k) => k[0])).map((p, i) => (p.k
                ? <Yazi key={i} baslik style={[bicim, { color: KUSKU, textDecorationLine: 'underline', textDecorationStyle: 'dotted' }]} onPress={() => sozKoy({ eski: p.y })} accessibilityHint={t('eminDegil')}>{p.y}</Yazi>
                : p.y))}
            </Yazi>
          </Pressable>
        )}
        {anlamadi?.tahmin && yazi === null ? (
          <View style={{ borderRadius: 22, backgroundColor: KART, padding: 18, gap: 10, alignItems: 'flex-start' }}>
            <Yazi px={15} renk={SOLUK}>{t('duydum')}</Yazi>
            <Yazi px={18}>{anlamadi.tahmin}</Yazi>
            <Dugme yazi={t('boyleYaz')} cerceve="#7CE0B8" renk="#A9F0D3" bas={() => m().duzenle(id, anlamadi.tahmin, n.rev)} />
          </View>
        ) : null}
        {n.ses || n.dalga?.length ? <Cal key={id} not={n} en={en - 48} renk={n.renk} /> : null}
        {n.sesEksik ? <Yazi px={16} renk={SOLUK}>{t('sesYok')}</Yazi> : null}
        {n.cakisma ? <Yazi px={16} renk={SOLUK}>{t('cakisma')}</Yazi> : null}
        <Neden n={n} />
        {yakin.length ? (
          <View style={{ gap: 4 }}>
            <Yazi px={15} renk={SOLUK}>{t('benzer')}</Yazi>
            {yakin.map((y) => (
              <Pressable key={y.id} onPress={() => git.push({ pathname: '/not', params: { id: y.id } })} accessibilityRole="button" style={({ pressed }) => ({ minHeight: 48, flexDirection: 'row', alignItems: 'center', gap: 12, opacity: pressed ? .6 : 1 })}>
                <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: y.renk }} />
                <Yazi px={17} numberOfLines={2} style={{ flex: 1 }}>{metni(y)}</Yazi>
              </Pressable>
            ))}
          </View>
        ) : null}
      </ScrollView>
      <KonuSec acik={sec} kapat={() => secKoy(false)} haric={n.konu} sec={(ad) => {
        const s = m().konuya([id], ad)
        bildir(yerine(dil, 'tasindi', konuAdi(ad)), s.no)
      }} />
      <Alt acik={!!soz} kapat={() => sozKoy(null)} baslik={soz?.yeni ? t('hep', { b: soz.yeni }) : t('eminDegil')}>
        {soz?.yeni ? (
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Dugme yazi={t('evet')} cerceve="#7CE0B8" renk="#A9F0D3" style={{ flex: 1 }} bas={() => {
              kelimeEkle(soz.yeni!, soz.eski)
              sozKoy(null)
            }} />
            <Dugme yazi={t('hayir')} cerceve={IKINCI} style={{ flex: 1 }} bas={() => sozKoy(null)} />
          </View>
        ) : soz ? (
          <Yazilan odak ilk={soz.eski} ipucu={soz.eski} dugme={t('tamam')} ver={(y) => {
            const s = m().not(id)
            if (y === soz.eski || !s) return sozKoy(null)
            m().duzenle(id, s.metin.replace(soz.eski, () => y), s.rev)
            sozKoy({ eski: soz.eski, yeni: y })
          }} />
        ) : null}
      </Alt>
    </KeyboardAvoidingView>
  )
}
