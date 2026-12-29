import { register } from 'node:module'
import { createHash,randomBytes } from 'node:crypto'
import { deflateSync } from 'node:zlib'
import assert from 'node:assert/strict'
import test,{type TestContext} from 'node:test'
import { readFileSync } from 'node:fs'
import { defterAc } from '../../cekirdek/defter.ts'
import { vtKur,kimlik,saatKur } from '../../cekirdek/testler/ortakB.ts'
import { sifre as node } from '../../cekirdek/testler/sifreNode.ts'
import { cevapla,Giris,kodB,kodOku } from '../../cekirdek/esit.ts'
import { drive } from './drive.ts'
import { DILLER } from '../dil/index.ts'

const veri=new Map<string,string>()
let olay=(h:string)=>{},durum='dogru',pencere='',kod='',yenile=0,sonra=0,dinleyen=0
const sahte={
  'expo-constants':"export default {expoConfig:{extra:{google:{ios:'test.apps.googleusercontent.com'}}}}",
  'react-native':"export const Platform={OS:'ios'},AppState=globalThis.sahte.olay",
  'expo':'export const requireOptionalNativeModule=()=>null',
  'expo-web-browser':'export const openAuthSessionAsync=globalThis.sahte.ac',
  'expo-secure-store':`export const WHEN_UNLOCKED_THIS_DEVICE_ONLY=1,getItem=k=>globalThis.sahte.veri.get(k)||null,
    getItemAsync=async k=>getItem(k),setItem=(k,v)=>globalThis.sahte.veri.set(k,v),
    deleteItemAsync=async k=>globalThis.sahte.veri.delete(k)`,
  'expo-crypto':"export {randomBytes as getRandomBytes} from 'node:crypto'",
  '@noble/ciphers/chacha.js':`export const chacha20poly1305=(k,n,e)=>({
    encrypt:b=>globalThis.sahte.node.kapat(k,n,b,e),decrypt:b=>globalThis.sahte.node.ac(k,n,b,e)})`,
  '@noble/hashes/sha2.js':'export const sha256=globalThis.sahte.node.sha256',
  '@noble/hashes/hkdf.js':'export const hkdf=(_, ...p)=>globalThis.sahte.node.hkdf(...p)',
  // Unzlib EOF ve sağlama hatalarını bildirmese de sarmalayıcı yakalamalı.
  fflate:`import {deflateSync,inflateRawSync} from 'node:zlib'
    export const zlibSync=deflateSync
    export class Unzlib {
      constructor(f){this.f=f; this.p=[]}
      push(b,son){this.p.push(b); if(son)this.f(inflateRawSync(Buffer.concat(this.p).subarray(2)),true)}
    }`
}
const url=(t:string)=>'data:text/javascript,'+encodeURIComponent(t)
register(url(`const moduller=${JSON.stringify(sahte)}
  export function resolve(ad,c,devam){
    if(Object.hasOwn(moduller,ad)) return {shortCircuit:true,url:'data:text/javascript,'+encodeURIComponent(moduller[ad])}
    return devam(ad,c)
  }`),import.meta.url)
