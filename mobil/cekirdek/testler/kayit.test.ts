import test from 'node:test'
import assert from 'node:assert/strict'
import { cozum, sahte, wav } from './ortakB.ts'
import { ANLAMADIM } from '../defter.ts'
import type { Cozum } from '../yazi.ts'
const tur=()=>new Promise<void>(r=>setImmediate(r))

test('Geç gelen Whisper yeni mikrofonu kapatmaz',async()=>{
  const t=sahte(),k=t.kayit
  let ver!:(c:Cozum)=>void
  t.s.bekle=new Promise(r=>{ver=r})
  const a=await k.basla()
  t.besle()
  await k.bitir()
  await tur()
  const b=await k.basla()
  t.besle()
  t.s.bekle=null
  ver(cozum('Elma al'))
  await tur()
  assert.equal(k.durum().id,b)
  assert.equal(t.defter.not(a)?.metin,'Elma al')
  await k.kapat()
  assert.equal(t.defter.not(b)?.metin,'Boru al')
  t.kapat()
})
test('Boş kayıt, izin reddi ve vazgeçme',async()=>{
  const t=sahte(),k=t.kayit
  t.s.izin=false
  await assert.rejects(k.basla(),{kod:'izin'})
  t.s.izin=true
  await k.basla()
  t.besle(188,0)
  await tur()
  assert.ok(t.olay.some(e=>e.tur==='bos' && e.neden==='bos'))
  await k.basla()
  t.besle()
  await k.vazgec()
  await k.kurtar()
  assert.equal(t.defter.notlar().length,0)
  t.kapat()
})
test('Tahmin yerel, anlaşılmayan ses korunur',async()=>{
  const t=sahte(),k=t.kayit
  t.ayar.sesSakla='hemen'
  t.s.iyi=false
  const id=await k.basla()
  t.besle()
  await k.kapat()
  const n=t.defter.not(id)!
  assert.equal(n.metin,ANLAMADIM)
  assert.ok(n.neden?.tur==='anlasilmadi' && n.neden.tahmin==='Boru al')
  assert.ok(await k.sesYolu(id))
  assert.ok(!JSON.stringify(t.vt.hepsi('select * from nt')).includes('Boru al'))
  assert.ok(t.defter.korunacakSesler().has(id))
  t.kapat()
})
for(const disk of [true,false]) test((disk?'Dosya':'SQLite')+' hatası, yeniden deneme',async()=>{
  const t=sahte(),k=t.kayit
  const id=await k.basla()
  t.besle()
  t.s.hata=disk
  if(!disk) t.vt.calistir("create trigger dolu before insert on nt begin select raise(abort,'dolu');end")
  await k.bitir()
  await tur()
  assert.ok(t.olay.some(e=>e.tur==='hata' && e.sesKorundu))
  assert.ok(t.dosya.has(t.s.yol))
  if(!disk) t.vt.calistir('drop trigger dolu')
  t.s.hata=false
  await k.tekrar(id)
  assert.equal(t.defter.notlar().length,1)
  assert.equal(t.s.coz,1)
  t.kapat()
})
test('18 saniye sonrası durakta kalıcı bölüm',async()=>{
  const t=sahte(),k=t.kayit
  const id=await k.basla()
  t.besle(570)
  t.besle(20,0)
  await tur()
  const i=JSON.parse(t.yerel.tek<{veri:string}>('select veri from kayit_is')!.veri)
  assert.equal(i.tamamlananOrnek,570*512)
  assert.equal(i.cozumler[0].metin,'Boru al')
  t.besle()
  await k.kapat()
  assert.equal(t.s.coz,2)
  assert.equal(t.defter.not(id)?.metin,'Boru al Boru al')
  t.kapat()
})

for(const once of [true,false]) test('Bölümlerden biri yankıysa '+(once?'ilki':'ikincisi')+' nota girmez',async()=>{
  const t=sahte(),k=t.kayit,coz=t.whisper.coz
  let n=0
  t.whisper.coz=(p,a)=>++n===(once?1:2) ? {sonuc:Promise.resolve(cozum('Misola. Misola, bi not al.')),dur(){}} : coz(p,a)
  const id=await k.basla()
  t.besle(570)
  t.besle(20,0)
  await tur()
  t.besle()
  await k.kapat()
  assert.equal(n,2)
  assert.equal(t.defter.not(id)?.metin,'Boru al')
  t.kapat()
})

