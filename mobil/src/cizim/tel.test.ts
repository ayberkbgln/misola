import assert from 'node:assert/strict'
import { test } from 'node:test'
import { akan, gec, izKur, katman, telCiz, telSvg } from './tel.ts'

const duz = izKur(70, (t) => [160 * t, 20], (t) => 12 * Math.sin(t * Math.PI))

test('demet yolun iki ucunda incelir, ortada açılır', () => {
  const y: number[] = [], kalem = { moveTo: (_: number, b: number) => y.push(b), lineTo: (_: number, b: number) => y.push(b), quadTo: (_: number, _b: number, _c: number, d: number) => y.push(d) }
  telCiz(duz, { an: 1.3, n: 13, ince: 2 }, Array(5).fill(kalem))
  const sap = Math.max(...y.map((q) => Math.abs(q - 20)))
  assert.ok(sap > 4 && sap < 14, `sapma ${sap}`)
  assert.ok(y.every(Number.isFinite))
})

test('yarım demet yalnız istenen yeri çizer', () => {
  const x: number[] = [], kalem = { moveTo: (a: number) => x.push(a), lineTo: (a: number) => x.push(a), quadTo: (_: number, _b: number, c: number) => x.push(c) }
  telCiz(duz, { an: 0, n: 13, bas: .25, son: .5 }, Array(5).fill(kalem))
  assert.ok(Math.min(...x) >= 39 && Math.max(...x) <= 81)
  x.length = 0
  telCiz(duz, { an: 0, n: 13, son: .01 }, Array(5).fill(kalem))
  assert.equal(x.length, 0)
})

test('her demette bir ana tel, bir ikinci tel vardır', () => {
  for (const n of [7, 13, 22, 27, 36, 42]) {
    const k = Array.from({ length: n }, (_, i) => katman(i, n))
    assert.equal(k.filter((q) => q === 0).length, 1)
    assert.equal(k.filter((q) => q === 1).length, 1)
  }
})

test('SVG yolu sonlu sayılardan oluşur', () => {
  const d = telSvg(duz, { an: 2, n: 13 })
  assert.equal(d.length, 5)
  assert.ok(d.every((q) => q.startsWith('M') && !/NaN|Infinity/.test(q)))
})

test('ses baştan sona akar, eksik geçmiş sessiz sayılır', () => {
  const s = Array.from({ length: 40 }, (_, i) => i / 39), a = akan(s, 10, 1)
  assert.equal(a.length, 11)
  assert.equal(a[0], 1)
  assert.ok(a.every((q, i) => !i || q < a[i - 1]!))
  assert.deepEqual(akan([], 4, 1), [0, 0, 0, 0, 0])
  assert.equal(akan([1, 1], 10, 2).at(-1), 0)
  assert.equal(gec(0, 1, .5), .5)
})
