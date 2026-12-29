import { Bekle,Bozuk,Dolu,Giris,Iptal,hex,type Dosya,type Yer } from '../../cekirdek/esit.ts'

// Yalnız Drive'ın aktarım sağlaması için.
const sabit=Array.from({length:64},(_,i)=>Math.floor(Math.abs(Math.sin(i+1))*4294967296))
const kay=[7,12,17,22,5,9,14,20,4,11,16,23,6,10,15,21]
export function md5(b:Uint8Array){
  const t=new Uint8Array(Math.ceil((b.length+9)/64)*64),w=new DataView(t.buffer)
  t.set(b); t[b.length]=128
  w.setUint32(t.length-8,b.length*8,true)
  w.setUint32(t.length-4,b.length>>>29,true)
  let a=0x67452301,x=0xefcdab89,y=0x98badcfe,z=0x10325476
  for(let i=0;i<t.length;i+=64){
    const A=a,X=x,Y=y,Z=z
    for(let j=0;j<64;j++){
      const f=j<16?x&y|~x&z:j<32?z&x|~z&y:j<48?x^y^z:y^(x|~z)
      const k=(j<16?j:j<32?5*j+1:j<48?3*j+5:7*j)&15
      const h=a+f+sabit[j]!+w.getUint32(i+4*k,true),s=kay[(j>>4)*4+j%4]!
      a=z; z=y; y=x; x=x+((h<<s)|(h>>>(32-s)))|0
    }
    a=a+A|0; x=x+X|0; y=y+Y|0; z=z+Z|0
  }
  ;[a,x,y,z].forEach((v,i)=>w.setUint32(4*i,v,true))
  return hex(t.subarray(0,16))
}
const alan='id,name,size,md5Checksum,createdTime'
const yol='/drive/v3/files'
function dosya(o:Record<string,string>):Dosya{
  if(!o?.id||!/^[a-zA-Z0-9_-]+$/.test(o.id)||typeof o.name!=='string'||!o.createdTime||
    !Number.isFinite(Date.parse(o.createdTime))||!/^\d+$/.test(o.size!)||!Number.isSafeInteger(+o.size!)) throw new Error()
  return {ad:o.name,kimlik:o.id,boy:+o.size!,an:o.createdTime}
}
export function drive(fetcher:typeof fetch,belirtec:(zorla:boolean)=>Promise<string>){
  let nesil=0
  const hatalar=new Map<string,number>()
  const istekler=new Set<AbortController>()
  function iptal(){
    nesil++
    hatalar.clear()
    for(const c of istekler) c.abort()
  }
  async function iste<T>(g:number,adres:string,ayar:RequestInit,oku:(r:Response)=>Promise<T>):Promise<T>{
    const tur=ayar.method??(adres.startsWith(yol+'?')?'liste':'oku')
    for(const zorla of [false,true]){
      if(g!==nesil) throw new Iptal()
      const t=await belirtec(zorla)
      if(g!==nesil) throw new Iptal()
      const c=new AbortController(),sure=setTimeout(()=>c.abort(),20000)
      istekler.add(c)
      try {
        const r=await fetcher('https://www.googleapis.com'+adres,{...ayar,redirect:'error',signal:c.signal,
          headers:{...ayar.headers,Authorization:'Bearer '+t}})
        if(g!==nesil) throw new Iptal()
        if(r.redirected||r.status>=300&&r.status<400) throw new Error()
        if(r.status===401) continue
        let neden=''
        if(r.status===403){
          try {neden=(await r.json()).error.errors[0].reason} catch {}
          if(neden==='storageQuotaExceeded') throw new Dolu()
          if(!['userRateLimitExceeded','rateLimitExceeded'].includes(neden)) throw new Giris()
        }
        if(r.status===403||r.status===429||r.status>=500){
          const h=r.headers.get('Retry-After'),sn=h?(/^\d+$/.test(h)?Number(h):(Date.parse(h)-Date.now())/1000):NaN
          const sira=Math.min((hatalar.get(tur)??0)+1,9)
          hatalar.set(tur,sira)
          throw new Bekle(Math.min(300,Math.ceil(Number.isFinite(sn)?Math.max(1,sn):2**sira*(1+Math.random()/4))))
        }
        if(!r.ok&&!(r.status===404&&ayar.method==='DELETE')) throw new Error()
        const o=await oku(r)
        if(c.signal.aborted||g!==nesil) throw new Iptal()
        hatalar.delete(tur)
        return o
      } catch(e){
        if(e instanceof Bekle||e instanceof Giris||e instanceof Dolu||e instanceof Bozuk||e instanceof Iptal) throw e
        throw new Error()
      } finally {clearTimeout(sure); istekler.delete(c)}
    }
    throw new Giris()
  }
  const yer:Yer & {iptal:()=>void}={
    iptal,
    async liste(){
      const g=nesil,l:Dosya[]=[],sayfalar=new Set<string>(),idler=new Set<string>()
      let sayfa=''
      do {
        const u=yol+'?spaces=appDataFolder&pageSize=1000&fields=nextPageToken,incompleteSearch,files('+alan+')'+
          (sayfa?'&pageToken='+encodeURIComponent(sayfa):'')
        const o=await iste(g,u,{},r=>r.json())
        if(o?.incompleteSearch||!Array.isArray(o?.files)) throw new Error()
        for(const f of o.files){
          const d=dosya(f)
          if(idler.has(d.kimlik)) throw new Error()
          idler.add(d.kimlik)
          l.push(d)
        }
        sayfa=o.nextPageToken??''
        if(typeof sayfa!=='string'||sayfalar.has(sayfa)) throw new Error()
        sayfalar.add(sayfa)
      } while(sayfa)
      return l
    },
    async oku(d,en){
      if(d.boy>en) throw new Bozuk()
      return iste(nesil,yol+'/'+encodeURIComponent(d.kimlik)+'?alt=media',{},async r=>{
        if(Number(r.headers.get('content-length'))>en) throw new Bozuk()
        const b=new Uint8Array(await r.arrayBuffer())
        if(b.length>en||b.length!==d.boy) throw new Bozuk()
        return b
      })
    },
    async yaz(ad,b){
      const oz=md5(b),sinir='misola_'+oz,ayrac='--'+sinir,utf=new TextEncoder()
      const bas=utf.encode(ayrac+'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'+
        JSON.stringify({name:ad,parents:['appDataFolder']})+'\r\n'+ayrac+'\r\nContent-Type: application/octet-stream\r\n\r\n')
      const son=utf.encode('\r\n'+ayrac+'--\r\n'),govde=new Uint8Array(bas.length+b.length+son.length)
      if(govde.length>5000000) throw new Error()
      govde.set(bas); govde.set(b,bas.length); govde.set(son,bas.length+b.length)
      const o=await iste(nesil,'/upload'+yol+'?uploadType=multipart&fields='+alan,{method:'POST',
        headers:{'Content-Type':'multipart/related; boundary='+sinir},body:govde.buffer},r=>r.json())
      const d=dosya(o)
      if(d.ad!==ad||d.boy!==b.length||o.md5Checksum!==oz) throw new Error()
      return d
    },
    async sil(d){
      await iste(nesil,yol+'/'+encodeURIComponent(d.kimlik),{method:'DELETE'},async()=>{})
    }}
  return yer
}
