export const ZEMIN = '#08090D', YAZI = '#ECEEF3', IKINCI = '#AEB4BF', SOLUK = '#9AA1AE', CIZGI = '#2A2E37'
export const BELIRSIZ = '#A9C8FF', UC = '#E4F5FF', KUSKU = '#F0C98A', KART = '#12151C', GRI = '#A9AFBA'

/** Konu renginin koyu zeminde yazıya yeten açığı. */
export const acik = (h: string) => karis(h, '#FFFFFF', .42)

const on = (h: string, i: number) => {
  'worklet'
  return parseInt(h.slice(1 + i * 2, 3 + i * 2), 16)
}

export function karis(a: string, b: string, t: number): string {
  'worklet'
  let s = '#'
  for (let i = 0; i < 3; i++) s += Math.round(on(a, i) + (on(b, i) - on(a, i)) * t).toString(16).padStart(2, '0')
  return s
}

export function saydam(h: string, o: number): string {
  'worklet'
  return `rgba(${on(h, 0)},${on(h, 1)},${on(h, 2)},${o})`
}