test('Mikrofon bildirimi gelmeden arka plana geçiş, uzunluğu yazılmamış WAV',async()=>{
  const t=sahte()
  const id=await t.kayit.basla()
  const b=wav(new Int16Array(8000).fill(2000))
  b.writeUInt32LE(0,40)
  t.dosya.set(t.s.yol,b)
  await t.kayit.arkaPlan('arka_plan')
  await t.kayit.kapat()
  assert.equal(t.defter.not(id)?.metin,'Boru al')
  t.kapat()
})
test('Kesinleşen bölüm açılışta tekrar çözülmez',async()=>{
  const t=sahte()
  const id=await t.kayit.basla()
  t.besle(570)
  t.besle(20,0)
  await tur()
  assert.equal(t.s.coz,1)
  t.besle(10)
  await tur()
  const b=sahte()
  b.dosya.set(t.s.yol,t.dosya.get(t.s.yol)!)
  const r=t.yerel.tek<{veri:string}>('select veri from kayit_is')!
  b.yerel.calistir('insert into kayit_is values(?,?)',id,r.veri)
  assert.equal(await b.kayit.kurtar(),1)
  assert.equal(b.s.coz,1)
  assert.equal(b.defter.not(id)?.metin,'Boru al Boru al')
  t.kapat()
  b.kapat()
})

test('İki bölümden uzun olan anlaşılmadıysa ses saklanır',async()=>{
  const t=sahte()
  t.s.iyi=false
  t.ayar.sesSakla='hemen'
  const id=await t.kayit.basla()
  t.besle(570)
  t.besle(20,0)
  await tur()
  t.s.iyi=true
  t.besle(10)
  await t.kayit.kapat()
  assert.equal(t.defter.not(id)?.metin,ANLAMADIM)
  assert.ok(await t.kayit.sesYolu(id))
  t.kapat()
})
test('Yarım kalan kayıt işlenirken yeni kayıt başlar',async()=>{
  const t=sahte(),eski='e'.repeat(20)
  t.dosya.set(eski+'.wav',wav(new Int16Array(16000).fill(3000)))
  let ver=(_:Cozum)=>{}
  t.s.bekle=new Promise(r=>{ver=r})
  const kurtarma=t.kayit.kurtar()
  while(!t.s.coz) await new Promise(r=>setImmediate(r))
  const id=await t.kayit.basla()
  t.besle()
  await t.kayit.bitir()
  assert.equal(await Promise.race([kurtarma,'sürüyor']),'sürüyor')
  ver(cozum('Eski kayıt'))
  t.s.bekle=null
  assert.equal(await kurtarma,1)
  await t.kayit.kapat()
  assert.equal(t.defter.not(eski)?.kaynak,'kurtarıldı')
  assert.equal(t.defter.not(id)?.kaynak,'ses')
  assert.equal(t.defter.notlar().length,2)
  assert.equal(t.yerel.hepsi('select * from kayit_is').length,0)
  t.kapat()
})
test('Kurtarma süren kaydı yarım kalmış sanmaz',async()=>{
  const t=sahte()
  const kurtarma=t.kayit.onPlan()
  const id=await t.kayit.basla()
  await kurtarma
  assert.equal(t.kayit.durum().asama,'dinliyor')
  t.besle()
  await t.kayit.bitir()
  await t.kayit.kapat()
  assert.equal(t.defter.not(id)?.kaynak,'ses')
  assert.equal(t.olay.filter(e=>e.tur==='bitti').length,1)
  assert.equal(t.olay.some(e=>e.tur==='bos'||e.tur==='hata'),false)
  t.kapat()
})

test('Model hatası sessizliği engellemez, ertelenen kurtarma son işi de dener',async()=>{
  const t=sahte(),k=t.kayit,coz=t.whisper.coz
  t.whisper.coz=()=>({sonuc:Promise.reject(Error('model')),dur(){}})
  const id=await k.basla()
  t.besle(570)
  t.besle(20,0)
  await tur()
  assert.equal(k.durum().asama,'dinliyor')
  assert.ok(!t.olay.some(e=>e.tur==='hata'))
  t.whisper.coz=coz
  await k.kurtar()
  t.besle(31,0)
  await tur()
  assert.equal(t.s.kapanan,1)
  const hata=t.olay.find(e=>e.tur==='hata')
  assert.ok(hata?.id===id && hata.sesKorundu)
  assert.equal(t.defter.not(id)?.kaynak,'kurtarıldı')
  assert.equal(t.olay.filter(e=>e.tur==='bitti').length,1)
  t.kapat()
})

for(const n of [3199,3200]) test('Son ses bloğu, '+n+' örnek',async()=>{
  const t=sahte(),k=t.kayit
  const id=await k.basla()
  let son=new Int16Array(512)
  t.vad.ver=async p=>{son=p.slice();return 1}
  t.besle(n/512)
  await k.kapat()
  assert.equal(son[n%512-1],3000)
  assert.ok(son.subarray(n%512).every(x=>!x))
  assert.equal(!!t.defter.not(id),n===3200)
  t.kapat()
})

test('Kurtarma eski data uzunluğunu aşan son bloğu okur',async()=>{
  const t=sahte(), b=wav(new Int16Array(3200).fill(3000))
  b.writeUInt32LE(64,40)
  t.dosya.set('e'.repeat(20)+'.wav',Buffer.concat([b,Buffer.of(1)]))
  assert.equal(await t.kayit.kurtar(),1)
  assert.equal(t.defter.notlar().length,1)
  t.kapat()
})

