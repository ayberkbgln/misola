import { existsSync, readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { oz } from '../temel.ts'
import type { Yon } from '../temel.ts'

export function veri(ad: string) {
  return readFileSync(new URL('../../veri/' + ad + '.bin', import.meta.url))
}

export function oku<T>(ad: string): T {
  const r = JSON.parse(readFileSync(new URL('./referans/' + ad + '.json', import.meta.url), 'utf8'))
  assert.equal(r.surum, 1)
  return r
}

export type Ornekler<G, B> = { ornekler: { ad: string, girdi: G, beklenen: B }[] }

export function ornekler<G, B>(ad: string) {
  return oku<Ornekler<G, B>>(ad).ornekler
}

// Büyük olduğu için depoda yok. Yoksa bu dosyayı isteyen testler atlanır.
const YONLER = new URL('./referans/yonler.bin', import.meta.url)
export const yonlu = existsSync(YONLER) ? {} : { skip: 'referans/yonler.bin yok, önce arac/referans.py' }

let yonler: Map<string, Float32Array> | undefined
export function model(eksik: string[] = []): Yon {
  if (!yonler) {
    const b = readFileSync(YONLER)
    assert.equal(b.toString('ascii', 0, 4), 'MYON')
    assert.equal(b.readUInt32LE(4), 1)
    assert.equal(b.readUInt32LE(12), 384)
    assert.equal(b.length, 16 + 1552 * b.readUInt32LE(8))
    yonler = new Map()
    for (let i = 16; i < b.length; i += 1552)
      yonler.set(b.toString('hex', i, i + 16), new Float32Array(b.buffer, b.byteOffset + i + 16, 384))
  }
  const hazir = (t: string) => eksik.includes(t) ? null : yonler!.get(oz(t)) ?? null
  return { surum: 1, var: true, hazir, bul: async t => hazir(t), async birak() {} }
}
