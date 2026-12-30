import { Canvas, Picture, Skia, PaintStyle, StrokeCap, StrokeJoin, TileMode, createPicture } from '@shopify/react-native-skia'
import { useEffect } from 'react'
import { type StyleProp, type ViewStyle } from 'react-native'
import { useDerivedValue, useFrameCallback, useReducedMotion, useSharedValue, type SharedValue } from 'react-native-reanimated'
import { UC, saydam } from '../cizim/renk.ts'
import { KATMAN, KOYU, akan, telCiz, type Iz } from '../cizim/tel.ts'

const CIZGI = PaintStyle.Stroke, YUVARLAK = StrokeCap.Round, KOSE = StrokeJoin.Round, KENET = TileMode.Clamp

/** Son gürlükler, saniyede 31,25 ölçüm. `say` her yeni ölçümde artar. */
export interface Seviye {
  son: number[]
  say: number
}

export interface TelProps {
  en: number
  boy: number
  iz: Iz
  n: number
  renk: string | SharedValue<string>
  /** Telin doğduğu uç. Verilmezse telin kendi rengi. */
  sicak?: boolean
  /** Verilirse renk bu noktadan çevreye açılır: x, y, yarıçap. */
  odak?: readonly [number, number, number]
  seviye?: SharedValue<Seviye>
  gecikme?: number
  bas?: SharedValue<number>
  son?: SharedValue<number>
  o?: SharedValue<number>
  opak?: number
  isik?: readonly [number, number, number]
  tur?: number
  hiz?: number
  ince?: number
  kalin?: number
  hale?: number
  /** Zamanın akışı: 1 konuşurken, .35 beklerken. */
  akis?: number
  /** İki kare arası en az süre, ms. */
  kare?: number
  /** Ekran görünmüyorken durur. */
  dur?: boolean
  style?: StyleProp<ViewStyle>
}

export function Tel({ en, boy, iz, n, renk, sicak, odak, seviye, gecikme = 2, bas, son, o, opak = 1, isik, tur, hiz, ince, kalin = 1.8, hale = 1, akis = 1, kare = 15, dur, style }: TelProps) {
  const an = useSharedValue(2), eski = useSharedValue(0), say = useSharedValue(-1), gelis = useSharedValue(0), sakin = useReducedMotion()
  const { setActive } = useFrameCallback((f) => {
    const s = seviye?.get().say ?? 0, gecen = f.timestamp - eski.get()
    if (s !== say.get()) {
      say.set(s)
      gelis.set(f.timestamp)
    }
    if (gecen < kare) return
    an.set(an.get() + Math.min(.1, gecen / 1000) * akis)
    eski.set(f.timestamp)
  }, false)
  useEffect(() => setActive(!sakin && !dur), [setActive, sakin, dur, seviye, kare, akis])

  const resim = useDerivedValue(() => {
    const A = iz.x.length - 1, b = bas?.get() ?? 0, s = son?.get() ?? 1, op = (o?.get() ?? 1) * opak, r = typeof renk === 'string' ? renk : renk.get(), t = an.get()
    const ses = seviye ? akan(seviye.get().son, A, gecikme, (eski.get() - gelis.get()) / 1000) : null
    return createPicture((c) => {
      if (op <= .003) return
      const p = Skia.Paint()
      p.setAntiAlias(true)
      if (isik) {
        const g = ses ? .45 + .55 * (ses[0] ?? 0) : .6
        p.setShader(Skia.Shader.MakeRadialGradient(Skia.Point(isik[0], isik[1]), isik[2], [Skia.Color(saydam(r, .4 * op * g)), Skia.Color(saydam(r, 0))], null, KENET))
        c.drawRect(Skia.XYWHRect(isik[0] - isik[2], isik[1] - isik[2], isik[2] * 2, isik[2] * 2), p)
      }
      // İç fonksiyon yazılmaz: React derleyicisi onu dışarı taşır, çizim iş parçacığı çağıramaz ve uygulama kapanır.
      const k: ReturnType<typeof Skia.PathBuilder.Make>[] = []
      for (let i = 0; i < KATMAN; i++) k.push(Skia.PathBuilder.Make())
      telCiz(iz, { an: t, n, bas: b, son: s, tur, hiz, ince, ses }, k)
      const renkler = [Skia.Color(sicak ? UC : r), Skia.Color(r), Skia.Color(r)], yer = [0, .45, 1]
      const i0 = Math.round(b * A), i1 = Math.round(s * A)
      p.setShader(odak
        ? Skia.Shader.MakeRadialGradient(Skia.Point(odak[0], odak[1]), odak[2], renkler, yer, KENET)
        : Skia.Shader.MakeLinearGradient(Skia.Point(iz.x[i0]!, iz.y[i0]!), Skia.Point(iz.x[i1]!, iz.y[i1]!), renkler, yer, KENET))
      p.setStyle(CIZGI)
      p.setStrokeCap(YUVARLAK)
      p.setStrokeJoin(KOSE)
      for (let i = KATMAN - 1; i >= 0; i--) {
        const y = k[i]!.detach()
        if (i < 2 && hale) {
          for (const [w, a] of [[12, .07], [5, .12]] as const) {
            p.setStrokeWidth(w)
            p.setAlphaf(a * hale * op)
            c.drawPath(y, p)
          }
        }
        p.setStrokeWidth(i < 2 ? kalin : .95)
        p.setAlphaf(KOYU[i]! * op)
        c.drawPath(y, p)
      }
    }, { width: en, height: boy })
  })

  return (
    <Canvas style={[{ width: en, height: boy }, style]} pointerEvents="none" accessible={false}>
      <Picture picture={resim} />
    </Canvas>
  )
}
