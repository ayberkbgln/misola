import test from 'node:test'
import assert from 'node:assert/strict'
import { anlamKur, ayiriciOku } from '../parca.ts'
import { MisolaHata } from '../temel.ts'
import { ornekler, veri, model, yonlu } from './ortakA.ts'

const bas = performance.now()
const b = veri('parca')
const a = ayiriciOku(b)
const ms = performance.now() - bas
const liste = ornekler<{t: string}, unknown>('parca')
test('ayırıcı ' + liste.length, () => {
  console.log(a.adet, 'parça okuma ve dizin', ms, 'ms')
  assert.ok(ms < 1000)
  for (const { ad, girdi: {t}, beklenen } of liste)
    assert.deepEqual({ normal: a.normalles(t), ids: a.kodla(t), sorguIds: a.sorgu(t) }, beklenen, ad)
  const bozuk = new Uint8Array(b)
  bozuk[100] = bozuk[100]! ^ 1
  assert.throws(() => ayiriciOku(bozuk), MisolaHata)
  assert.throws(() => ayiriciOku(b.subarray(0,79)), MisolaHata)
})

const ornek = ornekler<{t: string}, {sorguIds: number[]}>('anlam')
test('yerel modele giden giriş ' + ornek.length, yonlu, async () => {
  const y = model(), d = new Map<string,Float32Array>()
  let i = 0, acik = 0, temiz = 0
  const gelen: number[][] = []
  const m = anlamKur({
    ayirici: a, yol: 'model',
    zaman: { sonra: () => () => {}, async nefes() {} },
    yerel: {
      async yukle() { acik++ }, async birak() { acik-- },
      async yon(ids) {
        gelen.push(ids)
        if (i === ornek.length) return [NaN]
        return [...y.hazir(ornek[i++]!.girdi.t)!]
      }
    },
    depo: { oku: k => d.get(k) ?? null, yaz: (k,v) => d.set(k,v), temizle(kalan) { temiz = kalan.size } }
  })
  const t = ornek.map(q => q.girdi.t)
  await Promise.all([m.isit(), m.bul(t[0]!), m.bul(t[0]!)])
  assert.equal(acik, 1)
  assert.equal(await m.tamamla(t, () => true), 0)
  assert.equal(await m.tamamla(t), t.length - 1)
  assert.equal(m.surum, t.length)
  assert.equal(temiz, t.length)
  assert.deepEqual(gelen, ornek.map(q => q.beklenen.sorguIds))
  await m.birak()
  assert.equal(acik, 0)
  for (const s of t) assert.deepEqual(m.hazir(s), y.hazir(s))
  assert.equal(await m.bul('hatalı model'), null)
  assert.equal(m.var, false)
})