Object.assign(globalThis,{sahte:{node,veri,
  olay:{currentState:'active',addEventListener(_:string,f:typeof olay){olay=f; dinleyen++; return {remove(){dinleyen--}}}},
  async ac(u:string,d:string){
    pencere=u
    const state=new URL(u).searchParams.get('state')
    return {type:'success',url:(durum==='adres'?'yanlis':d)+'?code=ornek&state='+(durum==='state'?'sahte':state)}
  }
}})
const {sifre}=await import('./sifre.ts')
const {anahtarDeposu}=await import('./anahtar.ts')
const google=await import('./google.ts')
const {esitleme:e,esitlemeKur}=await import('./esit.ts')
const defter=()=>defterAc({vt:vtKur(),yerel:vtKur(),saat:saatKur(),kimlik})
test('Sınırlı açma, her blok türü, fazlalık, eksiklik ve sağlama',()=>{
  for(const duz of [Buffer.alloc(0),Buffer.from('Kısa not'),Buffer.alloc(500000,1),randomBytes(70000),
    Buffer.from(Array.from({length:30000},(_,i)=>i%1234).join(' '))]){
    for(const level of [0,1,6,9] as const){
      const b=deflateSync(duz,{level})
      assert.ok(duz.equals(sifre.genislet(b,duz.length)))
      if(duz.length) assert.throws(()=>sifre.genislet(b,duz.length-1))
      assert.throws(()=>sifre.genislet(b.slice(0,-1),duz.length))
      assert.throws(()=>sifre.genislet(Buffer.concat([b,b.subarray(-4)]),duz.length))
      b[b.length-1]!^=1
      assert.throws(()=>sifre.genislet(b,duz.length))
    }
  }
})
test('Yeniden kurulumda eski anahtar silinir',async()=>{
  const d=defter(),a=await anahtarDeposu(d)
  a.yaz({ham:randomBytes(16),kasa:'a'.repeat(24)})
  assert.ok((await anahtarDeposu(d)).oku())
  assert.equal((await anahtarDeposu(defter())).oku(),null)
  assert.equal(veri.size,0)
})
const dosyalar=new Map<string,{id:string,name:string,createdTime:string,size:string,md5Checksum:string,b:Buffer}>()
const yanit=(o:unknown)=>new Response(JSON.stringify(o))
globalThis.fetch=async(ad,o)=>{
  assert.ok(!String(ad).endsWith('/revoke'),'İzin geri çekilirse öteki cihazlar da kopar')
  if(String(ad).endsWith('/token')){
    const p=new URLSearchParams(String(o?.body))
    if(p.has('refresh_token')) yenile++
    else kod=p.get('code_verifier')!
    return yanit({access_token:'test',refresh_token:'uzun',expires_in:3600})
  }
  if(o?.method==='POST'){
    const t=Buffer.from(o.body as ArrayBuffer),s=t.toString('latin1').split('\r\n')
    const b=t.subarray(t.indexOf('octet-stream\r\n\r\n')+16,t.length-s[0]!.length-6)
    const id=String(dosyalar.size+1),name=JSON.parse(s[3]!).name
    const d={id,name,createdTime:new Date().toISOString(),size:String(b.length),md5Checksum:createHash('md5').update(b).digest('hex'),b}
    dosyalar.set(id,d)
    return yanit(d)
  }
  if(String(ad).endsWith('?alt=media')) return new Response(new Uint8Array(dosyalar.get(new URL(String(ad)).pathname.split('/').at(-1)!)!.b))
  sonra++
  return yanit({files:[...dosyalar.values()]})
}
test('iOS state, dönüş yolu, PKCE, yenileme ve çıkış',async()=>{
  google.googleKur('kurulum')
  for(durum of ['state','adres']) await assert.rejects(google.gir(),Giris)
  durum='dogru'
  await google.gir()
  const p=new URL(pencere).searchParams
  assert.equal(p.get('scope'),'https://www.googleapis.com/auth/drive.appdata')
  assert.equal(p.get('redirect_uri'),'com.googleusercontent.apps.test:/oauth2redirect')
  assert.equal(p.get('code_challenge'),createHash('sha256').update(kod).digest('base64url'))
  await google.belirtec(false)
  assert.equal(yenile,0)
  await google.belirtec(true)
  assert.equal(yenile,1)
  await google.cik()
  await assert.rejects(google.belirtec(false),Giris)
})
const bekle=(n:number)=>new Promise<void>(r=>setTimeout(r,n))
test('Ekran yüzeyi, otomatik gönderim, arka plan, öne dönüş ve kapatma',async()=>{
  const d=defter()
  esitlemeKur(d)
  try {
    await e.ac()
    assert.equal(e.durum().hal,'tamam')
    assert.ok(e.kodGoster().yazi.startsWith('MISOLA:A:'))
    d.ekle({metin:'otomatik'})
    assert.equal(e.durum().bekleyen,1)
    await bekle(1700)
    assert.equal(e.durum().bekleyen,0)
    olay('background')
    const n=sonra
    d.ekle({metin:'sonra'})
    await e.simdi()
    assert.equal(sonra,n)
    olay('active')
    await bekle(100)
    assert.equal(e.durum().bekleyen,0)
    assert.deepEqual(e.cihazlar(),[d.cihaz])
  } finally {e.kapat()}
  assert.equal(e.durum().hal,'kapali')
})

