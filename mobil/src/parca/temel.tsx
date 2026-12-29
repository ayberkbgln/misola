import type { ReactNode } from 'react'
import { Pressable, Text, type StyleProp, type TextProps, type TextStyle, type ViewStyle } from 'react-native'
import Svg, { Path } from 'react-native-svg'
import { KATMAN, KOYU, izKur, telSvg } from '../cizim/tel.ts'
import { GRI, YAZI, saydam } from '../cizim/renk.ts'
import { useMemo } from 'react'

export const BASLIK = 'Geologica-Light'
const AILE = { 400: 'HankenGrotesk-Regular', 500: 'HankenGrotesk-Medium', 600: 'HankenGrotesk-SemiBold' }

/** Kullanıcının seçtiği yazı boyu izlenir, düzen taşmasın diye 1,4 katta durur. */
export function Yazi({ px = 17, kalin = 400, renk = YAZI, baslik, satir, style, ...p }: TextProps & { px?: number; kalin?: 400 | 500 | 600; renk?: string; baslik?: boolean; satir?: number; style?: StyleProp<TextStyle> }) {
  return (
    <Text
      maxFontSizeMultiplier={1.4}
      {...p}
      style={[{ fontFamily: baslik ? BASLIK : AILE[kalin], fontSize: px, lineHeight: satir ?? Math.round(px * (baslik ? 1.24 : 1.42)), color: renk, letterSpacing: baslik ? -.02 * px : 0, includeFontPadding: false }, style]}
    />
  )
}

/** Dokunma alanı en az 44. */
export function Dugme({ yazi, okunur, renk = YAZI, cerceve, bas, kapali, style, ek }: { yazi: string; okunur?: string; renk?: string; cerceve?: string; bas: () => void; kapali?: boolean; style?: StyleProp<ViewStyle>; ek?: ReactNode }) {
  return (
    <Pressable
      onPress={bas}
      disabled={kapali}
      accessibilityRole="button"
      accessibilityLabel={okunur}
      accessibilityState={{ disabled: !!kapali }}
      style={({ pressed }) => [
        { minHeight: 44, paddingHorizontal: 14, borderRadius: cerceve ? 22 : 12, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, opacity: kapali ? .4 : 1 },
        cerceve ? { borderWidth: 1, borderColor: saydam(cerceve, .55) } : null,
        pressed ? { backgroundColor: saydam(renk.startsWith('#') ? renk : YAZI, .1) } : null,
        style,
      ]}
    >
      {ek}
      <Yazi px={16} kalin={500} renk={renk} numberOfLines={1}>{yazi}</Yazi>
    </Pressable>
  )
}

/** Yuvarlak simge düğmesi. */
export function Simge({ d, ad, bas, boy = 46, renk = YAZI, zemin, kutu = 20, kalin = 1.6, dolu }: { d: string; ad: string; bas: () => void; boy?: number; renk?: string; zemin?: string; kutu?: number; kalin?: number; dolu?: boolean }) {
  return (
    <Pressable
      onPress={bas}
      accessibilityRole="button"
      accessibilityLabel={ad}
      hitSlop={4}
      style={({ pressed }) => ({ width: boy, height: boy, borderRadius: boy / 2, alignItems: 'center', justifyContent: 'center', backgroundColor: pressed ? saydam(YAZI, .12) : zemin, borderWidth: zemin ? 1 : 0, borderColor: saydam('#FFFFFF', .2) })}
    >
      <Svg width={kutu} height={kutu} viewBox="0 0 20 20" fill="none">
        <Path d={d} stroke={dolu ? undefined : renk} fill={dolu ? renk : undefined} strokeWidth={kalin} strokeLinecap="round" strokeLinejoin="round" />
      </Svg>
    </Pressable>
  )
}

export const CIZIM = {
  ara: 'M13.4 13.4 17.5 17.5M15 8.8A6.2 6.2 0 1 1 2.6 8.8a6.2 6.2 0 0 1 12.4 0Z',
  geri: 'M12.5 3.5 6 10l6.5 6.5',
  diger: 'M3.5 10h.01M10 10h.01M16.5 10h.01',
  kapat: 'M4.5 4.5l11 11M15.5 4.5l-11 11',
  cal: 'M6 3.6v12.8L16.4 10Z',
  dur: 'M5 4h3.4v12H5ZM11.6 4H15v12h-3.4Z',
}

