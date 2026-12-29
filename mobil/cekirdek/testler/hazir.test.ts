import test from 'node:test'
import assert from 'node:assert/strict'
import { hazirOku, izler } from '../hazir.ts'
import { oku, model, veri, yonlu } from './ortakA.ts'
import type { Ornekler } from './ortakA.ts'

const r = oku<Ornekler<{ t: string }, { pay: number[], sira: string[], izler: number[] }>
  & { sinif: string[], adlar: Record<string,string> }>('hazir')
test('hazır ' + r.ornekler.length, yonlu, () => {
  const h = hazirOku(veri('konular')), y = model()
  assert.equal(h.var, true)
  assert.deepEqual(h.sira, r.sinif)
  for (const [a,k] of Object.entries(r.adlar)) assert.equal(h.kod(a), k, a)
  let fark = 0
  for (const { ad, girdi: { t }, beklenen: b } of r.ornekler) {
    const v = y.hazir(t)!
    assert.deepEqual(izler(t), b.izler, ad)
    assert.deepEqual(h.puan(v,t).map(a => a[0]), b.sira, ad)
    fark = Math.max(fark, ...h.pay(v,t).map((p,i) => Math.abs(p - b.pay[i]!)))
  }
  console.log('Hazır en büyük fark', fark)
  assert.ok(fark <= 1e-5)
})

test('bozuk model', () => {
  const b = veri('konular')
  b[100] = b[100]! ^ 1
  for (const a of [null, b, b.subarray(1)]) {
    const h = hazirOku(a)
    assert.equal(h.var, false)
    assert.deepEqual(h.puan(new Float32Array(384), 'süt'), [])
  }
})
