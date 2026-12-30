import type { ReactNode } from 'react'
import Svg, { Circle, Defs, G, LinearGradient, Path, RadialGradient, Rect, Stop, Text } from 'react-native-svg'
import { KART, YAZI } from '../cizim/renk.ts'
import { KATMAN, KOYU, egri, izKur, telSvg } from '../cizim/tel.ts'
import { BASLIK } from './temel.tsx'

const NANE = '#7CE0B8', KENAR = '#454B58', DOLGU = '#1B1F28', EKRAN = '#0B0D12', EN = 312, BOY = 148

type Nokta = readonly [number, number]
/** Eğri boyunca duran ses demeti. Uçları ince, ortası açık. */
const demet = (p: readonly [Nokta, Nokta, Nokta, Nokta], guc: number, an: number) =>
  telSvg(izKur(80, (t) => egri(p, t), (t) => 1 + guc * Math.pow(Math.sin(Math.min(1, t * 1.05) * Math.PI), 1.4)), { an, n: 13, ince: 2.4, tur: 1.6 })

const TEL = {
  eylem: demet([[121, 57], [178, 57], [206, 104], [312, 92]], 25, 1.2),
  kilit: demet([[222, 98], [214, 40], [150, 66], [128, -4]], 15, 2.1),
  kilitEski: demet([[156, 104], [156, 146], [196, 128], [216, 152]], 9, 2.1),
  denetim: demet([[178, 100], [216, 100], [240, 58], [312, 70]], 20, 3.2),
  soz: demet([[122, 74], [158, 74], [176, 74], [216, 74]], 21, 1.7),
}

function Tuval({ en, children }: { en: number; children: ReactNode }) {
  return (
    <Svg width={en} height={(en * BOY) / EN} viewBox={`0 0 ${EN} ${BOY}`} fill="none" accessible={false}>
      <Defs>
        <RadialGradient id="nane" cx="50%" cy="28%" r="78%">
          <Stop offset="0" stopColor="#A6F2D3" />
          <Stop offset="1" stopColor="#63CDA2" />
        </RadialGradient>
        <LinearGradient id="son" x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0" stopColor={KART} stopOpacity={0} />
          <Stop offset="1" stopColor={KART} />
        </LinearGradient>
      </Defs>
      {children}
    </Svg>
  )
}

const Demet = ({ d }: { d: string[] }) => (
  <G stroke={NANE} strokeLinecap="round">
    {d.slice(0, 2).map((q, i) => <Path key={i} d={q} strokeWidth={6} strokeOpacity={.08} />)}
    {Array.from({ length: KATMAN }, (_, i) => <Path key={i} d={d[i]} strokeWidth={i < 2 ? 1.5 : .95} strokeOpacity={KOYU[i]! * .9} />)}
  </G>
)

/** Misola'nın düğmesi, küçük boy. */
const Mik = ({ x, y, r }: { x: number; y: number; r: number }) => (
  <G>
    <Circle cx={x} cy={y} r={r * 1.5} fill={NANE} fillOpacity={.09} />
    <Circle cx={x} cy={y} r={r} fill="url(#nane)" />
    <Path transform={`translate(${x - 22 * r / 38} ${y - 18 * r / 38}) scale(${r / 38})`} d="M3 18h.01M9.3 13v10M15.6 7v22M22 2v32M28.4 9v18M34.7 14v8M41 18h.01" stroke="#072019" strokeWidth={3.2} strokeLinecap="round" />
  </G>
)

/** Aşağıda kesilen telefon karta karışır. */
const Son = () => <Rect y={BOY - 44} width={EN} height={45} fill="url(#son)" />

/** Telefonun sol kenarı: en üstteki düğmeye basılıyor, ses oradan içeri akıyor. */
export const EylemCizim = ({ en }: { en: number }) => (
  <Tuval en={en}>
    <Rect x={115} y={84} width={6} height={27} rx={3} fill={KENAR} />
    <Rect x={115} y={118} width={6} height={27} rx={3} fill={KENAR} />
    <Rect x={120} y={12} width={260} height={300} rx={40} fill={EKRAN} stroke={KENAR} strokeWidth={2} />
    <Demet d={TEL.eylem} />
    <Rect x={114} y={47} width={7} height={20} rx={3.5} fill={NANE} />
    <Path d="M103 49a13 13 0 0 0 0 16M94 43a24 24 0 0 0 0 28M85 37a35 35 0 0 0 0 40" stroke={NANE} strokeWidth={1.6} strokeLinecap="round" strokeOpacity={.55} />
    <Son />
  </Tuval>
)

/** Kilit ekranının altı. Eski sürümde düğme saatin altındadır. */
export const KilitCizim = ({ en, eski }: { en: number; eski?: boolean }) => (
  <Tuval en={en}>
    {eski ? (
      <>
        <Rect x={76} y={10} width={160} height={300} rx={32} fill={EKRAN} stroke={KENAR} strokeWidth={2} />
        <Text x={156} y={68} textAnchor="middle" fontFamily={BASLIK} fontSize={40} fill={YAZI} fillOpacity={.8}>9:41</Text>
        <Circle cx={114} cy={98} r={14} fill={DOLGU} />
        <Circle cx={198} cy={98} r={14} fill={DOLGU} />
        <Demet d={TEL.kilitEski} />
        <Mik x={156} y={98} r={15} />
        <Son />
      </>
    ) : (
      <>
        <Rect x={64} y={-180} width={184} height={316} rx={36} fill={EKRAN} stroke={KENAR} strokeWidth={2} />
        <Demet d={TEL.kilit} />
        <Circle cx={92} cy={102} r={16} fill={DOLGU} />
        <Path d="M130 125h52" stroke={KENAR} strokeWidth={3} strokeLinecap="round" />
        <Mik x={220} y={102} r={16} />
      </>
    )}
  </Tuval>
)

export const DenetimCizim = ({ en }: { en: number }) => (
  <Tuval en={en}>
    <G fill={DOLGU}>
      <Rect x={26} y={22} width={96} height={42} rx={21} />
      <Rect x={26} y={78} width={42} height={42} rx={21} />
      <Rect x={80} y={78} width={42} height={42} rx={21} />
      <Rect x={134} y={22} width={42} height={42} rx={21} />
      <Rect x={188} y={22} width={42} height={96} rx={21} />
      <Rect x={242} y={22} width={42} height={96} rx={21} />
    </G>
    <G fill={KENAR}>
      <Circle cx={47} cy={43} r={12} />
      <Rect x={66} y={39} width={38} height={7} rx={3.5} />
    </G>
    <Demet d={TEL.denetim} />
    <Mik x={155} y={99} r={21} />
  </Tuval>
)

/** Söylenen söz telefona akıyor. */
export const SozCizim = ({ en }: { en: number }) => (
  <Tuval en={en}>
    <Text x={24} y={84} fontFamily={BASLIK} fontSize={32} letterSpacing={-.6} fill={YAZI}>Misola</Text>
    <Rect x={204} y={8} width={74} height={132} rx={18} fill={EKRAN} stroke={KENAR} strokeWidth={2} />
    <Demet d={TEL.soz} />
    <Mik x={241} y={74} r={17} />
  </Tuval>
)
