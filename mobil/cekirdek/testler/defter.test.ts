import test from 'node:test'
import assert from 'node:assert/strict'
import { defterAc, ANLAMADIM } from '../defter.ts'
import type { Not, Surum } from '../defter.ts'
import { MisolaHata } from '../temel.ts'
import { kimlik, ornekler, saatKur, vtKur } from './ortakB.ts'

const liste=ornekler('defter')
function dene({girdi:g,beklenen:b}:typeof liste[number]) {
  const vt=vtKur(),yerel=vtKur(),saat=saatKur()
  const d=defterAc({vt,yerel,saat,kimlik}),idler:string[]=[]
  function yap(a:any) {
    switch(a.is_) {
      case 'ekle': idler.push(a.id); return d.ekle(a)
      case 'duzenle': return d.duzenle(a.id,a.metin,a.eski?-1:d.not(a.id)!.rev)
      case 'sil': return d.sil(a.idler)
      case 'tasi': return d.tasi(a.idler,a.konu,{secilen:a.secilen??undefined}).no
      case 'geriAl': return d.geriAl()
      case 'adlandir': return d.adlandir(a.eski,a.yeni)
      case 'birlestir': return d.birlestir(a.kaynak,a.hedef)
      case 'konuAc': return d.konuAc(a.konu)
      case 'ara': return d.ara(a.metin).map(n=>n.id)
      default: throw Error(a.is_)
    }
  }
  try {
    // Python saati saniyeleri kayan noktalı topluyor, _an ise aşağı yuvarlıyor.
    let s=saat.an/1000, once=saat.an
    for(const [j,a] of g.adimlar.entries()) {
      s+=(a.an-once)/1000
      once=a.an
      saat.an=s*1000
      let sonuc
      try { sonuc={deger:yap(a)} } catch(e) {
        if(!(e instanceof MisolaHata)) throw e
        sonuc={hata:e.kod}
      }
      const q={...b.adimlar[j]}, yerler=Object.fromEntries(idler.map(id=>{
        const n=d.not(id)!
        return [id,[n.konu,n.sil,n.metin,n.neden?.tur??null]]
      }))
      if(['duzenle','sil','tasi','adlandir','birlestir'].includes(a.is_) && 'deger' in sonuc && 'deger' in q) {
        sonuc.deger=Number(sonuc.deger!=null)
        q.deger=Number(q.deger!=null)
      }
      assert.deepEqual({...sonuc,yerler,konular:d.konular().map(k=>[k.ad,k.sayi,k.renk])},q)
    }
    assert.deepEqual(d.notlar().map(({rev,ses,sesEksik,...n}:Not)=>n),b.notlar)
    assert.deepEqual(d.konular(g.gun),b.konular)
    const gecmis=vt.hepsi<{tur:string,veri:string}>('select tur,veri from gecmis order by no').map(({tur,veri})=>{
      const v=JSON.parse(veri)
      assert.ok(!veri.includes('boru al') && !veri.includes('"tahmin"'))
      if(Array.isArray(v.eski)) for(const [id,,neden] of v.eski)
        if(neden?.tur==='anlasilmadi') neden.tahmin=yerel.tek<{tahmin:string}>('select tahmin from ses where id=?',id)!.tahmin
      return [tur,v]
    })
    assert.deepEqual(gecmis,b.gecmis)
    const toplam=(v:Surum)=>({pc:Object.values(v).reduce((a,b)=>a+b,0)})
    assert.deepEqual(idler.map(id=>{
      const r=d.durum(id)
      return {...r,mc:'pc',yc:'pc',mv:toplam(r.mv),yv:toplam(r.yv),sg:Object.keys(r.sg).length?toplam(r.sg):{}}
    }),b.durumlar)
  } finally { vt.kapat(); yerel.kapat() }
}
test(liste.length+' defter, '+liste.reduce((n,q)=>n+q.girdi.adimlar.length,0)+' adım',()=>{
  const hatalar:string[]=[]
  for(const q of liste) try { dene(q) } catch(e){ hatalar.push(q.ad+' '+String(e).slice(0,350)) }
  assert.deepEqual(hatalar,[])
})
test('Yedek dönüşü cihaz, tahmin, ses ve sürüm',()=>{
  const vt=vtKur(), yerel=vtKur(), saat=saatKur()
  const d=defterAc({vt,yerel,saat,kimlik})
  const id=d.ekle({metin:ANLAMADIM,ses:true,neden:{tur:'anlasilmadi',tahmin:'gizli',sebep:null}})
  const cihaz=d.cihaz
  assert.doesNotMatch(JSON.stringify(vt.hepsi('select * from nt')),/gizli|tahmin/)
  d.duzenle(id,'yeni',1)
  assert.ok(d.korunacakSesler().has(id))
  d.geriAl()
  assert.equal(defterAc({vt,yerel,saat,kimlik}).cihaz,cihaz)
  const y=vtKur(), b=defterAc({vt,yerel:y,saat,kimlik})
  assert.notEqual(b.cihaz,cihaz)
  assert.equal(b.not(id)?.sesEksik,true)
  assert.ok(!JSON.stringify(b.not(id)).includes('gizli'))
  b.duzenle(id,'metin',b.not(id)!.rev)
  assert.equal(b.durum(id).mv[b.cihaz],1)
  vt.kapat(); yerel.kapat(); y.kapat()
})

