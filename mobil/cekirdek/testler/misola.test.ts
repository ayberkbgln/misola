import { model, veri, yonlu } from './ortakA.ts'
import type { Anlam } from '../parca.ts'
import test from 'node:test'
import assert from 'node:assert/strict'
import { sahte, zaman } from './ortakB.ts'
import { hazirOku } from '../hazir.ts'
import { misolaKur } from '../misola.ts'
import { KUTU } from '../defter.ts'
import { crc32, utf8 } from '../temel.ts'
import { zipYaz } from '../zip.ts'
import { ayiriciOku } from '../parca.ts'
import { yerKur } from '../konu.ts'
import { readFileSync } from 'node:fs'

test('Yeni konu, grup, geri alma, ret ve yeniden seçim',async()=>{
  const t=sahte(),hazir=hazirOku(null)
  const m=misolaKur({...t,hazir,zaman,dil:()=> 'tr',anlam:()=>null})
  await m.baslat()
  const ilk=await m.yaz('Yarın çiçek al',KUTU)
  t.yer.bekleyen=()=>[ilk]
  t.s.konu='Bahçe'
  const id=await m.yaz('Saksı al')
  assert.equal(m.not(ilk)?.konu,'Bahçe')
  m.kutuyaAl(id,m.defter.islem()!.no)
  assert.equal(m.not(ilk)?.konu,KUTU)
  assert.deepEqual(m.defter.haric(ilk),[])
  assert.deepEqual(m.defter.haric(id),['Bahçe'])
  assert.equal(m.defter.konuVar('Bahçe'),false)
  m.konuya([id],'Bahçe')
  assert.deepEqual(m.defter.haric(id),[])
  assert.equal(m.bugun().length,2)
  m.adlandir('Bahçe','Bitkiler')
  assert.equal(m.not(id)?.konu,'Bitkiler')
  await m.kapat()
  t.kapat()
})
test('Sesin açtığı konu ve bekleyenler birlikte geri alınır',async()=>{
  const t=sahte()
  const m=misolaKur({...t,hazir:hazirOku(null),zaman,dil:()=> 'tr',anlam:()=>null})
  const ilk=await m.yaz('Vana',KUTU)
  t.yer.bekleyen=()=>[ilk]
  t.s.konu='Ev'
  const id=await m.kayit.basla()
  t.besle()
  await m.kayit.kapat()
  const olay=t.olay.find(e=>e.tur==='bitti')
  assert.ok(olay?.tur==='bitti' && olay.geriNo)
  assert.equal(olay.tasinan,1)
  m.kutuyaAl(id,olay.geriNo)
  assert.equal(m.not(ilk)?.konu,KUTU)
  assert.equal(m.not(id)?.konu,KUTU)
  t.kapat()
})
test('Sayfalama, eş adlı dosyalar, UTF-8, sıkıştırmasız ZIP ve CRC',()=>{
  const t=sahte(),d=t.defter
  for(let i=0;i<204;i++) d.ekle({metin:'Çiçek 🌷',konu:'Bahçe'})
  d.sil([d.ekle({metin:'Silindi'})])
  const l=[...d.disariAktar()]
  assert.equal(new Set(l.map(n=>n.yol)).size,204)
  const z=Buffer.from(zipYaz(l.map(n=>({yol:n.yol,icerik:utf8(n.icerik)}))))
  let i=0,j=z.readUInt32LE(z.length-6)
  assert.equal(z.readUInt32LE(z.length-22),0x06054b50)
  assert.equal(z.readUInt16LE(z.length-12),204)
  for(const n of l) {
    assert.equal(z.readUInt32LE(i),0x04034b50)
    assert.equal(z.readUInt16LE(i+6),2048)
    assert.equal(z.readUInt16LE(i+8),0)
    assert.equal(z.readUInt32LE(j),0x02014b50)
    assert.equal(z.readUInt32LE(j+42),i)
    const boy=z.readUInt16LE(i+26), son=i+30+boy
    assert.equal(z.toString('utf8',i+30,son),n.yol)
    assert.equal(z.toString('utf8',j+46,j+46+boy),n.yol)
    assert.equal(z.readUInt32LE(i+14),crc32(utf8(n.icerik)))
    i=son+z.readUInt32LE(i+18)
    assert.equal(z.toString('utf8',son,i),n.icerik)
    j+=46+boy
  }
  assert.equal(j,z.length-22)
  assert.throws(()=>zipYaz([{yol:'../a',icerik:utf8('x')}]))
  t.kapat()
})
test('Ayırıcı ve 5000 notta yerleştirme',()=>{
  const oku=(ad:string)=>readFileSync(new URL('../../veri/'+ad+'.bin',import.meta.url))
  const bas=performance.now()
  const a=ayiriciOku(oku('parca'))
  const sure=performance.now()-bas
  assert.ok(a.adet>0)
  const yer=yerKur({hazir:hazirOku(oku('konular')),anlam:()=>null,dil:()=> 'tr'})
  const adlar=Array.from({length:20},(_,i)=>'Konu '+i)
  const notlar=Array.from({length:5000},(_,i)=>({id:String(i),konu:adlar[i%20]!,metin:'Salı günü bahçe için çiçek al '+i}))
  yer.kur({adlar,notlar,acma:[],haric:{},surum:1})
  // Bilgisayar o an başka işle doluysa ölçüm uzar: üç turun en iyisi sayılır.
  const zamanlar=[1,2,3].map(()=>Array.from({length:100},(_,i)=>{
    const t=performance.now()
    yer.yerlestir('Bahçeye yeni saksı ve çiçek al '+i,null)
    return performance.now()-t
  }).sort((a,b)=>a-b)).sort((a,b)=>a[94]!-b[94]!)[0]!
  console.log('ms ayırıcı',sure,'yerleştir ortanca',zamanlar[50],'p95',zamanlar[94],'en çok',zamanlar[99])
  assert.ok(sure<1000 && zamanlar[94]!<20)
})
test('Otuz günü geçen silinmiş notun yazısı kalmaz',()=>{
  const t=sahte(),d=t.defter
  const a=d.ekle({metin:'Eski sır',konu:'Bahçe'}),b=d.ekle({metin:'Duran not',konu:'Bahçe'})
  d.sil([a])
  d.bakim()
  assert.equal(d.not(a)?.metin,'Eski sır')
  t.saat.an+=31*86400000
  const c=d.ekle({metin:'Yeni silinen',konu:'Bahçe'})
  d.sil([c])
  d.bakim()
  assert.equal(JSON.stringify(d.durum(a)).includes('sır'),false)
  assert.equal(d.not(a)?.sil,true)
  assert.equal(d.not(b)?.metin,'Duran not')
  assert.equal(d.not(c)?.metin,'Yeni silinen')
  assert.equal(d.geriAl(),'sil')
  assert.equal(d.not(c)?.sil,false)
  // Başka cihazda sonradan yazılmış olan geri gelir
  const u={...d.durum(a),metin:'Öteki cihazda yazdım',mv:{'pc-1':1},mz:t.saat.an,mc:'pc-1'}
  d.birles(u)
  assert.equal(d.not(a)?.metin,'Öteki cihazda yazdım')
  assert.equal(d.not(a)?.sil,false)
  t.kapat()
})


