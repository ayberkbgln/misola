import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { defterAc } from '../defter.ts'
import { kimlik,saatKur,vtKur } from './ortakB.ts'
import { sifre as s } from './sifreNode.ts'
import { matris } from '../karekod.ts'
import { anahtarOku,anahtarYaz,AnahtarYanlis,Bozuk,cevapla,coz,dene,esitYap,hex,Iptal,KasaVar,kodA,kodB,kodOku,sar,
  hata,type Anahtar,type Dosya,type Yer } from '../esit.ts'

const ornek=JSON.parse(readFileSync(new URL('referans/capraz.json',import.meta.url),'utf8'))
const ham=Uint8Array.from({length:16},(_,i)=>i),a={kasa:ornek.kasa,ham}
test('MIS1 sabit paket ve anahtar',()=>{
  const {ad,b,notlar,anahtar}=ornek
  assert.equal(anahtarYaz(ham,s),anahtar)
  assert.deepEqual(anahtarOku(anahtar.toLowerCase().replace(/o/g,'0').replace(/i/g,'1').replace(/b/g,'8'),s),ham)
  assert.throws(()=>anahtarOku('B'+anahtar.slice(1),s),AnahtarYanlis)
  assert.deepEqual(kodOku(kodA(ham,s),s),['A',ham])
  assert.deepEqual(coz(a,ad,Buffer.from(b,'hex'),s),notlar)
  const v=sar(a,ad,notlar,s)
  assert.deepEqual(coz(a,ad,v,s),notlar)
  assert.throws(()=>coz(a,ad+'0',v,s),Bozuk)
  v[30]!^=1
  assert.throws(()=>coz(a,ad,v,s),Bozuk)
})
test('Python üretir ve okur',async t=>{
  const py=process.env.MISOLA_PYTHON
  if(!py) return t.skip('MISOLA_PYTHON verilmedi')
  const arac=fileURLToPath(new URL('../../arac/capraz.py',import.meta.url))
  const arg=['-B','-X','utf8',arac]
  const p=spawnSync(py,[...arg,'uret'],{encoding:'utf8'})
  if(p.error||p.stderr?.includes('Unable to create process')||p.stdout?.includes('Unable to create process'))
    return t.skip('Belirtilen Python ortamı başlatılamadı')
  assert.equal(p.status,0,p.stderr)
  const o=JSON.parse(p.stdout)
  assert.deepEqual(coz(a,o.ad,Buffer.from(o.b,'hex'),s),ornek.notlar)
  assert.equal(dene(Buffer.from(o.kasaDosyasi),ham,s),a.kasa)
  assert.equal(kodA(ham,s),o.kodA)
  assert.deepEqual(matris(o.kodA).map(x=>x.map(Number).join('')),o.matris)
  const yazilan:[string,Uint8Array][]=[],tut=(l:[string,Uint8Array][])=>({
    async liste(){return l.map(([ad,b])=>({kimlik:ad,ad,boy:b.length,an:''}))},
    async oku(d:Dosya){return l.find(x=>x[0]===d.ad)![1]},
    async yaz(ad:string,b:Uint8Array){l.push([ad,b]); return {kimlik:ad,ad,boy:b.length,an:''}},
    async sil(){}}) as Yer
  // Python'ın yanıtladığı kod
  const sid=Uint8Array.from({length:8},(_,i)=>i),k=Uint8Array.from({length:32},(_,i)=>i),bizim=kodB({...s,rasgele:n=>n===8?sid:k})
  let gelen:Uint8Array|null=null
  await bizim.dene(tut([[o.cevapAd,Buffer.from(o.cevap)]]),async h=>{gelen=h},()=>true)
  assert.deepEqual(Uint8Array.from(gelen!),ham)
  // Telefonun yazdıkları
  const b0=kodB(s),oku=kodOku(b0.yazi,s) as ['B',Uint8Array,Uint8Array],y=tut(yazilan)
  await cevapla(y,a.kasa,ham,oku[1],oku[2],s)
  let kasaDosyasi=''
  await assert.rejects(esitYap({defter:defterAc({vt:vtKur(),yerel:vtKur(),saat:saatKur(),kimlik}),
    yer:{...tut([]),async yaz(_,b){kasaDosyasi=Buffer.from(b).toString(); throw new Error('yeter')}},
    sifre:{...s,rasgele:n=>n===16?ham:s.rasgele(n)},depo:{oku:()=>null,yaz(){}},saat:{simdi:Date.now}}).kur())
  const ad='tel-1/00000002-123456789abc',b=hex(sar(a,ad,o.notlar,s))
  const q=spawnSync(py,[...arg,'oku'],{input:JSON.stringify({ad,b,kodA:kodA(ham,s),kodB:b0.yazi,cevapAd:yazilan[0]![0],cevap:Buffer.from(yazilan[0]![1]).toString(),kasaDosyasi}),encoding:'utf8'})
  assert.equal(q.status,0,q.stderr)
  assert.equal(q.stdout.trim(),'tamam')
})
test('Zlib sınırı, yarım ve fazla veri',()=>{
  const b=s.sik(new Uint8Array(4096))
  assert.equal(s.genislet(b,4096).length,4096)
  assert.throws(()=>s.genislet(b,4095))
  assert.throws(()=>s.genislet(b.slice(0,-1),4096))
  assert.throws(()=>s.genislet(Buffer.concat([b,b]),8192))
})

