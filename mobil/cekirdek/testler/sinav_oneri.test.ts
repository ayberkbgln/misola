import test from 'node:test'
import assert from 'node:assert/strict'
import { yerKur } from '../konu.ts'
import { hazirOku } from '../hazir.ts'
import type { Dil } from '../temel.ts'
import { oku, model, veri, yonlu } from './ortakA.ts'

type Hal = { ad: string, dil: Dil, adlar: string[], ornekler: [string,string][],
  sonuclar: { metin: string, konu: string | null, oner: string[] }[] }

test('öneriler', yonlu, () => {
  const hazir = hazirOku(veri('konular')), anlam = model()
  let adet = 0
  for (const h of oku<{ haller: Hal[] }>('sinav_oneri').haller) {
    const y = yerKur({ hazir, anlam: () => anlam, dil: () => h.dil })
    const notlar = h.ornekler.map(([konu,metin],i) => ({ id: String(i), konu, metin }))
    y.kur({ surum: 1, adlar: h.adlar, notlar, acma: [], haric: {} })
    for (const {metin,konu,oner} of h.sonuclar) {
      const v = anlam.hazir(metin)
      assert.ok(v)
      const r = y.yerlestir(metin,v)
      assert.deepEqual({ konu: r.konu, oner: r.oner ?? [] }, { konu, oner }, h.ad + ' ' + metin)
      adet++
    }
  }
  assert.equal(adet,2992)
  console.log(adet,'karar')
})
