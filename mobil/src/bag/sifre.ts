import { chacha20poly1305 } from '@noble/ciphers/chacha.js'
import { sha256 } from '@noble/hashes/sha2.js'
import { hkdf } from '@noble/hashes/hkdf.js'
import { getRandomBytes } from 'expo-crypto'
import { Unzlib,zlibSync } from 'fflate'
import type { Sifre } from '../../cekirdek/esit.ts'

function hata():never{throw new Error()}
// Unzlib tükettiği bit sayısını vermiyor. Son bloğu ve açılacak boyu
// tampon ayırmadan bul, dolgu bitlerinden sonra yalnız Adler-32 kalmalı.
function boy(b:Uint8Array,en:number){
  if(b.length<8||(b[0]!&15)!==8||b[0]!>120||(b[1]!&32)||((b[0]!<<8)+b[1]!)%31) hata()
  let i=16,n=0
  const son=(b.length-4)*8
  function al(k:number){
    const j=i>>3,x=(b[j]!|b[j+1]!<<8|b[j+2]!<<16)>>(i&7)
    i+=k
    if(i>son) hata()
    return x&((1<<k)-1)
  }
  function agac(l:number[]){
    const a=new Map<number,number>()
    let kod=1
    for(let k=1;k<=15;k++){
      kod*=2
      for(let j=0;j<l.length;j++) if(l[j]===k){
        if(kod>=2<<k) hata()
        a.set(kod++,j)
      }
    }
    return ()=>{
      let x=1
      for(let k=0;k<15;k++){
        x=2*x+al(1)
        const v=a.get(x)
        if(v!==undefined) return v
      }
      return hata()
    }
  }
  let bitir
  do {
    bitir=al(1)
    const tur=al(2)
    if(!tur){
      i=(i+7)&~7
      const m=al(16)
      if((m^al(16))!==65535) hata()
      i+=8*m; n+=m
      if(i>son||n>en) hata()
      continue
    }
    if(tur===3) hata()
    let harf,uzak
    if(tur===1){
      harf=agac(Array.from({length:288},(_,j)=>j<144?8:j<256?9:j<280?7:8))
      uzak=agac(Array(32).fill(5))
    } else {
      const h=257+al(5),d=1+al(5),c=4+al(4),l:number[]=[],a=Array(19).fill(0)
      for(const j of [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15].slice(0,c)) a[j]=al(3)
      const oku=agac(a)
      while(l.length<h+d){
        const x=oku()
        if(x<16) l.push(x)
        else {
          if(x===16&&!l.length) hata()
          l.push(...Array(x===16?3+al(2):x===17?3+al(3):11+al(7)).fill(x===16?l[l.length-1]:0))
        }
      }
      if(h>286||l.length!==h+d||!l[256]) hata()
      harf=agac(l.slice(0,h)); uzak=agac(l.slice(h))
    }
    for(;;){
      const x=harf()
      if(x===256) break
      if(x<256) n++
      else {
        if(x>285) hata()
        const k=x-257,m=Math.max(0,(k>>2)-1)
        const uzun=k===28?258:k<8?k+3:3+((4+k%4)<<m)+al(m)
        const u=uzak(),r=(u>>1)-1
        if(u>29||(u<4?u+1:1+((2+u%2)<<r)+al(r))>n) hata()
        n+=uzun
      }
      if(n>en) hata()
    }
  } while(!bitir)
  if(Math.ceil(i/8)!==b.length-4) hata()
  return n
}

function genislet(b:Uint8Array,en:number){
  const sonuc=new Uint8Array(boy(b,en))
  let n=0,a=1,c=0,bitti=false
  const z=new Unzlib((p,son)=>{
    if(bitti||n+p.length>sonuc.length) hata()
    sonuc.set(p,n); n+=p.length
    for(const x of p){a=(a+x)%65521; c=(c+a)%65521}
    bitti=son
  })
  for(let i=0;i<b.length;i+=4096) z.push(b.subarray(i,i+4096),i+4096>=b.length)
  if(!bitti||n!==sonuc.length||new DataView(b.buffer,b.byteOffset).getUint32(b.length-4)!==c*65536+a) hata()
  return sonuc
}
export const sifre:Sifre={
  sha256,
  hkdf:(ham,tuz,bilgi,boy)=>hkdf(sha256,ham,tuz,bilgi,boy),
  kapat:(k,n,duz,ek)=>chacha20poly1305(k,n,ek).encrypt(duz),
  ac(k,n,b,ek){
    try{return chacha20poly1305(k,n,ek).decrypt(b)}
    catch{return null}
  },
  sik:b=>zlibSync(b,{level:6}),
  genislet,rasgele:getRandomBytes
}
