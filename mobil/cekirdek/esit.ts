import { durumDogrula, type Defter, type Durum, type Sira } from './defter.ts'
import type { Saat } from './temel.ts'

type B = Uint8Array
export interface Sifre {
  sha256(b:B):B
  hkdf(ham:B,tuz:B,bilgi:B,boy:number):B
  kapat(k:B,n:B,duz:B,ek:B):B
  ac(k:B,n:B,b:B,ek:B):B|null
  sik(b:B):B
  genislet(b:B,en:number):B
  rasgele(n:number):B
}
export type Dosya = {kimlik:string,ad:string,boy:number,an:string}
export interface Yer {
  liste():Promise<Dosya[]>
  oku(d:Dosya,en:number):Promise<B>
  yaz(ad:string,b:B):Promise<Dosya>
  sil(d:Dosya):Promise<void>
}
export type Anahtar = {kasa:string,ham:B}
export interface Depo {
  oku():Anahtar|null
  yaz(a:Anahtar):void
  adayOku?():Anahtar|null
  adayYaz?(a:Anahtar|null):void
}
export class Giris extends Error {}
export class Dolu extends Error {}
export class Bekle extends Error {
  sn:number
  constructor(sn:number){super(); this.sn=sn}
}
export class AnahtarYanlis extends Error {}
export class KasaVar extends Error {}
export class KasaYok extends Error {}
export class Iptal extends Error {}
export class Bozuk extends Error {}
export type Hal = 'kapali'|'yok'|'giris'|'dolu'|'bekle'|'anahtar'|'kasa'|'iki'|'bozuk'|'tamam'
export type EsitDurum = {hal:Hal,son:number,bekleyen:number,bozuk:number,bekle:number,acik:0|1}
export function hata(e:unknown):Hal {
  return e instanceof Giris?'giris':e instanceof Dolu?'dolu':e instanceof Bekle?'bekle':
    e instanceof AnahtarYanlis?'anahtar':e instanceof KasaVar||e instanceof KasaYok?'kasa':e instanceof Bozuk?'bozuk':'yok'
}

const utf = (t:string)=>new TextEncoder().encode(t)
const json = (x:unknown)=>utf(JSON.stringify(x))
function oku(b:B) {
  try {return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(b))}
  catch {throw new Bozuk()}
}
function ekle(...l:B[]) {
  const b=new Uint8Array(l.reduce((n,x)=>n+x.length,0))
  let i=0
  for(const x of l){b.set(x,i); i+=x.length}
  return b
}
export const hex = (b:B)=>Array.from(b,n=>n.toString(16).padStart(2,'0')).join('')
export function bayt(t:string,n:number) {
  if(typeof t!=='string'||t.length!==n*2||/[^0-9a-f]/i.test(t)) throw new Bozuk()
  return Uint8Array.from(t.match(/../g)!,x=>parseInt(x,16))
}
const alfabe='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
export function base32(b:B) {
  let t='',x=0,n=0
  for(const v of b){
    x=x<<8|v; n+=8
    while(n>=5){n-=5; t+=alfabe[x>>>n&31]}
  }
  return n?t+alfabe[x<<(5-n)&31]:t
}
export function base32Oku(t:string) {
  const b=new Uint8Array(t.length*5>>3)
  let x=0,n=0,i=0
  for(const c of t){
    const v=alfabe.indexOf(c)
    if(v<0) throw new AnahtarYanlis()
    x=x<<5|v; n+=5
    if(n>=8){n-=8; b[i++]=x>>>n}
  }
  if(base32(b)!==t) throw new AnahtarYanlis()
  return b
}
const misola=utf('misola')
export function anahtarYaz(ham:B,s:Sifre) {
  if(ham.length!==16) throw new AnahtarYanlis()
  return base32(ekle(ham,s.sha256(ekle(misola,ham)).subarray(0,4))).match(/..../g)!.join('-')
}
export function anahtarOku(t:string,s:Sifre) {
  t=t.replace(/[\s-]/g,'').toUpperCase().replace(/0/g,'O').replace(/1/g,'I').replace(/8/g,'B')
  if(t.length!==32) throw new AnahtarYanlis()
  const ham=base32Oku(t).slice(0,16)
  if(anahtarYaz(ham,s).replace(/-/g,'')!==t) throw new AnahtarYanlis()
  return ham
}
export const kodA=(ham:B,s:Sifre)=>'MISOLA:A:'+anahtarYaz(ham,s).replace(/-/g,'')
export function kodOku(t:string,s:Sifre):['A',B]|['B',B,B] {
  if(/^MISOLA:A:[A-Z2-7]{32}$/.test(t)) return ['A',anahtarOku(t.slice(9),s)]
  if(!/^MISOLA:B:[A-Z2-7]{64}$/.test(t)) throw new AnahtarYanlis()
  const b=base32Oku(t.slice(9))
  return ['B',b.slice(0,8),b.slice(8)]
}
const esAd=(sid:B)=>'es-'+hex(sid)+'.json'
const esEk=(kasa:string)=>utf('misola eslesme|'+kasa)
const gecerli=(x:unknown):x is string=>typeof x==='string'&&/^[a-f0-9]{24}$/.test(x)
export async function cevapla(yer:Yer,kasa:string,ham:B,sid:B,k:B,s:Sifre) {
  if(!gecerli(kasa)||ham.length!==16||sid.length!==8||k.length!==32) throw new AnahtarYanlis()
  const n=s.rasgele(12),b=s.kapat(k,n,ham,esEk(kasa))
  await yer.yaz(esAd(sid),json({surum:1,kasa,n:hex(n),b:hex(b)}))
}
export function kodB(s:Sifre,simdi=Date.now) {
  const sid=s.rasgele(8),k=s.rasgele(32),bitis=simdi()+300000
  return {yazi:'MISOLA:B:'+base32(ekle(sid,k)),bitis,
    async dene(yer:Yer,katil?:(ham:B,kasa:string)=>Promise<void>,canli=()=>true,guncel=canli):Promise<B|null>{
      const bak=()=>{if(!canli()||simdi()>=bitis) throw new Iptal()}
      bak()
      for(const d of await yer.liste()){
        if(d.ad!==esAd(sid)||d.boy>4096) continue
        bak()
        let ham:B|null,kasa:string
        try {
          const o=oku(await yer.oku(d,4096))
          if(o?.surum!==1||!gecerli(o.kasa)) continue
          kasa=o.kasa
          ham=s.ac(k,bayt(o.n,12),bayt(o.b,32),esEk(kasa))
        } catch(e){if(e instanceof Bozuk) continue; throw e}
        if(ham?.length!==16) continue
        bak()
        if(katil){
          await katil(ham,kasa)
          if(guncel()) void yer.sil(d).catch(()=>{})
        }
        return ham
      }
      return null
    }}
}

