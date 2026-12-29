import test from 'node:test'
import assert from 'node:assert/strict'
import { yerKur } from '../konu.ts'
import type { Ornek } from '../konu.ts'
import { hazirOku } from '../hazir.ts'
import type { Dil } from '../temel.ts'
import { oku, model, veri, yonlu } from './ortakA.ts'

type Karar = { konu: string | null, oner: string[] }
type Kisi = { kisi: string, dil: Dil, adlar: string[],
  adimlar: { metin: string, gercek: string, kelime: Karar, anlam: Karar }[] }

test('kişilerin notları', yonlu, () => {
  const hazir = hazirOku(veri('konular')), yon = model()
  let adet = 0
  for (const p of oku<{ kisiler: Kisi[] }>('sinav_konu').kisiler) {
    const notlar: Ornek[] = []
    const kelime = yerKur({ hazir, anlam: () => null, dil: () => 'tr' })
    // Üretici bu sınavda Yer'in varsayılan diliyle çalışıyor.
    const anlam = yerKur({ hazir, anlam: () => yon, dil: () => 'tr' })
    for (const q of p.adimlar) {
      const v = yon.hazir(q.metin)
      assert.ok(v)
      for (const [y,x,b] of [[kelime,null,q.kelime],[anlam,v,q.anlam]] as const) {
        y.kur({ surum: adet, adlar: p.adlar, notlar, acma: [], haric: {} })
        const r = y.yerlestir(q.metin,x)
        assert.deepEqual({ konu: r.konu, oner: r.oner ?? [] }, b, p.kisi + ' ' + q.metin)
      }
      adet++
      if (q.gercek !== '?') notlar.push({id: String(adet), metin: q.metin, konu: q.gercek})
    }
  }
  assert.equal(adet,770)
  console.log(adet,'not, kelime ve anlam kararları')
})
