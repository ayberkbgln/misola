import test from 'node:test'
import assert from 'node:assert/strict'
import { defterAc } from '../defter.ts'
import type { Durum } from '../defter.ts'
import { kimlik, ornekler, saatKur, vtKur } from './ortakB.ts'

function uygula(l:Durum[]) {
  const vt=vtKur(),yerel=vtKur()
  try {
    const d=defterAc({vt,yerel,saat:saatKur(),kimlik})
    const degisen=l.map(u=>d.birles(u))
    const son=vt.hepsi<{id:string}>('select id from nt order by id').map(r=>d.durum(r.id))
    return {degisen,son,sira:d.siradakiler().map(r=>r.id),konular:d.konular().map(k=>[k.ad,k.sayi,k.renk])}
  } finally { vt.kapat(); yerel.kapat() }
}
// Silinen notun yazısını biri temizlemiş, öteki daha temizlememiş olabilir; ekranda ikisi de yok.
const yalin=(l:Durum[])=>l.map(n=>n.sil?{id:n.id,sil:1,sg:n.sg,yv:n.yv,yz:n.yz}:n)
const liste=ornekler('birles')
for(const ters of [false,true]) test(liste.length+(ters?' farklı sıralar':' Python karşılaştırması'),()=>{
  const hatalar:string[]=[]
  for(const {ad,girdi:{gelenler:g},beklenen:b} of liste) {
    try {
      const a=uygula(g)
      if(!ters) assert.deepEqual(a,b)
      else {
        const l:Durum[]=g
        for(const s of [[...l].reverse(),[...l].sort((a,b)=>a.mz-b.mz),
          [...l].sort((a,b)=>b.mz-a.mz),[...l.slice(1),l[0]!]]) {
          const q=uygula(s)
          assert.deepEqual(yalin(q.son),yalin(a.son))
          assert.ok(!q.son.some(n=>!n.sil&&n.metin==='Silindi'))
          assert.deepEqual(q.konular,a.konular)
        }
      }
    } catch(e) { hatalar.push(ad+' '+String(e).slice(0,200)) }
  }
  assert.deepEqual(hatalar,[],hatalar.join('\n'))
})