test('Anlam sonradan gelince eski notlar da konu merkezine ve önerilere katılır',yonlu,async()=>{
  const t=sahte(),hazir=hazirOku(veri('konular')), kaynak=model()
  let ag:Anlam|null=null
  const o={hazir,dil:()=> 'tr' as const,anlam:()=>ag}
  const yer=yerKur(o), m=misolaKur({...t,...o,yer,zaman})
  const eski='Bizim kapı da aşağıdan sürtüyor iki pul koysam kurtarır', yeni='Banyodaki ampul patlamış'
  await m.yaz(eski,'Ev')
  const id=await m.yaz(yeni,KUTU)
  await m.baslat()
  assert.deepEqual(m.oneriler(id),[])
  ag={...kaynak,async isit(){},async tamamla(l){
    assert.deepEqual(new Set(l),new Set([eski,yeni,'Ev']))
    return l.length
  }}
  await m.anlamGeldi()
  const temiz=yerKur(o)
  temiz.kur(m.defter.konuVerisi())
  assert.ok(kaynak.hazir(eski))
  assert.deepEqual(yer.karar(yeni,kaynak.hazir(yeni)),temiz.karar(yeni,kaynak.hazir(yeni)))
  assert.deepEqual(m.oneriler(id).map(q=>q.ad),['Ev'])
  await m.kapat()
  t.kapat()
})
