import { getRandomBytes } from 'expo-crypto'
import type { Kimlik, Saat, Zamanlayici } from '../../cekirdek/temel.ts'
import { yerelTarih } from './tarih.ts'

export const saat: Saat = { simdi: () => Date.now(), tekduze: () => performance.now(), tarih: yerelTarih }

export const kimlik: Kimlik = { hex: (n) => Array.from(getRandomBytes(n), (b) => b.toString(16).padStart(2, '0')).join('') }

export const zaman: Zamanlayici = {
  sonra(ms, f) {
    const t = setTimeout(f, ms)
    return () => clearTimeout(t)
  },
  nefes: () => new Promise((r) => setTimeout(r, 0)),
}
