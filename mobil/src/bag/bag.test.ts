import assert from 'node:assert/strict'
import { test } from 'node:test'
import { cozumden } from './cozum.ts'
import { eskiyenler } from './eskit.ts'
import { yerelTarih } from './tarih.ts'

test('eskiyen sesler', () => {
  const an = 1e12, gun = 864e5, L = [
    { id: 'yeni', boy: 60e6, an: an - 60e3 },
    { id: 'dun', boy: 60e6, an: an - gun },
    { id: 'korunan', boy: 60e6, an: an - 90 * gun },
    { id: 'eski', boy: 1, an: an - 31 * gun },
  ]
  assert.deepEqual(eskiyenler(L, new Set(['korunan']), an, 30, 100), ['dun', 'eski'])
  assert.deepEqual(eskiyenler(L, new Set(), an, 30, 1000), ['eski', 'korunan'])
  assert.deepEqual(eskiyenler(L, new Set(), an, 0, 1000), ['dun', 'eski', 'korunan'])   // son bir saat durur
})

test('yerel tarih', () => {
  const t = yerelTarih(1790000000000)
  assert.match(t, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$/)
  assert.equal(Date.parse(t), 1790000000000)
})

test('çözüm', () => {
  const c = cozumden({ segments: [
    { text: ' Limon ağacını', t0: 0, t1: 120, noSpeechProb: .01, avgLogprob: -.2, tokens: [{ text: ' Limon', p: .9, plog: -.1 }] },
    { text: ' öne al.', t0: 120, t1: 200, avgLogprob: NaN },
  ] }, 'tr')
  assert.equal(c.metin, 'Limon ağacını öne al.')
  assert.deepEqual(c.bolumler[0], { metin: 'Limon ağacını', basMs: 0, sonMs: 1200, avgLogprob: -.2, noSpeechProb: .01, tokenler: [{ metin: ' Limon', p: .9, plog: -.1 }] })
  assert.equal(c.bolumler[1]!.avgLogprob, null)
})