for(const kapat of [false,true]) test('İzin sırasında '+(kapat?'kapanış':'arka plan'),async()=>{
  const t=sahte(),k=t.kayit
  let izin!:(v:boolean)=>void
  t.mikrofon.izin=()=>new Promise(r=>{izin=r})
  const basla=k.basla()
  await tur()
  const bitir=kapat?k.kapat():k.arkaPlan('arka_plan')
  izin(true)
  await assert.rejects(basla,{kod:'iptal'})
  await bitir
  assert.equal(t.s.yol,'')
  assert.equal(t.yerel.hepsi('select * from kayit_is').length,0)
  assert.ok(!t.olay.some(e=>e.tur==='hata'))
  t.kapat()
})

test('Kesinti sırasında vazgeçme kazanır',async()=>{
  const t=sahte(),k=t.kayit
  let devam!:()=>void
  t.mikrofon.bitir=()=>new Promise(r=>{devam=r})
  const id=await k.basla()
  t.besle()
  t.s.kesildi('kesinti')
  await tur()
  const iptal=k.vazgec()
  devam()
  assert.equal(await iptal,true)
  await k.kurtar()
  assert.equal(t.defter.not(id),null)
  assert.equal(t.dosya.size,0)
  t.kapat()
})

test('Çözüm sürerken ve sırada vazgeçme, geç gelen sonuç',async()=>{
  const t=sahte(),k=t.kayit
  let ver!:(c:Cozum)=>void
  t.s.bekle=new Promise(r=>{ver=r})
  const a=await k.basla()
  t.besle(960)
  await k.bitir()
  await tur()
  const b=await k.basla()
  t.besle()
  await k.bitir()
  assert.equal(await k.vazgec(),true)
  assert.equal(await k.vazgec(a),true)
  ver(cozum())
  await k.kapat()
  assert.equal(t.s.coz,1)
  assert.equal(t.defter.notlar().length,0)
  assert.equal(t.dosya.size,0)
  for(const id of [a,b]) assert.ok(t.olay.some(e=>e.tur==='bos' && e.id===id && e.neden==='vazgecti'))
  t.kapat()
})

test('Temizlik başarısız olsa da yazılmış not biter, vazgeçme etkisizdir',async()=>{
  const t=sahte(),k=t.kayit,sil=t.depo.sil
  t.depo.sil=async()=>{throw Error('disk')}
  const id=await k.basla()
  t.besle()
  await k.bitir()
  await tur()
  assert.equal(await k.vazgec(id),false)
  assert.equal(t.yerel.hepsi('select * from kayit_is').length,1)
  assert.equal(t.olay.filter(e=>e.tur==='bitti').length,1)
  t.depo.sil=sil
  await k.kurtar()
  assert.equal(t.yerel.hepsi('select * from kayit_is').length,0)
  assert.equal(t.olay.filter(e=>e.tur==='bitti'||e.tur==='hata').length,1)
  assert.equal(t.defter.notlar().length,1)
  t.kapat()
})

test('Kaydetme bildirimi sırasında son anda vazgeçme',async()=>{
  const t=sahte(),k=t.kayit
  const id=await k.basla()
  let iptal:Promise<boolean>|undefined
  k.dinle(e=>{
    if(e.tur==='durum' && e.durum.asama==='kaydediyor') iptal=k.vazgec(id)
  })
  t.besle()
  await k.kapat()
  assert.equal(await iptal,true)
  assert.equal(t.defter.not(id),null)
  assert.equal(t.dosya.size,0)
  t.kapat()
})

test('Eski iş hata verdiğinde yeni kayıt sürer, eski işten vazgeçilebilir',async()=>{
  const t=sahte(),k=t.kayit
  let reddet!:(e:Error)=>void
  t.s.bekle=new Promise((_,r)=>{reddet=r})
  const id=await k.basla()
  t.besle()
  await k.bitir()
  await tur()
  const yeni=await k.basla()
  reddet(Error('model'))
  await tur()
  const e=t.olay.find(e=>e.tur==='hata')
  assert.ok(e?.id===id && e.sesKorundu)
  assert.equal(k.durum().id,yeni)
  assert.equal(await k.vazgec(id),true)
  t.s.bekle=null
  t.besle()
  await k.kurtar()
  await k.kapat()
  assert.equal(t.defter.not(id),null)
  assert.ok(t.defter.not(yeni))
  t.kapat()
})

test('Saklama sırasında vazgeçilirse ses kopyası da kalmaz',async()=>{
  const t=sahte(),k=t.kayit,sakla=t.depo.sakla
  let devam!:()=>void
  t.depo.sakla=async(id,yol)=>{
    await new Promise<void>(r=>{devam=r})
    await sakla(id,yol)
  }
  const id=await k.basla()
  t.besle()
  await k.bitir()
  await tur()
  assert.equal(await k.vazgec(id),true)
  devam()
  await k.kapat()
  assert.equal(t.defter.not(id),null)
  assert.equal(t.dosya.size,0)
  t.kapat()
})