/** Misola'nın işareti: üç tel tek uca toplanır. */
export function Isaret({ en = 34, renk = YAZI }: { en?: number; renk?: string }) {
  return (
    <Svg width={en} height={en * 22 / 34} viewBox="0 0 34 22" fill="none" stroke={renk} strokeWidth={1.6} strokeLinecap="round">
      <Path d="M1 3 C5 3 5 8 9 8 S13 3 17 5 S22 11 33 11" />
      <Path d="M1 11 C5 8 6 14 10 13 S14 11 18 11 L33 11" />
      <Path d="M1 19 C5 19 5 14 9 15 S13 18 17 15 S22 11 33 11" />
    </Svg>
  )
}

/** Notun kendi sesi: kayıttan ölçülen çubuklar. */
export function Dalga({ dalga, en, boy = 32, renk, oran = 1 }: { dalga: readonly number[] | null; en: number; boy?: number; renk: string; oran?: number }) {
  const d = useMemo(() => {
    const L = dalga?.length ? dalga : [0], n = Math.max(8, Math.floor(en / 5)), y = ['', '']
    for (let i = 0; i < n; i++) {
      const v = L[Math.min(L.length - 1, Math.floor((i / n) * L.length))]!, h = Math.max(.6, (Math.min(1, v / 100) * (boy - 2)) / 2), x = 1 + (i * (en - 2)) / (n - 1)
      y[i / n < oran ? 0 : 1] += `M${x.toFixed(1)} ${(boy / 2 - h).toFixed(1)}V${(boy / 2 + h).toFixed(1)}`
    }
    return y
  }, [dalga, en, boy, oran])
  return (
    <Svg width={en} height={boy} accessible={false}>
      {d[1] ? <Path d={d[1]} stroke={renk} strokeOpacity={.35} strokeWidth={2} strokeLinecap="round" /> : null}
      {d[0] ? <Path d={d[0]} stroke={renk} strokeWidth={2} strokeLinecap="round" /> : null}
    </Svg>
  )
}

/** Konu satırındaki küçük iz. Not çoğaldıkça demet kabarır. */
export function KucukIz({ en, boy = 44, sayi, sira, renk }: { en: number; boy?: number; sayi: number; sira: number; renk: string }) {
  const d = useMemo(() => {
    const s = 1.2 + sira * 2.7, guc = Math.min(boy / 2 - 3, 11 + sayi * .75)
    const iz = izKur(60, (t) => [2 + (en - 4) * t, boy / 2], (t) => (sayi ? guc * Math.pow(Math.sin(t * Math.PI), 1.2) * (.35 + .65 * Math.abs(Math.sin(t * (3 + Math.min(sayi, 24) * .28) + s))) : 0))
    return telSvg(iz, { an: 2 + s, n: 13, ince: 2, tur: 1.4 + Math.min(sayi, 24) / 14 })
  }, [en, boy, sayi, sira])
  return (
    <Svg width={en} height={boy} fill="none" stroke={renk} strokeLinecap="round" accessible={false}>
      {d.map((q, i) => (i < 2 && q ? <Path key={'h' + i} d={q} strokeWidth={5} strokeOpacity={.06} /> : null))}
      {Array.from({ length: KATMAN }, (_, i) => (d[i] ? <Path key={i} d={d[i]} strokeWidth={i < 2 ? 1.5 : .95} strokeOpacity={KOYU[i]! * .9} /> : null))}
    </Svg>
  )
}

/** Yerini bekleyen notun küçük resmi: ses iki konuya ayrılır. */
export function Catal({ a, b }: { a: string; b?: string }) {
  return (
    <Svg width={58} height={44} viewBox="0 0 58 44" fill="none" strokeWidth={2.2} strokeLinecap="round" accessible={false}>
      <Path d="M2 20v4M7 15v14M12 9v26M17 14v16M22 18v8" stroke={GRI} />
      <Path d={b ? 'M28 22C40 22 38 9 56 9' : 'M28 22H56'} stroke={a} />
      {b ? <Path d="M28 22C40 22 38 35 56 35" stroke={b} /> : null}
    </Svg>
  )
}