const EN=64<<20, PARTI=1<<20, BAS=utf('MIS1')
const paket=/^([a-z0-9][a-z0-9-]{0,39})\/(\d{8}-[a-f0-9]{12})\.mis$/
const kok=(a:Anahtar,s:Sifre)=>s.hkdf(a.ham,utf(a.kasa),utf('misola notlar'),32)
const ek=(a:Anahtar,ad:string)=>utf('misola1|'+a.kasa+'|'+ad)
export function sar(a:Anahtar,ad:string,l:Durum[],s:Sifre) {
  const n=s.rasgele(12)
  return ekle(BAS,n,s.kapat(kok(a,s),n,s.sik(json({surum:1,notlar:l})),ek(a,ad)))
}
export function coz(a:Anahtar,ad:string,b:B,s:Sifre):Durum[] {
  if(b.length<32||b.length>EN||BAS.some((x,i)=>x!==b[i])) throw new Bozuk()
  const z=s.ac(kok(a,s),b.subarray(4,16),b.subarray(16),ek(a,ad))
  if(!z) throw new Bozuk()
  try {
    const o=oku(s.genislet(z,EN))
    if(o?.surum!==1||!Array.isArray(o.notlar)) throw new Bozuk()
    return o.notlar.map(durumDogrula)
  } catch {throw new Bozuk()}
}
export function dene(b:B,ham:B,s:Sifre) {
  const o=oku(b)
  if(o?.surum!==1||!gecerli(o.kasa)) throw new Bozuk()
  const kasa:string=o.kasa,v=bayt(o.dene,34)
  const duz=s.ac(kok({kasa,ham},s),v.subarray(0,12),v.subarray(12),utf(kasa))
  return duz&&hex(duz)===hex(misola)?kasa:null
}
const sirala=(a:string,b:string)=>a<b?-1:a>b?1:0
const kasalar=(l:Dosya[])=>l.filter(x=>x.ad==='kasa.json').sort((a,b)=>sirala(a.an,b.an)||sirala(a.kimlik,b.kimlik))
const nefes=()=>new Promise<void>(r=>setTimeout(r,0))
type Toplama={cihaz:string,an:number,yeni:Dosya[],eski:Dosya[]}
type Secenek={defter:Defter,yer:Yer,sifre:Sifre,depo:Depo,saat:Pick<Saat,'simdi'>,haber?:()=>void}

