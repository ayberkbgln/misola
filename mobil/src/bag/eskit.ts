export interface SesBilgi {
  id: string
  boy: number
  an: number
}

/** Silinecek sesler. Windows'taki sesleri_eskit ile aynı: korunan ve son bir saatte alınan silinmez, sınırı aşınca en eskisi gider. */
export function eskiyenler(L: readonly SesBilgi[], koru: ReadonlySet<string>, simdi: number, gun: number, mb: number): string[] {
  const saat = simdi - 36e5, sinir = Math.min(saat, simdi - gun * 864e5), git: string[] = []
  let top = 0
  for (const q of [...L].sort((a, b) => b.an - a.an)) {
    if (koru.has(q.id)) continue
    top += q.boy
    if (q.an < sinir || (top > mb * 1e6 && q.an < saat)) git.push(q.id)
  }
  return git
}
