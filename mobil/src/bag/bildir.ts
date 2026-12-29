import type { Id } from '../../cekirdek/temel.ts'
import { cumle, type Soz } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { ayar } from './ayar.ts'
import { depo } from './depo.ts'

export interface Bildirim { yazi: string; no: number | null; sira: number; sonra?: () => void }

/** Ekranın altında bir an görünen sözler. `no` verilirse yanında "Geri al" durur; ondan sonra gelen söz onu örtmez, üstüne eklenir. */
export const bildirimler = depo<readonly Bildirim[]>([])

/** Dinleme ekranının o an gösterdiği not; sonucu orada göründüğü için ayrıca bildirilmez. */
export const izlenen: { id: Id | null } = { id: null }

let sira = 0
export const bildir = (yazi: string, no: number | null = null, sonra?: () => void) =>
  bildirimler.koy([...bildirimler.al().filter((b) => b.no), { yazi, no, sira: ++sira, sonra }].slice(-3))
export const bildirimiKaldir = (sira: number) => bildirimler.koy(bildirimler.al().filter((b) => b.sira !== sira))
export const bildirSoz = (k: Soz) => bildir(cumle(ayar.al().dil, k))

export function geriAl(b: Bildirim) {
  bildirimiKaldir(b.sira)
  const s = b.no && uygulama.al().m!.geriAl(b.no)
  if (!s) return
  bildirSoz(s === 'degismis' ? 'degismis' : 'geriAlindi')
  if (s !== 'degismis') b.sonra?.()
}
