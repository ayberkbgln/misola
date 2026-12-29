import { createCipheriv,createDecipheriv,createHash,hkdfSync,randomBytes } from 'node:crypto'
import { deflateSync,inflateSync } from 'node:zlib'
import type { Sifre } from '../esit.ts'

export const sifre:Sifre={
  sha256:b=>createHash('sha256').update(b).digest(),
  hkdf:(ham,tuz,bilgi,boy)=>new Uint8Array(hkdfSync('sha256',ham,tuz,bilgi,boy)),
  kapat(k,n,duz,ek){
    const c=createCipheriv('chacha20-poly1305',k,n,{authTagLength:16})
    c.setAAD(ek,{plaintextLength:duz.length})
    return Buffer.concat([c.update(duz),c.final(),c.getAuthTag()])
  },
  ac(k,n,b,ek){
    try {
      const c=createDecipheriv('chacha20-poly1305',k,n,{authTagLength:16})
      c.setAAD(ek,{plaintextLength:b.length-16})
      c.setAuthTag(b.subarray(-16))
      return Buffer.concat([c.update(b.subarray(0,-16)),c.final()])
    } catch {return null}
  },
  sik:b=>deflateSync(b,{level:6}),
  genislet(b,en){
    const r=inflateSync(b,{info:true,maxOutputLength:en}) as unknown as {buffer:Buffer,engine:{bytesWritten:number}}
    if(r.engine.bytesWritten!==b.length) throw new Error()
    return r.buffer
  },
  rasgele:n=>new Uint8Array(randomBytes(n))
}
