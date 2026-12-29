import test from 'node:test'
import assert from 'node:assert/strict'
import { govde, dosyaAdi } from '../defter.ts'
import { ornekler } from './ortakB.ts'
const liste=ornekler('govde')
test(liste.length+' govde',()=>{
  for(const {ad,girdi:g,beklenen:b} of liste) {
    assert.deepEqual({govde:govde(g.not),dosyaAdi:dosyaAdi(g.not)},b,ad)
  }
})
