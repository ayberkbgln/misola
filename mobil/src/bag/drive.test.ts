import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { drive,md5 } from './drive.ts'
import { Giris,Bekle,Dolu } from '../../cekirdek/esit.ts'

const b=Uint8Array.of(1,2,3),f={id:'d',name:'kasa.json',size:'3',createdTime:'2026-01-01T00:00:00Z',md5Checksum:md5(b)}
const sayfa={files:[f]}
const yanit=(o:unknown,status=200,h={})=>new Response(JSON.stringify(o),{status,headers:h})
function kur(...l:Response[]){
  const zorla:boolean[]=[],istek:RequestInit[]=[],url:string[]=[]
  const yer=drive(async(u,o)=>{
    url.push(String(u)); istek.push(o!)
    if(!l.length) throw Error('kayip')
    return l.shift()!
  },async z=>{zorla.push(z); return 'deneme'})
  return {yer,zorla,istek,url}
}
test('Sayfalama, aynı ad, indirme, silinmiş dosya',async()=>{
  const {yer,url,istek}=kur(yanit({...sayfa,nextPageToken:'x+'}),yanit({files:[{...f,id:'e'}]}),new Response(b),yanit({},404))
  const l=await yer.liste()
  assert.deepEqual(l.map(x=>x.kimlik),['d','e'])
  assert.match(url[1]!,/pageToken=x%2B/)
  await assert.rejects(yer.oku(l[0]!,2))
  assert.deepEqual(await yer.oku(l[0]!,3),b)
  await yer.sil(l[1]!)
  assert.equal(istek[3]!.method,'DELETE')
  assert.ok(istek.every(i=>i.redirect==='error'&&i.signal))
})
test('Eksik, döngüye giren, kopan liste',async()=>{
  const ilk=()=>yanit({...sayfa,nextPageToken:'x'})
  for(const l of [[ilk()],[ilk(),ilk()],[yanit({})],[yanit({...sayfa,incompleteSearch:true})],[ilk(),yanit({},500)]])
    await assert.rejects(kur(...l).yer.liste())
})
test('401 yalnız bir yenileme, 403 nedenleri, 429 ve 5xx',async()=>{
  const red=()=>yanit({},401),k=kur(red(),yanit(sayfa))
  await k.yer.liste()
  assert.deepEqual(k.zorla,[false,true])
  await assert.rejects(kur(red(),red()).yer.liste(),Giris)
  for(const [reason,hata] of [['rateLimitExceeded',Bekle],['userRateLimitExceeded',Bekle],
    ['storageQuotaExceeded',Dolu],['forbidden',Giris]] as const)
    await assert.rejects(kur(yanit({error:{errors:[{reason}]}},403)).yer.liste(),hata)
  for(const kod of [429,500,503])
    await assert.rejects(kur(yanit({},kod,{'Retry-After':'42'})).yer.liste(),{sn:42})
})
test('Multipart, MD5, kayıp yanıt tekrar gönderilmez',async()=>{
  for(const n of [0,3,55,56,64,4097]){
    const x=new Uint8Array(n).fill(213)
    assert.equal(md5(x),createHash('md5').update(x).digest('hex'))
  }
  const {yer,istek}=kur(yanit(f),yanit({...f,md5Checksum:'eksik'}))
  await yer.yaz(f.name,b)
  assert.match(Buffer.from(istek[0]!.body as ArrayBuffer).toString(),/"parents":\["appDataFolder"\]/)
  await assert.rejects(yer.yaz(f.name,b))
  await assert.rejects(yer.yaz(f.name,b))
  assert.equal(istek.length,3)
})
test('Hesap değişince bekleyen belirteçle istek çıkmaz',async()=>{
  const {yer,istek}=kur()
  const p=yer.yaz('a',b)
  yer.iptal()
  await assert.rejects(p)
  assert.equal(istek.length,0)
})
test('Yirmi saniye sınırı, yönlendirme ve üst üste kota yanıtları',async t=>{
  t.mock.timers.enable({apis:['setTimeout']})
  const yer=drive((_,o)=>new Promise((_,red)=>{
    o!.signal!.addEventListener('abort',()=>red(new Error()))
  }),async()=>'deneme')
  const p=yer.liste()
  await Promise.resolve()
  t.mock.timers.tick(20000)
  await assert.rejects(p)
  await assert.rejects(kur(yanit({},302)).yer.liste())
  const k=kur(...Array.from({length:10},()=>yanit({},429)))
  for(let i=1;i<=10;i++) await assert.rejects(k.yer.liste(),x=>
    x instanceof Bekle&&x.sn>=Math.min(2**i,300)&&x.sn<=300)
})
