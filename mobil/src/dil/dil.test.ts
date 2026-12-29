import assert from 'node:assert/strict'
import { test } from 'node:test'
import { DILLER, cumle, ek, gunAdi, saatAdi, yerine } from './index.ts'

test('beş dilde aynı cümleler, aynı boşluklar', () => {
  const bosluk = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join()
  for (const d of Object.values(DILLER)) {
    assert.deepEqual(Object.keys(d).sort(), Object.keys(DILLER.tr).sort())
    for (const k of Object.keys(d) as (keyof typeof d)[]) {
      assert.equal(bosluk(d[k]), bosluk(DILLER.tr[k]), k)
      assert.ok(!/[—–!]/.test(d[k]), k)
    }
  }
})

test('Türkçe ek', () => {
  assert.deepEqual(['Bahçe', 'Yeni ev', 'Araba', 'Kısa film', 'Sözcü', 'Yol', 'Plan 9'].map(ek), ['Bahçe’ye', 'Yeni ev’e', 'Araba’ya', 'Kısa film’e', 'Sözcü’ye', 'Yol’a', 'Plan 9 konusuna'])
  assert.equal(yerine('tr', 'eklendi', 'Bahçe'), 'Bahçe’ye eklendi')
  assert.equal(yerine('tr', 'tasindi', 'Araba'), 'Araba’ya taşındı')
  assert.equal(yerine('de', 'eklendi', 'Garten'), 'Zu Garten hinzugefügt')
})

test('gün ve saat', () => {
  const b = '2026-12-29T21:00:00+03:00'
  assert.equal(gunAdi('tr', b, b), 'Bugün')
  assert.equal(gunAdi('en', '2026-12-28T23:59:00+03:00', b), 'Yesterday')
  assert.equal(gunAdi('tr', '2026-03-05T10:00:00+03:00', b), '5 Mart')
  assert.equal(gunAdi('en', '2025-03-05T10:00:00+03:00', b), 'March 5, 2025')
  assert.equal(gunAdi('de', '2025-03-05T10:00:00+03:00', b), '5. März 2025')
  assert.equal(gunAdi('es', '2025-03-05T10:00:00+03:00', b), '5 de marzo de 2025')
  assert.equal(saatAdi('tr', b), '21.00')
  assert.equal(cumle('fr', 'sayi', { n: 3 }), '3 notes')
})
