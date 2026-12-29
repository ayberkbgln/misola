import test from 'node:test'
import assert from 'node:assert/strict'
import { durumDogrula } from '../defter.ts'
import { ornekler } from './ortakB.ts'
const liste=ornekler('durum')
test(liste.length+' durum',()=>{
  for(const {ad,girdi:g,beklenen:b} of liste) {
    let gecerli=true
    try { durumDogrula(g.u) } catch { gecerli=false }
    assert.equal(gecerli,b.gecerli,ad)
  }
})
