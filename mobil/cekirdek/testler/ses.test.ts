import test from 'node:test'
import assert from 'node:assert/strict'
import { db, gurluk, dalga, ornekleyiciKur, wavOku } from '../ses.ts'
import { ornekler } from './ortakB.ts'

const ses = ornekler('ses')
test(ses.length+' ses', () => {
  for (const {ad,girdi,beklenen:b} of ses) {
    const x = Buffer.from(girdi.pcm,'base64')
    const p = new Int16Array(x.buffer,x.byteOffset,x.length/2)
    assert.ok(Math.abs(db(p)-b.db)<1e-11, ad+' '+db(p)+' '+b.db)
    assert.ok(Math.abs(gurluk(p)-b.gurluk)<1e-12,ad)
    assert.deepEqual(dalga(p),b.dalga,ad)
  }
})
test('Kesirli konum, kanal ve filtre blok sınırında korunur', () => {
  for (const hz of [16000,44100,48000]) {
    const p = Int16Array.from({length:hz*2},(_,i)=>20000*Math.sin(Math.floor(i/2)*2*Math.PI*12000/hz))
    const a = ornekleyiciKur(hz,2), b = ornekleyiciKur(hz,2)
    const tek = [...a.ver(p),...a.bitir()]
    const cok:number[] = []
    for(let i=0;i<p.length;i+=513) cok.push(...b.ver(p.subarray(i,i+513)))
    assert.deepEqual([...cok,...b.bitir()],tek)
    assert.equal(tek.length,16000)
    if(hz>16000) assert.ok(db(Int16Array.from(tek.slice(100,-100))) < -55)
  }
  assert.throws(()=>wavOku(new Uint8Array(44),44))
})