export function esitYap({defter:d,yer,sifre:s,depo,saat,haber}:Secenek) {
  let nesil=0,ana:Anahtar|null=null,tekrar=false,is:Promise<Hal>|null=null
  let hal:Hal='kapali',son=0,bekle=0,cihazlar:string[]=[]
  const bozuk=new Map<string,number>(),dinleyen=new Set<()=>void>()
  const durum=():EsitDurum=>({hal,son,bekle,bekleyen:d.say(),bozuk:bozuk.size,acik:ana?1:0})
  function bildir(h:Hal,sn=0){
    hal=h; bekle=sn
    haber?.()
    for(const f of dinleyen) f()
  }
  function bak(g:number){if(g!==nesil) throw new Iptal()}
  function sifirla(){
    ana=null; is=null; tekrar=false; son=0; bozuk.clear(); cihazlar=[]
    hal='kapali'; bekle=0
    return ++nesil
  }
  const kume=(ad:string)=>new Set<string>(JSON.parse(d.bilgi(ad)||'[]'))
  function bagla(a:Anahtar){
    const eski=d.bilgi('kasa')
    if(eski!==a.kasa) d.toplu(()=>{
      const l=d.tumu(),haric=kume('esit_haric'),bilen=kume('kasa:'+a.kasa)
      if(eski) d.bilgi('kasa:'+eski,JSON.stringify(l.filter(x=>!haric.has(x.id)).map(x=>x.id)))
      const dis:string[]=[],sade:string[]=[],sira:string[]=[]
      for(const {id,sil} of l){
        if(sil&&!bilen.has(id)) dis.push(id)
        else {sira.push(id); if(sil) sade.push(id)}
      }
      d.bilgi('esit_sil','')
      d.bilgi('esit_haric',JSON.stringify(dis))
      d.yazisizYap(sade)
      d.sirayiKur(sira)
      d.bilgi('kasa',a.kasa)
    })
    ana=a
    bildir('bekle')
  }
  function ac(){
    sifirla()
    if(d.bilgi('esit_acik')==='0') return bildir('kapali')
    try {
      const a=depo.oku()
      if(a) bagla(a)
      else bildir(d.bilgi('esit_acik')==='1'?'anahtar':'kapali')
    } catch {bildir('anahtar')}
  }
  function birak(){
    sifirla()
    d.bilgi('esit_acik','0')
    bildir('kapali')
  }
  function sakla(a:Anahtar){
    depo.yaz(a)
    d.bilgi('esit_acik','1')
    bagla(a)
    depo.adayYaz?.(null)
  }
  let aday:Anahtar|null=null
  async function kur(sakli?:Anahtar|null){
    const g=sifirla(),l=await yer.liste()
    bak(g)
    const mevcut=kasalar(l)
    if(mevcut.length){
      for(const a of [sakli,aday??depo.adayOku?.()]){
        if(!a) continue
        const bulunan=await bul(g,mevcut,a.ham,a.kasa)
        bak(g)
        if(!bulunan) continue
        if(bulunan.i!==0) throw new KasaVar()
        sakla(a)
        aday=null
        return anahtarYaz(a.ham,s)
      }
      throw new KasaVar()
    }
    const ham=s.rasgele(16),kasa=hex(s.rasgele(12)),n=s.rasgele(12)
    const v=ekle(n,s.kapat(kok({ham,kasa},s),n,misola,utf(kasa)))
    // Yanıt kaybolursa bir sonraki listede kendi kasamızı tanıyabilelim.
    aday={ham,kasa}
    depo.adayYaz?.(aday)
    const kendi=await yer.yaz('kasa.json',json({surum:1,kasa,dene:hex(v)}))
    bak(g)
    const k=kasalar(await yer.liste())
    bak(g)
    if(!k.some(x=>x.kimlik===kendi.kimlik)) throw new Error()
    if(k[0]!.kimlik!==kendi.kimlik){
      await yer.sil(kendi)
      bak(g)
      aday=null
      depo.adayYaz?.(null)
      throw new KasaVar()
    }
    if(await bul(g,k,ham,kasa)===null) throw new Bozuk()
    bak(g)
    sakla({ham,kasa})
    aday=null
    return anahtarYaz(ham,s)
  }
  async function bul(g:number,k:Dosya[],ham:B,aranan?:string){
    for(const [i,x] of k.entries()){
      bak(g)
      if(x.boy>4096) continue
      try {
        const kasa=dene(await yer.oku(x,4096),ham,s)
        bak(g)
        if(kasa&&(!aranan||kasa===aranan)) return {kasa,i}
      } catch(e){if(!(e instanceof Bozuk)) throw e}
    }
    return null
  }
  async function dogrula(g:number,a:Anahtar){
    const l=await yer.liste()
    bak(g)
    const k=await bul(g,kasalar(l),a.ham,a.kasa)
    bak(g)
    if(!k) throw new KasaYok()
    return {l,i:k.i}
  }
  async function katil(ham:B,aranan?:string,canli=()=>true){
    if(ham.length!==16) throw new AnahtarYanlis()
    const g=sifirla(),k=kasalar(await yer.liste())
    bak(g)
    const a=await bul(g,k,ham,aranan)
    bak(g)
    if(!canli()) throw new Iptal()
    if(!a) throw new AnahtarYanlis()
    sakla({ham:ham.slice(),kasa:a.kasa})
    aday=null
  }
  /** Dışlanan not bu kasada da varmış: artık dışlanmaz. Silindiği bildirilir ama başka kasada yazılanı gitmez. */
  function biliyor(id:string){
    const haric=kume('esit_haric')
    if(!haric.delete(id)) return false
    d.bilgi('esit_haric',JSON.stringify([...haric]))
    d.yazisizYap([id],true)
    return true
  }
  async function al(g:number,a:Anahtar,l:Dosya[]){
    const islenen=d.islenen(),varlar=new Set(l.map(x=>x.kimlik))
    for(const id of bozuk.keys()) if(!varlar.has(id)) bozuk.delete(id)
    const adlar=new Set<string>(),cift=new Set<string>()
    for(const x of l){
      if(adlar.has(x.ad)) cift.add(x.ad)
      adlar.add(x.ad)
    }
    const yeni=l.filter(x=>{
      const ad=a.kasa+'/'+x.ad.slice(0,-4)
      return bozuk.has(x.kimlik)||!islenen.has(cift.has(x.ad)?ad+'/'+x.kimlik:ad)
    })
    const adOf=(x:Dosya)=>x.ad.split('/')[1]!
    yeni.sort((x,y)=>sirala(adOf(x),adOf(y))||sirala(x.ad,y.ad)||sirala(x.kimlik,y.kimlik))
    for(const x of yeni){
      await nefes(); bak(g)
      const ad=x.ad.slice(0,-4),c=ad.split('/')[0]!
      let notlar:Durum[]
      try {
        if(x.boy>EN) throw new Bozuk()
        notlar=coz(a,ad,await yer.oku(x,EN),s)
      } catch(e){
        bak(g)
        if(!(e instanceof Bozuk)) throw e
        if(!bozuk.has(x.kimlik)) bozuk.set(x.kimlik,saat.simdi())
        continue
      }
      bak(g)
      const bilinen=islenen.has(a.kasa+'/'+ad)
      const benim=!bilinen&&d.kimlikler.includes(c)
      if(!bilinen&&c===d.cihaz) d.yeniCihaz()
      for(const [i,u] of notlar.entries()){
        if(i&&i%100===0) await nefes()
        bak(g)
        d.toplu(()=>{                                     // yarıda kesilirse not baştan işlenir
          const yeni=biliyor(u.id)
          if(benim) d.ayir(u)
          d.birles(u)
          if(yeni&&d.durum(u.id).sil) d.sirayaKoy(u.id)
        })
      }
      bak(g)
      d.isle(a.kasa+'/'+ad)
      if(cift.has(x.ad)) d.isle(a.kasa+'/'+ad+'/'+x.kimlik)
      bozuk.delete(x.kimlik)
    }
  }
  function* paketle(l:Sira[]){
    let parti:Durum[]=[],sira:Sira[]=[],boy=24
    for(const r of l){
      const u=d.durum(r.id)
      const n=json(u).length
      if(n>4<<20) continue
      if(parti.length&&(parti.length>=200||boy+n+1>PARTI)){
        yield {parti,sira}
        parti=[]; sira=[]; boy=24
      }
      parti.push(u); sira.push(r); boy+=n+1
    }
    if(parti.length) yield {parti,sira}
  }
  async function yaz(g:number,a:Anahtar,l:Durum[]){
    bak(g)
    const no=Number(d.bilgi('esit_no')||0)+1
    const ad=d.cihaz+'/'+String(no).padStart(8,'0')+'-'+hex(s.rasgele(6))
    const b=sar(a,ad,l,s)
    d.toplu(()=>{d.bilgi('esit_no',String(no)); d.isle(a.kasa+'/'+ad)})
    const x=await yer.yaz(ad+'.mis',b)
    bak(g)
    return x
  }
  async function ver(g:number,a:Anahtar,l:Dosya[]){
    const haric=kume('esit_haric')
    for(const {parti,sira} of paketle(d.siradakiler(-1))){
      l.push(await yaz(g,a,parti))
      bak(g)
      if(sira.map(r=>haric.delete(r.id)).some(Boolean)) d.bilgi('esit_haric',JSON.stringify([...haric]))
      d.onayla(sira)
      await nefes(); bak(g)
    }
  }
  async function topla(g:number,a:Anahtar,l:Dosya[]){
    const cihaz=d.cihaz,bek:Toplama|null=JSON.parse(d.bilgi('esit_sil')||'null')
    if(bek?.cihaz===cihaz){
      if(saat.simdi()-bek.an<7*86400000) return
      const varlar=new Map(l.map(x=>[x.kimlik,x]))
      for(const y of bek.yeni){
        await nefes(); bak(g)
        const x=varlar.get(y.kimlik)
        if(x?.ad!==y.ad){d.bilgi('esit_sil',''); return}
        if(!coz(a,x.ad.slice(0,-4),await yer.oku(x,EN),s).length) throw new Bozuk()
      }
      bak(g)
      if(!bek.yeni.length) return
      for(const x of bek.eski){
        bak(g)
        const dosya=varlar.get(x.kimlik)
        if(dosya?.ad===x.ad) await yer.sil(dosya)
      }
      bak(g)
      d.bilgi('esit_sil','')
      return
    }
    const eski=l.filter(x=>x.ad.startsWith(cihaz+'/'))
    if(eski.length<=100) return
    const haric=kume('esit_haric'),idler=d.tumu().filter(x=>!haric.has(x.id)).map(({id})=>({id,no:0}))
    if(!idler.length||Math.ceil(idler.length/200)>=eski.length) return
    // Sığmayan tek bir not varsa her turda yarım kopya üretmeyelim.
    let adet=0,blok=0
    for(const {parti} of paketle(idler)){
      if(++blok>=eski.length) return
      adet+=parti.length
      await nefes(); bak(g)
    }
    if(adet!==idler.length) return
    const yeni:Dosya[]=[]
    let n=0
    for(const {parti} of paketle(idler)){
      yeni.push(await yaz(g,a,parti))
      n+=parti.length
      await nefes(); bak(g)
    }
    if(n&&n===idler.length&&yeni.length<eski.length)
      d.bilgi('esit_sil',JSON.stringify({cihaz,an:saat.simdi(),eski,yeni}))
  }
  async function don(g:number,a:Anahtar):Promise<Hal>{
    do {
      tekrar=false
      try {
        const {l,i}=await dogrula(g,a)
        bak(g)
        const p=l.filter(x=>paket.test(x.ad))
        cihazlar=[...new Set([d.cihaz,...p.map(x=>x.ad.split('/')[0]!)])].sort()
        await al(g,a,p); bak(g)
        await ver(g,a,p); bak(g)
        if(!bozuk.size){
          await topla(g,a,p); bak(g)
          for(const x of l) if(/^es-[a-f0-9]{16}\.json$/.test(x.ad)&&saat.simdi()-Date.parse(x.an)>3600000){
            await yer.sil(x); bak(g)
          }
        }
        son=saat.simdi()
        bildir(i?'iki':[...bozuk.values()].some(t=>son-t>120000)?'bozuk':'tamam')
      } catch(e){
        if(g!==nesil) break
        bildir(hata(e),e instanceof Bekle?e.sn:0)
        if(e instanceof Bekle) break
      }
    } while(g===nesil&&tekrar)
    return hal
  }
  function tur(){
    if(!ana) return Promise.resolve(hal)
    if(is){tekrar=true; return is}
    const g=nesil
    is=don(g,ana).finally(()=>{if(g===nesil) is=null})
    return is
  }
  return {ac,kur,katil,birak,tur,durum,iptal:()=>{sifirla()},cihazlar:()=>[...cihazlar],
    dinle(f:()=>void){dinleyen.add(f); return ()=>{dinleyen.delete(f)}},
    anahtar(){return ana?anahtarYaz(ana.ham,s):null},
    async cevap(sid:B,k:B){
      const g=nesil,a=ana
      if(!a) throw new AnahtarYanlis()
      await dogrula(g,a)
      bak(g)
      await cevapla(yer,a.kasa,a.ham,sid,k,s)
    }}
}