test('Yedekten sonra ayrılan yazı, eski ekran ve toplu işlemin geri sarılması',()=>{
  const vt=vtKur(),yerel=vtKur(),saat=saatKur()
  const d=defterAc({vt,yerel,saat,kimlik})
  const id=d.ekle({metin:'ilk'}), eski=d.durum(id)
  const b=d.ekle({metin:'ikinci'})
  d.duzenle(id,'son',1)
  const cihaz=d.yeniCihaz()
  d.ayir(eski)
  assert.equal(d.durum(id).mv[cihaz],1)
  assert.equal(d.notlar().find(n=>n.cakisma===id)?.metin,'ilk')
  assert.equal(d.not(id)?.metin,'son')
  assert.throws(()=>d.tasi([b,id],'Bahçe',{beklenen:{[b]:1,[id]:1}}),{kod:'degismis'})
  assert.equal(d.konuVar('Bahçe'),false)
  assert.equal(d.onerKoy(id,['eski'],1),false)
  assert.equal(d.kuskuKoy(id,[['eski','']],1),false)
  vt.kapat()
  yerel.kapat()
})

test('Geç gelen geri alma yazıyı getirir, yeni telefon silineni almaz, çakışan düzeltme kopya açmaz',()=>{
  const saat=saatKur(),kapat:(()=>void)[]=[]
  function cihaz() {
    const vt=vtKur(),yerel=vtKur()
    kapat.push(()=>{vt.kapat();yerel.kapat()})
    return defterAc({vt,yerel,saat,kimlik})
  }
  const a=cihaz(),b=cihaz(),id=a.ekle({metin:'ilk'}),ilk=a.durum(id),no=a.sil([id]),silik=a.durum(id)
  b.birles(silik)
  saat.an+=31*86400000
  b.bakim()
  const temiz=b.durum(id)
  assert.equal(temiz.metin,'Silindi')
  a.geriAl(no!)
  assert.equal(b.birles(a.durum(id)),true)
  assert.deepEqual(b.notlar().map(n=>n.metin),['ilk'])
  assert.equal(a.birles(b.durum(id)),false)
  const c=cihaz()
  c.birles(temiz)
  for(const u of [ilk,silik]) assert.equal(c.birles(u),false)
  assert.equal(c.durum(id).metin,'Silindi')
  assert.deepEqual(c.notlar(),[])
  const eski={...silik,metin:'silinen',mv:{...ilk.mv,x:1},sg:{...ilk.mv,x:1}}
  const oteki={...ilk,metin:'öteki',mv:{...ilk.mv,b:1},mz:ilk.mz-1,mc:'b'}
  const bos={...eski,metin:'Silindi',mv:{},tv:eski.mv},{tv:_,...bos1}=bos      // bos1: 1.0.0'ın gönderdiği
  for(const l of [[ilk,eski,oteki],[ilk,oteki,eski],[oteki,eski],[eski,oteki],[bos,oteki],[oteki,bos],[bos,eski,oteki],[oteki,bos,eski],[bos1,eski,oteki],[oteki,bos1,eski],[{...bos,tv:{}},eski,oteki]]) {
    const q=cihaz()
    for(const u of l) q.birles({...u})
    assert.deepEqual(q.notlar().map(n=>n.metin),['öteki'])
  }
  for(const f of kapat) f()
})

