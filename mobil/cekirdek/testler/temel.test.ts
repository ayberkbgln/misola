import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { kat, iz, temiz_ad, ozellik, utf8, crc32, sha256, oz, ozet, karsilastir } from '../temel.ts'
import { ornekler } from './ortakA.ts'

const liste = ornekler<{ t: string, en: number }, unknown>('temel')
test('temel ' + liste.length, () => {
  for (const { ad, girdi: { t, en }, beklenen } of liste) {
    const [h, konum] = iz(t)
    assert.deepEqual({ kat: kat(t), iz: h, konum, temizAd: temiz_ad(t, en),
      ozellik: ozellik(t), oz: oz(t), ozet: ozet(t), crc32: crc32(utf8(t)) }, beklenen, ad)
    assert.equal(sha256(utf8(t)), createHash('sha256').update(t).digest('hex'))
  }
  assert.ok(karsilastir('😀', '\uffff') > 0)
})