function bulut(){
  const saat=saatKur(),l=new Map<Dosya,Uint8Array>()
  let no=0
  const yer:Yer={
    async liste(){return [...l.keys()].reverse()},
    async yaz(ad,b){
      const d={ad,kimlik:String(++no).padStart(6,'0'),boy:b.length,an:new Date(saat.simdi()).toISOString()}
      l.set(d,b.slice())
      return d
    },
    async oku(d,en){
      const b=l.get(d)
      if(!b||b.length>en) throw new Bozuk()
      return b.slice()
    },
    async sil(d){l.delete(d)}
  }
  const paketler=()=>[...l.keys()].filter(d=>d.ad.endsWith('.mis'))
  return {yer,l,saat,paketler}
}
function tel({yer,saat}:ReturnType<typeof bulut>,vt=vtKur(),yerel=vtKur()){
  const d=defterAc({vt,yerel,saat,kimlik})
  let ana:Anahtar|null=null
  const depo={oku:()=>ana,yaz(a:Anahtar){ana=a}}
  const e=esitYap({defter:d,yer,sifre:s,depo,saat})
  const katil=(t:string)=>e.katil(anahtarOku(t,s))
  const degis=(id:string,metin:string)=>d.duzenle(id,metin,d.not(id)!.rev)
  return {d,e,vt,yerel,depo,katil,degis}
}
test('B kodu, bozuk yanıt, süre, katılma ve silme',async()=>{
  const y=bulut(),x=tel(y),z=tel(y),t=await x.e.kur()
  const b=kodB(s,()=>y.saat.an),r=kodOku(b.yazi,s)
  assert.equal(r[0],'B')
  await y.yer.yaz('es-'+hex(r[1])+'.json',Uint8Array.of(0))
  await cevapla(y.yer,x.d.bilgi('kasa')!,anahtarOku(t,s),r[1],r[2],s)
  const liste=y.yer.liste
  y.yer.liste=async()=>(await liste()).reverse()
  await b.dene(y.yer,z.e.katil)
  assert.equal(z.e.anahtar(),t)
  assert.equal(y.l.size,2)
  y.saat.an+=3600001
  await assert.rejects(b.dene(y.yer),Iptal)
  await x.e.tur()
  assert.equal(y.l.size,1)
})
test('Yanıt için güncel kasanın hem kimliği hem anahtarı tutmalı',async()=>{
  const y=bulut(),x=tel(y)
  await x.e.kur()
  const a=x.depo.oku()!
  for(const b of [{...a,kasa:'0'.repeat(24)},{...a,ham}]){
    x.depo.yaz(b)
    x.e.ac()
    await assert.rejects(x.e.cevap(s.rasgele(8),s.rasgele(32)),(e:unknown)=>!(e instanceof KasaVar)&&hata(e)==='kasa')
    assert.equal(y.l.size,1)
  }
})
test('Kasa okunurken bağlantı değişirse yanıt yazılmaz',async()=>{
  const y=bulut(),x=tel(y),oku=y.yer.oku
  await x.e.kur()
  y.yer.oku=async(d,n)=>{const b=await oku(d,n); x.e.ac(); return b}
  await assert.rejects(x.e.cevap(s.rasgele(8),s.rasgele(32)),Iptal)
  assert.equal(y.l.size,1)
})
test('Yanıt silinemese de B koduyla katılma tamamlanır',async()=>{
  const y=bulut(),x=tel(y),z=tel(y),t=await x.e.kur()
  const b=kodB(s),r=kodOku(b.yazi,s)
  assert.equal(r[0],'B')
  await x.e.cevap(r[1],r[2])
  y.yer.sil=async()=>{throw new Error()}
  assert.ok(await b.dene(y.yer,z.e.katil))
  assert.equal(z.e.anahtar(),t)
})
test('İki kurucu, kasa kaybı ve yarım kalan bağlama',async()=>{
  const y=bulut(),x=tel(y),z=tel(y)
  const [u,v]=await Promise.allSettled([x.e.kur(),z.e.kur()])
  assert.equal(u.status,'fulfilled')
  assert.equal(v.status,'rejected')
  assert.ok(v.reason instanceof KasaVar)
  assert.equal(y.l.size,1)
  await assert.rejects(z.e.katil(ham),AnahtarYanlis)
  z.depo.yaz(x.depo.oku()!)
  z.e.ac()
  assert.equal(z.e.anahtar(),x.e.anahtar())
  y.l.clear()
  x.d.ekle({metin:'yeni'})
  assert.equal(await x.e.tur(),'kasa')
  assert.equal(y.l.size,0)
  assert.equal(x.d.say(),1)
})
test('Kasa yazılırken yanıt kaybolursa doğrulamadan bağlanmaz, tekrarında anahtar kurtulur',async()=>{
  const y=bulut(),x=tel(y),yaz=y.yer.yaz
  y.yer.yaz=async(ad,b)=>{await yaz(ad,b); throw new Error()}
  await assert.rejects(x.e.kur())
  assert.equal(x.depo.oku(),null)
  assert.equal(x.d.bilgi('kasa'),undefined)
  y.yer.yaz=yaz
  const t=await x.e.kur()
  assert.equal(x.e.anahtar(),t)
  assert.equal(y.l.size,1)
})
test('İkinci kasaya katılma, hesap değişiminde bekleyen yazı onaylanmaz',async()=>{
  const y=bulut(),x=tel(y),z=tel(y)
  await x.e.kur()
  const eski=new Map(y.l)
  y.l.clear()
  const t=await z.e.kur()
  for(const [k,v] of eski) y.l.set(k,v)
  await x.katil(t)
  assert.equal(await x.e.tur(),'iki')
  const yaz=y.yer.yaz
  x.d.ekle({metin:'bekleyen'})
  y.yer.yaz=async(ad,b)=>{const r=await yaz(ad,b); x.e.iptal(); return r}
  await x.e.tur()
  assert.equal(x.d.say(),1)
  assert.equal(x.e.durum().acik,0)
})
test('Parti sınırları, tek büyük not ve sınırı aşan not',async()=>{
  const y=bulut(),x=tel(y)
  await x.e.kur()
  const id=x.d.ekle({metin:'kısa'})
  const u=x.d.durum(id)
  const l=Array.from({length:204},(_,i)=>({id:i.toString(16).padStart(20,'0'),no:i}))
  x.d.siradakiler=()=>l
  x.d.durum=id=>{
    const i=l.findIndex(r=>r.id===id)
    return {...u,id,metin:i<201?'a':i===201?'b'.repeat(1<<20):i===202?'c'.repeat(4<<20):'son'}
  }
  const onay:string[]=[]
  x.d.onayla=l=>{onay.push(...l.map(r=>r.id))}
  await x.e.tur()
  assert.deepEqual(y.paketler().map(p=>coz(x.depo.oku()!,p.ad.slice(0,-4),y.l.get(p)!,s).length),[200,1,1,1])
  assert.equal(onay.length,203)
  assert.ok(!onay.includes(l[202]!.id))
})
test('Tur ortasında dur, gönderilirken değiştir, yeni tur isteklerini birleştir',async()=>{
  const y=bulut(),x=tel(y),z=tel(y),t=await x.e.kur()
  await z.katil(t)
  const id=x.d.ekle({metin:'ilk'}),yaz=y.yer.yaz
  y.yer.yaz=async(ad,b)=>{x.degis(id,'ikinci'); return yaz(ad,b)}
  await x.e.tur()
  assert.equal(x.d.say(),1)
  y.yer.yaz=yaz
  const oku=y.yer.oku
  y.yer.oku=async(d,en)=>{if(d.ad.endsWith('.mis')) z.e.birak(); return oku(d,en)}
  assert.equal(await z.e.tur(),'kapali')
  assert.equal(z.d.not(id),null)
  y.yer.oku=oku
  await z.katil(t)
  let n=0
  const liste=y.yer.liste
  y.yer.liste=()=>{n++; return liste()}
  await Promise.all([x.e.tur(),x.e.tur(),x.e.tur()])
  assert.equal(n,2)
  await z.e.tur()
  assert.equal(z.d.not(id)!.metin,'ikinci')
})
test('Kayıp yanıt kendi cihazını değiştirmez, düzenleme sırada kalır',async()=>{
  const y=bulut(),x=tel(y)
  await x.e.kur()
  const c=x.d.cihaz,yaz=y.yer.yaz
  x.d.ekle({metin:'deneme'})
  y.yer.yaz=async(ad,b)=>{await yaz(ad,b); throw new Error()}
  assert.equal(await x.e.tur(),'yok')
  assert.equal(x.d.say(),1)
  y.yer.yaz=yaz
  await x.e.tur()
  assert.equal(x.d.cihaz,c)
  assert.equal(x.d.say(),0)
})
test('Eski yedekten dönüş, unutulan geçmiş ve kimlikler',async()=>{
  const y=bulut(),x=tel(y),t=await x.e.kur(),c=x.d.cihaz
  const id=x.d.ekle({metin:'ilk'})
  await x.e.tur()
  const eski=x.vt.hepsi<{k:string,v:string}>('select * from bilgi')
  const satir=x.vt.tek<{veri:string}>('select veri from nt')!
  x.degis(id,'bulut')
  await x.e.tur()
  x.vt.calistir('delete from esit where ad like ?', '%00000002-%')
  for(const {k,v} of eski) x.d.bilgi(k,v)
  x.vt.calistir('update nt set veri=?,metin=?',satir.veri,'ilk')
  y.saat.an+=100
  x.degis(id,'yerel')
  await x.e.tur()
  assert.notEqual(x.d.cihaz,c)
  assert.deepEqual(x.d.notlar().map(r=>r.metin).sort(),['bulut','yerel'])
  const z=tel(y,x.vt)
  await z.katil(t)
  assert.equal(z.d.kimlikler.length,3)
})
test('Yedekten dönen cihaz notu yazıp silerse unuttuğu yazı kaybolmaz',async()=>{
  const y=bulut(),x=tel(y),t=await x.e.kur(),z=tel(y)
  const id=x.d.ekle({metin:'ilk'})
  await x.e.tur()
  const eski=x.vt.hepsi<{k:string,v:string}>('select * from bilgi')
  const satir=x.vt.tek<{veri:string}>('select veri from nt')!
  x.degis(id,'bulut')
  await x.e.tur()
  await z.katil(t)
  x.vt.calistir('delete from esit where ad like ?', '%00000002-%')
  for(const {k,v} of eski) x.d.bilgi(k,v)
  x.vt.calistir('update nt set veri=?,metin=?',satir.veri,'ilk')
  y.saat.an+=100
  x.degis(id,'yerel')
  x.d.sil([id])
  for(let i=0;i<3;i++) { await x.e.tur(); await z.e.tur() }
  for(const d of [x.d,z.d]) assert.deepEqual(d.notlar().map(r=>r.metin),['bulut'])
})
test('Kasa değişiminde önceki silinen yazı dışarı çıkmaz',async()=>{
  const y=bulut(),x=tel(y),t=await x.e.kur()
  const id=x.d.ekle({metin:'özel'})
  await x.e.tur()
  const eski=new Map(y.l)
  y.l.clear()
  x.d.sil([id])
  await x.e.kur()
  await x.e.tur()
  assert.equal(y.paketler().length,0)
  y.l.clear()
  for(const [d,b] of eski) y.l.set(d,b)
  await x.katil(t)
  await x.e.tur()
  const p=y.paketler().at(-1)!,u=coz(x.depo.oku()!,p.ad.slice(0,-4),y.l.get(p)!,s)[0]!
  assert.equal(u.metin,'Silindi')
  assert.deepEqual(u.tv,x.d.durum(id).tv)
})
test('İki kasada da olan not birinde silinince ötekine de silindiği gider, yazısı gitmez',async()=>{
  const y=bulut(),x=tel(y),z=tel(y),c=tel(y)
  const birinci=y.l,koy=(l:Map<Dosya,Uint8Array>)=>{const s=new Map(l); y.l.clear(); for(const [k,v] of s) y.l.set(k,v)}
  const t=await x.e.kur()
  await x.e.tur()
  const bos=new Map(birinci)
  y.l.clear()
  const t2=await x.e.kur()                              // x ikinci hesapta, not birincide doğuyor
  await x.e.tur()
  const iki=new Map(y.l)
  koy(bos); await z.katil(t); await c.katil(t)
  const id=z.d.ekle({metin:'boru al'})
  await z.e.tur(); await c.e.tur()
  assert.equal(c.d.not(id)!.sil,false)
  const bir=new Map(y.l)
  koy(iki); await z.katil(t2); await z.e.tur(); await x.e.tur()
  x.degis(id,'yalnız ikincide yazdım')
  x.d.sil([id])
  koy(bir); await x.katil(t); await x.e.tur(); await c.e.tur()
  assert.equal(c.d.not(id)!.sil,true)
  assert.equal(x.d.bilgi('esit_haric'),'[]')
  for(const p of y.paketler()) for(const u of coz(x.depo.oku()!,p.ad.slice(0,-4),y.l.get(p)!,s)) assert.notEqual(u.metin,'yalnız ikincide yazdım')
})
test('Başka kasada değiştirilip silinen not öteki cihazda taşınmışsa oradaki yazısıyla yaşar',async()=>{
  const y=bulut(),x=tel(y),z=tel(y),t=await x.e.kur()
  const id=x.d.ekle({metin:'boru al'})
  await x.e.tur(); await z.katil(t); await z.e.tur()
  const bir=new Map(y.l)
  y.l.clear()
  await x.e.kur()
  x.degis(id,'yalnız ikincide yazdım')
  x.d.sil([id])
  y.saat.an+=60000
  z.d.tasi([id],'Ev')
  y.l.clear(); for(const [k,v] of bir) y.l.set(k,v)
  await z.e.tur(); await x.katil(t); await x.e.tur(); await z.e.tur(); await x.e.tur()
  for(const q of [x,z]){const n=q.d.not(id)!; assert.deepEqual([n.metin,n.konu,n.sil],['boru al','Ev',false])}
})
test('Not işlenirken kesilirse başka kasada yazılan yine korunur',async()=>{
  const y=bulut(),x=tel(y),z=tel(y)
  const koy=(l:Map<Dosya,Uint8Array>)=>{const s=new Map(l); y.l.clear(); for(const [k,v] of s) y.l.set(k,v)}
  const t=await x.e.kur()
  await z.katil(t)
  const id=z.d.ekle({metin:'boru al'})
  await z.e.tur()
  const bir=new Map(y.l)
  y.l.clear()
  await x.e.kur()
  x.d.birles(z.d.durum(id))
  x.degis(id,'özel'); x.d.sil([id]); await x.e.tur()
  koy(bir)
  await x.katil(t)
  const asil=x.d.birles
  x.d.birles=()=>{throw new Error('kapandı')}
  await x.e.tur().catch(()=>{})
  x.d.birles=asil
  await x.e.tur(); await x.e.tur()
  assert.ok(!JSON.stringify(x.d.durum(id)).includes('özel'))
  await z.e.tur()
  assert.equal(z.d.not(id)!.sil,true)
})
test('Bu kasada ilk görülen paketi silinmiş olsa da son silme bildirilir',async()=>{
  const y=bulut(),x=tel(y),z=tel(y)
  const koy=(l:Map<Dosya,Uint8Array>)=>{const s=new Map(l); y.l.clear(); for(const [k,v] of s) y.l.set(k,v)}
  const t=await x.e.kur(),bos=new Map(y.l)
  y.l.clear()
  const t2=await x.e.kur(),iki=new Map(y.l)
  koy(bos); await z.katil(t)
  const id=z.d.ekle({metin:'boru al'})
  z.d.sil([id]); await z.e.tur()                        // birinci kasaya önce silinmiş hâli gitti
  z.d.geriAl(); await z.e.tur()
  const bir=new Map(y.l)
  koy(iki); await z.katil(t2); await z.e.tur(); await x.e.tur()
  x.d.sil([id]); await x.e.tur()
  koy(bir); await x.katil(t); await x.e.tur(); await z.katil(t); await z.e.tur()
  assert.equal(z.d.not(id)!.sil,true)
})
test('Toplama yedi gün bekler, okunamayan paket silmeyi önler',async()=>{
  const y=bulut(),x=tel(y)
  await x.e.kur()
  const id=x.d.ekle({metin:'ilk'})
  for(let i=0;i<101;i++){x.degis(id,String(i)); await x.e.tur()}
  assert.equal(y.paketler().length,102)
  y.saat.an+=6*86400000
  await x.e.tur()
  assert.equal(y.paketler().length,102)
  const bozuk=await y.yer.yaz('a/00000001-000000000000.mis',Uint8Array.of(1))
  y.saat.an+=2*86400000
  await x.e.tur()
  assert.equal(y.paketler().length,103)
  y.l.delete(bozuk)
  const tam=y.paketler().at(-1)!,b=y.l.get(tam)!
  y.l.set(tam,b.slice(0,-1))
  assert.equal(await x.e.tur(),'bozuk')
  assert.equal(y.paketler().length,102)
  y.l.set(tam,b)
  await x.e.tur()
  assert.deepEqual(y.paketler(),[tam])
})
test('Üç cihaz, 300 rastgele adım',async()=>{
  const y=bulut(),a=tel(y),b=tel(y),c=tel(y),t=await a.e.kur(),l=[a,b,c]
  await b.katil(t); await c.katil(t)
  let tohum=20261229
  const sec=(n:number)=>((tohum=(Math.imul(tohum,1664525)+1013904223)>>>0)>>>8)%n
  for(let i=0;i<300;i++){
    y.saat.an+=100
    const x=l[sec(3)]!,notlar=x.d.notlar(),r=notlar[sec(notlar.length||1)],j=sec(10)
    if(!r||j<3) x.d.ekle({metin:'not '+i})
    else if(j<5) x.degis(r.id,'düzeltme '+i)
    else if(j===5) x.d.sil([r.id])
    else if(j===6) x.d.tasi([r.id],'konu '+sec(4))
    else assert.equal(await x.e.tur(),'tamam')
  }
  for(let i=0;i<4;i++) for(const x of l) assert.equal(await x.e.tur(),'tamam')
  const sonuc=(x:typeof a)=>x.d.tumu().map(r=>r.id).sort().map(id=>x.d.durum(id))
  for(const x of [b,c]) assert.deepEqual(sonuc(x),sonuc(a))
})