test('Android kaynak denetimi, iptal ve pencere devri',()=>{
  const k=readFileSync(new URL('../../modules/misola-google/android/src/main/java/app/misola/google/MisolaGoogleModule.kt',import.meta.url),'utf8')
  assert.equal(k.match(/\.addOnCanceledListener/g)?.length,3)
  const al=k.slice(k.indexOf('AsyncFunction("belirtec")'),k.indexOf('OnActivityResult'))
  assert.match(al,/if \(!pencere\).*reddet\(p\)\s+reddet\(it\)/)
  assert.match(al,/istek = if .*istek \+ 1\s+bekleyen = p/)
  assert.match(k,/sonuc.requestCode == istek/)
})
const beklet=()=>new Promise<void>(r=>setImmediate(r))
async function baglan(t:TestContext){
  veri.clear(); dosyalar.clear()
  const d=defter()
  esitlemeKur(d)
  t.after(()=>{e.kapat(); olay('active')})
  assert.equal(await e.ac(),'tamam')
  return d
}
async function esles(t:TestContext){
  const d=await baglan(t),a=(await anahtarDeposu(d)).oku()!,kod=e.kodGoster().yazi
  e.kapat()
  const yeni=defter()
  esitlemeKur(yeni)
  assert.equal(await e.ac(),'kasaVar')
  return {a,kod,yeni}
}
test('Yeniden girişte boş hesaba not da kod yanıtı da yazılmaz',async t=>{
  const d=await baglan(t)
  dosyalar.clear()
  d.ekle({metin:'yerel'})
  await e.ac()
  assert.equal(e.durum().hal,'kasa')
  assert.equal(await e.kodOkundu(kodB(sifre).yazi,'ekle'),'kasa')
  assert.equal(e.durum().eslestir,0)
  assert.equal(dosyalar.size,0)
})
test('Bağlıyken saklı anahtar bulunamazsa boş hesapta kasa kurulmaz',async t=>{
  await baglan(t)
  veri.delete('misola.kasa')
  dosyalar.clear()
  await e.ac()
  assert.equal(dosyalar.size,0)
  assert.equal(e.durum().hal,'kasa')
})
test('Kasa uyarısı beş dilde de Google hesabını belirtir',()=>{
  for(const d of Object.values(DILLER)) assert.match(d.esitKasa,/Google/)
})
test('Eşlemeden vazgeçip başka hesap seçilebilir',async t=>{
  await esles(t)
  e.kodGoster()
  e.vazgec()
  assert.equal(e.durum().eslestir,0)
  assert.equal(veri.has('misola.google'),false)
  dosyalar.clear()
  assert.equal(await e.ac(),'tamam')
})
for(const yol of ['Elle','A koduyla']){
  test(yol+' katılırken vazgeçilirse anahtar kaydolmaz',async t=>{
    const {kod,yeni}=await esles(t)
    const oku=fetch
    t.mock.method(globalThis,'fetch',async(u:string,o:RequestInit)=>{
      const r=await oku(u,o)
      if(u.endsWith('?alt=media')) e.vazgec()
      return r
    })
    assert.equal(await (yol==='Elle'?e.anahtarYaz(kod.slice(9)):e.kodOkundu(kod,'katil')),'iptal')
    assert.equal(veri.has('misola.kasa'),false)
    assert.notEqual(yeni.bilgi('esit_acik'),'1')
  })
}
test('Giriş sırasında geri çıkınca geç gelen belirteç unutulur',async t=>{
  await baglan(t)
  e.kapat(); dosyalar.clear()
  const oku=fetch
  t.mock.method(globalThis,'fetch',async(u:string,o:RequestInit)=>{
    const r=await oku(u,o)
    if(u.endsWith('/token')) e.vazgec()
    return r
  })
  assert.equal(await e.ac(),'iptal')
  assert.equal(e.durum().mesgul,0)
  assert.equal(veri.has('misola.google'),false)
  assert.equal(dosyalar.size,0)
})
test('Yeniden girişte ekranı kapatmak eski bağlantıyı bozmaz',async t=>{
  await baglan(t)
  const a=e.anahtar(),eski=veri.get('misola.google'),n=yenile,oku=fetch
  t.mock.method(globalThis,'fetch',(u:string,o:RequestInit)=>{
    if(u.endsWith('/token')&&String(o.body).includes('authorization_code')){
      e.vazgec()
      return Promise.resolve(yanit({access_token:'yeni',refresh_token:'baska'}))
    }
    return oku(u,o)
  })
  assert.equal(await e.ac(),'iptal')
  await beklet()
  assert.equal(e.anahtar(),a)
  assert.equal(e.durum().acik,1)
  assert.equal(veri.get('misola.google'),eski)
  assert.equal(yenile,n)
})
test('Depo okunurken yeniden girişten vazgeçilirse eski bağlantı açılır',async t=>{
  const d=await baglan(t),a=e.anahtar()
  esitlemeKur(d)
  const p=e.ac()
  e.vazgec()
  assert.equal(await p,'iptal')
  await beklet()
  assert.equal(e.anahtar(),a)
  assert.equal(e.durum().hal,'tamam')
})
test('B kodu kaydedilince ekran kapansa ve silme sürse de ilk tur başlar',async t=>{
  const {a}=await esles(t)
  t.mock.timers.enable({apis:['setTimeout']})
  const b=e.kodGoster(),k=kodOku(b.yazi,sifre)
  assert.equal(k[0],'B')
  await cevapla(drive(fetch,google.belirtec),a.kasa,a.ham,k[1],k[2],sifre)
  const birak=e.dinle(()=>{if(e.durum().acik) b.kapat()})
  t.after(birak)
  const oku=fetch
  let siliniyor=false
  t.mock.method(globalThis,'fetch',(u:string,o:RequestInit)=>{
    if(o.method!=='DELETE') return oku(u,o)
    siliniyor=true
    return new Promise<Response>(()=>{})
  })
  t.mock.timers.tick(2000)
  await beklet()
  assert.equal(e.durum().hal,'tamam')
  assert.equal(e.durum().eslestir,0)
  assert.ok(siliniyor)
})
test('Kameranın açıldığı yön değişmez',async t=>{
  const {kod}=await esles(t)
  assert.equal(await e.kodOkundu(kod,'ekle'),'anahtar')
  assert.equal(await e.kodOkundu(kod,'katil'),'tamam')
  const b=kodB(sifre).yazi
  assert.equal(await e.kodOkundu(b,'katil'),'anahtar')
  assert.equal(dosyalar.size,1)
  assert.equal(await e.kodOkundu(b,'ekle'),'tamam')
})
test('İkinci kasa bağlıyken sürer, yeniden bağlanırken kod istenir',async t=>{
  await baglan(t)
  const ilk=dosyalar.get('1')!,kod=e.kodGoster().yazi,aday=veri.get('misola.kasa')!
  e.kapat(); dosyalar.clear()
  assert.equal(await e.ac(),'tamam')
  const eski=veri.get('misola.kasa')
  dosyalar.set('0',{...ilk,id:'0',createdTime:new Date(0).toISOString()})
  await e.ac()
  assert.equal(e.durum().hal,'iki')
  e.kapat()
  veri.set('misola.aday',aday)
  assert.equal(await e.ac(),'kasaVar')
  assert.equal(veri.get('misola.kasa'),eski)
  assert.equal(await e.kodOkundu(kod,'katil'),'tamam')
  e.kapat()
  assert.equal(await e.ac(),'tamam')
  assert.equal(e.kodGoster().yazi,kod)
})
test('Kota beklerken öne dönüş kalan süreyi yeniden kurar',async t=>{
  t.mock.timers.enable({apis:['Date','setTimeout'],now:Date.now()})
  await baglan(t)
  t.mock.method(globalThis,'fetch',async()=>new Response(null,{status:429,headers:{'Retry-After':'120'}}),{times:1})
  await e.simdi()
  assert.equal(e.durum().bekle,120)
  olay('background'); t.mock.timers.tick(10000); olay('active')
  t.mock.timers.tick(109999); await beklet()
  assert.equal(e.durum().hal,'bekle')
  t.mock.timers.tick(1); await beklet()
  assert.equal(e.durum().hal,'tamam')
})
for(const yol of ['elle bağlanırken','öne dönerken']){
  test('Depo açılınca '+yol+' bir kez kurulur',async t=>{
    const d=await baglan(t)
    const oku=veri.get.bind(veri)
    let kilit=true,n=0
    t.mock.method(veri,'get',(k:string)=>{
      if(k==='misola.aday'){n++; if(kilit) throw new Error()}
      return oku(k)
    })
    esitlemeKur(d); await beklet()
    assert.equal(e.durum().hal,'anahtar')
    kilit=false
    if(yol==='elle bağlanırken') await e.ac()
    else {olay('active'); olay('active'); await beklet()}
    assert.equal(e.durum().hal,'tamam')
    olay('active'); await beklet()
    await e.ac()
    assert.equal(n,2)
    assert.equal(dinleyen,1)
  })
}
