import type { Cozum } from '../../cekirdek/yazi.ts'
import type { Dil } from '../../cekirdek/temel.ts'

/** whisper.rn sonucunun kullandığımız kısmı. t0 ve t1 onar milisaniye. */
export interface HamSonuc {
  segments: readonly {
    text: string
    t0: number
    t1: number
    noSpeechProb?: number
    avgLogprob?: number
    tokens?: readonly { text: string; p: number; plog: number }[]
  }[]
}

const sayi = (x: number | undefined) => (x !== undefined && Number.isFinite(x) ? x : null)

export function cozumden(r: HamSonuc, dil: Dil): Cozum {
  return {
    dil,
    metin: r.segments.map((s) => s.text).join('').replace(/\s+/g, ' ').trim(),
    bolumler: r.segments.map((s) => ({
      metin: s.text.trim(),
      basMs: s.t0 * 10,
      sonMs: s.t1 * 10,
      avgLogprob: sayi(s.avgLogprob),
      noSpeechProb: sayi(s.noSpeechProb),
      tokenler: (s.tokens ?? []).map((t) => ({ metin: t.text, p: sayi(t.p), plog: sayi(t.plog) })),
    })),
  }
}