test('Başka kasada ayrı ayrı değiştirilip silinen not silinmiş kalır, geri alınca kendi yazısı döner',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac(),c=ac()
  const id=a.ekle({metin:'ilk',konu:'Ev'}),ilk=a.durum(id)
  b.birles(ilk); c.birles(ilk)
  saat.an-=1000
  c.tasi([id],'Araba')                                  // silmeden eski, silmeyi görmemiş
  saat.an+=2000
  for(const [d,m] of [[a,'özel a'],[b,'özel b']] as const) {
    d.duzenle(id,m,d.not(id)!.rev); d.sil([id]); d.yazisizYap([id],true)
  }
  a.birles(b.durum(id)); a.birles(c.durum(id))
  const u=a.durum(id)
  assert.deepEqual([u.sil,u.metin,a.notlar().length],[1,'Silindi',0])
  a.geriAl()
  assert.deepEqual(a.notlar().map(n=>n.metin),['özel a'])
})
test('İki yazıyı bilen paket yoldayken silinen yazı dönmez, öteki yazı durur',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac()
  const id=a.ekle({metin:'ilk',konu:'Ev'})
  b.birles(a.durum(id))
  b.duzenle(id,'öteki',b.not(id)!.rev)
  saat.an+=1000
  a.duzenle(id,'silinecek',a.not(id)!.rev)
  b.birles(a.durum(id))
  const yolda=b.durum(id)
  assert.equal(yolda.metin,'silinecek')
  a.sil([id])
  const sil=a.durum(id)
  a.birles(yolda); b.birles(sil)
  for(const d of [a,b]) {
    const l=d.notlar().map(n=>n.metin)
    assert.ok(!l.includes('silinecek') && l.includes('öteki'))
  }
  assert.throws(()=>a.birles({...yolda,dal:{L:[],K:[]}}))
  assert.throws(()=>a.birles({...yolda,dal:{L:[{...yolda.dal!.L[0]!,metin:' '}],K:[]}}))
  assert.throws(()=>a.birles({...yolda,dal:{...yolda.dal!,K:[[{a:0},{}]]}}))
})
test('Boş cihaz iki yazıyı ilk seferde gösterir, taşınmış kopya silinmez',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac(),h=ac()
  const id=a.ekle({metin:'ilk',konu:'Ev'})
  b.birles(a.durum(id))
  b.duzenle(id,'öteki',b.not(id)!.rev)
  saat.an+=1000
  a.duzenle(id,'kazanan',a.not(id)!.rev)
  b.birles(a.durum(id))
  const kopya=b.notlar().find(n=>n.cakisma===id)!.id
  for(let i=0;i<2;i++) {
    h.birles(b.durum(id))
    assert.deepEqual(h.notlar().map(n=>n.metin).sort(),['kazanan','öteki'])
  }
  // Kopya başka cihazda taşındı. Yeni cihaz ilk kez alıyor, sonra asıl not değişiyor.
  const y=ac()
  b.tasi([kopya],'Bahçe')
  y.birles(b.durum(kopya)); y.birles(b.durum(id)); y.sirayaKoy(kopya)
  b.duzenle(id,'son',b.not(id)!.rev)
  y.birles(b.durum(id))
  assert.deepEqual(y.notlar().map(n=>n.metin).sort(),['son','öteki'])
})
test('Kopyası silinen yazı yeniden yazılıp yine kaybederse kaybolmaz',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac()
  const id=a.ekle({metin:'ilk',konu:'Ev'}),yaz=(d:typeof a,m:string)=>{saat.an+=1000; d.duzenle(id,m,d.not(id)!.rev)}
  b.birles(a.durum(id))
  yaz(a,'süt al'); yaz(b,'kazanan')
  a.birles(b.durum(id))
  saat.an+=1000
  a.sil([a.notlar().find(n=>n.cakisma===id)!.id])
  b.birles(a.durum(id))
  yaz(a,'süt al'); yaz(b,'yine kazanan')
  for(let i=0;i<2;i++) {
    a.birles(b.durum(id))
    assert.deepEqual(a.notlar().map(n=>n.metin).sort(),['süt al','yine kazanan'])
  }
})
test('Ayrı ayrı silinen not geri alınınca silmeleri birleşik gören cihazda da döner',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),[a,b,c,h,k]=[ac(),ac(),ac(),ac(),ac()] as const
  const id=a.ekle({metin:'ilk',konu:'Ev'})
  b.birles(a.durum(id)); c.birles(a.durum(id))
  for(const [d,m] of [[a,'yazı a'],[b,'yazı b']] as const) {
    saat.an+=1000
    d.duzenle(id,m,d.not(id)!.rev); d.sil([id]); d.yazisizYap([id],true)
  }
  const x=a.durum(id),z=b.durum(id)
  c.birles(x); c.birles(z); c.bakim(-1)
  a.geriAl()
  for(const u of [x,z,a.durum(id)]) h.birles(u)
  for(const u of [c.durum(id),a.durum(id)]) k.birles(u)
  assert.deepEqual(h.notlar().map(n=>n.metin),['yazı a'])
  assert.deepEqual(k.notlar().map(n=>n.metin),['yazı a'])
})
test('Başka kasadan bilinen silme, araya başka not girse de unutulmaz',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac()
  const i=a.ekle({metin:'ilk'}),j=a.ekle({metin:'ikinci'})
  b.birles(a.durum(i))
  b.duzenle(i,'burada yazılan',b.not(i)!.rev)
  a.duzenle(i,'orada yazılan',a.not(i)!.rev)
  a.sil([i,j])
  a.yazisizYap([i],true); a.birles(b.durum(i))
  assert.deepEqual(a.notlar().map(n=>n.metin),['burada yazılan'])
  a.yazisizYap([j],true); b.sil([i]); a.birles(b.durum(i))
  assert.deepEqual(a.notlar(),[])
})
test('Yedekten dönen cihazda silinen yazı kopya olmaz, başka kasada yazılan sızmaz',()=>{
  const saat=saatKur(),ac=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat,kimlik}),a=ac(),b=ac(),y=ac(),z=ac()
  const id=a.ekle({metin:'ilk',konu:'Ev'})
  for(const d of [b,y,z]) d.birles(a.durum(id))
  a.duzenle(id,'silinmişti',a.not(id)!.rev); a.sil([id])
  saat.an+=1000
  y.duzenle(id,'yedekten sonra',y.not(id)!.rev)
  y.ayir(a.durum(id)); y.birles(a.durum(id))
  assert.deepEqual(y.notlar().map(n=>n.metin),['yedekten sonra'])
  a.yazisizYap([id],true); b.sil([id])
  saat.an+=1000
  z.duzenle(id,'özel',z.not(id)!.rev); z.sil([id]); z.yazisizYap([id],true)
  z.birles(b.durum(id)); z.ayir(a.durum(id)); z.birles(a.durum(id))
  assert.deepEqual(z.notlar(),[])
  assert.ok(!JSON.stringify(z.durum(id)).includes('özel'))
})
test('Temizlenmiş yazı eski paketle dönmez, çevrimdışı yazı kopyasız kazanır',()=>{
  const vt=vtKur(),yerel=vtKur(),saat=saatKur(),d=defterAc({vt,yerel,saat,kimlik})
  const id=d.ekle({metin:'Eski',konu:'Ev',dalga:[20],sure:3})
  const eski=d.durum(id)
  d.sil([id])
  const silik=d.durum(id)
  saat.an+=31*86400000
  d.bakim()
  const temiz=d.durum(id)
  assert.deepEqual(temiz,{...silik,metin:'Silindi',mv:{},tv:silik.mv,konu:'Gelen Kutusu',renk:null,dalga:null,sure:null})
  for(const u of [eski,silik,temiz]) assert.equal(d.birles(u),false)
  assert.equal(d.birles({...silik,yv:{...silik.yv,tel:1}}),true)
  assert.deepEqual(d.durum(id),{...temiz,yv:{...silik.yv,tel:1}})
  d.birles({...eski,mv:{pc:1},metin:'Yeni',mz:eski.mz-1})
  assert.equal(d.not(id)?.metin,'Yeni')
  assert.equal(d.not(id)?.sil,false)
  assert.deepEqual(d.durum(id).mv,{...eski.mv,pc:1})
  assert.equal(d.notlar().length,1)
  assert.equal(d.birles(eski),false)
  vt.kapat()
  yerel.kapat()
})
