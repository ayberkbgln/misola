const iki = (n: number) => String(Math.floor(n)).padStart(2, '0')

/** 2026-12-29T21:05:00+03:00 */
export function yerelTarih(ms: number): string {
  const d = new Date(ms), z = -d.getTimezoneOffset(), a = Math.abs(z)
  return `${d.getFullYear()}-${iki(d.getMonth() + 1)}-${iki(d.getDate())}T${iki(d.getHours())}:${iki(d.getMinutes())}:${iki(d.getSeconds())}${z < 0 ? '-' : '+'}${iki(a / 60)}:${iki(a % 60)}`
}
