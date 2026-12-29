import test from 'node:test'
import assert from 'node:assert/strict'
import { algilayiciKur } from '../ses.ts'
import { sahte } from './ortakB.ts'

test('Eşikler, 200 ms, 1,6 saniye, 6 saniye ve 5 dakika',()=>{
  const a=algilayiciKur()
  assert.equal(a.ver(512,.49),null)
  a.ver(512,.5)
  a.ver(2688,.35)
  assert.equal(a.durum().sozlu,3200)
  assert.equal(a.ver(25599,.349),null)
  assert.equal(a.ver(1,0),'sessizlik')
  a.sifirla()
  a.ver(3199,.9)
  assert.equal(a.ver(96000-3200,0),null)
  assert.equal(a.ver(1,0),'bos')
  a.sifirla()
  assert.equal(a.ver(4800000-1,.7),null)
  assert.equal(a.ver(1,.7),'sinir')
})
for(const neden of ['kesinti','arama','arka_plan','kilit','sessizlik','elle','kapat'] as const)
  test(neden+' ve çift bitirme',async()=>{
    const t=sahte(),k=t.kayit
    await k.basla()
    t.besle()
    if(neden==='sessizlik') {
      t.besle(50,0)
      await new Promise<void>(r=>setImmediate(r))
    } else if(neden==='arka_plan') await k.arkaPlan(neden)
    else if(neden==='kapat') await k.kapat()
    else t.s.kesildi(neden)
    await Promise.all([k.bitir(),k.bitir()])
    await k.kapat()
    assert.equal(t.s.kapanan,1)
    assert.equal(t.defter.notlar().length,1)
    assert.equal(t.olay.filter(e=>e.tur==='bitti').length,1)
    t.kapat()
  })
