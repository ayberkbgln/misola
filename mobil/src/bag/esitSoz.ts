import type { Dil } from '../../cekirdek/temel.ts'
import { gunAdi, saatAdi, sayiAdi, type Soz } from '../dil/index.ts'
import type { Durum } from './esit.ts'
import type { Cumle } from './kanca.ts'
import { yerelTarih } from './tarih.ts'

export const SORUN: Partial<Record<Durum['hal'], Soz>> = { yok: 'esitYok', giris: 'esitGiris', dolu: 'esitDolu', bekle: 'esitBekle', anahtar: 'esitAnahtar', kasa: 'esitKasa', iki: 'esitIki', bozuk: 'esitBozuk' }

export function esitSoz(d: Durum, t: Cumle, dil: Dil): string {
  if (d.mesgul && d.hal !== 'giris') return t('esitleniyor')
  const s = d.hal === 'bekle' && !d.bekle ? undefined : SORUN[d.hal]      // bağlandı, ilk tur daha başlamadı
  if (s) return t(s)
  if (d.bekleyen) return t('esitSirada', { n: sayiAdi(dil, d.bekleyen) })
  if (!d.son) return t('esitleniyor')
  const an = yerelTarih(d.son), gun = gunAdi(dil, an, yerelTarih(Date.now()))
  return t('esitlendi', { an: gun === t('bugun') ? saatAdi(dil, an) : gun })
}
