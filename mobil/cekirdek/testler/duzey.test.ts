import test from 'node:test'
import assert from 'node:assert/strict'
import { duzey, yorum } from '../ses.ts'
import { ornekler } from './ortakB.ts'
const liste = ornekler('duzey')
test(liste.length+' düzey ve yorum', () => {
  for(const {ad,girdi:g,beklenen:b} of liste) {
    const [s,o] = g.olcumler ? duzey(g.olcumler) : [g.soz,g.oda]
    assert.deepEqual(g.olcumler ? {soz:s,oda:o,yorum:yorum(s,o)} : {yorum:yorum(s,o)}, b, ad)
  }
})
