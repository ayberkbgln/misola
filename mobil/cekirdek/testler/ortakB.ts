import { readFileSync } from 'node:fs'
import { DatabaseSync } from 'node:sqlite'
import type { Vt, Parametre, Saat } from '../temel.ts'
import { kelimeler } from '../temel.ts'

export function ornekler(ad: string) {
  return JSON.parse(readFileSync(new URL('referans/' + ad + '.json', import.meta.url),'utf8')).ornekler as
    {ad:string, girdi:any, beklenen:any}[]
}
export function saatKur() {
  return {
    an: 1790000000000,
    simdi() { return this.an },
    tekduze() { return this.an },
    tarih(ms: number) { return new Date(ms+10800000).toISOString().slice(0,19)+'+03:00' }
  } satisfies Saat & {an:number}
}
let sira = 0
export const kimlik = {hex: (n:number) => (++sira).toString(16).padStart(n*2,'0')}

export function vtKur(yol = ':memory:') {
  const db = new DatabaseSync(yol)
  function hazir(sql:string, p:Parametre[]) {
    // Node 22.11 FTS5 içermiyor. Önekleri aynı satırdaki ayrı sözcüklerde ara.
    if (sql.includes('ara match ?')) {
      const sozler = String(p.shift()).split(' ').map(x => x.slice(1,-2))
      const idler = (db.prepare('select * from ara').all() as {id:string,k:string}[])
        .filter(r => sozler.every(x => kelimeler(r.k).some(y => y.startsWith(x))))
      sql = sql.replace('ara match ?', 'ara.id in (' + idler.map(() => '?').join(',') + ')')
      p.unshift(...idler.map(r => r.id))
    }
    return db.prepare(sql.replace(/^create virtual table if not exists ara .+/, 'create table if not exists ara(id text,k text)'))
  }
  const vt:Vt = {
    calistir(sql,...p) {
      const r = hazir(sql,p).run(...p)
      return {degisen:Number(r.changes), sonId:Number(r.lastInsertRowid)}
    },
    tek<T>(sql:string,...p:Parametre[]) { return (hazir(sql,p).get(...p) as T | undefined) ?? null },
    hepsi<T>(sql:string,...p:Parametre[]) { return hazir(sql,p).all(...p) as T[] },
    islem(f) {
      db.exec('begin immediate')
      try {
        const r = f()
        db.exec('commit')
        return r
      } catch(e) { db.exec('rollback'); throw e }
    }
  }
  return Object.assign(vt,{kapat:()=>db.close()})
}

import { existsSync, readFileSync as oku, writeFileSync, unlinkSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { defterAc } from '../defter.ts'
import { kayitKur } from '../kayit.ts'
import type { KayitAyari, KayitOlay, Mikrofon, SesDosyasi } from '../kayit.ts'
import type { Bitis, Pcm, Vad } from '../ses.ts'
import type { Cozum, Whisper } from '../yazi.ts'
import type { Yer, Yerlesim } from '../konu.ts'

export const zaman={nefes:async()=>{},sonra:()=>()=>{}}
export function wav(p:Int16Array) {
  const b=Buffer.alloc(44+p.byteLength)
  b.write('RIFF')
  b.writeUInt32LE(b.length-8,4)
  b.write('WAVEfmt ',8)
  b.writeUInt32LE(16,16)
  b.writeUInt16LE(1,20)
  b.writeUInt16LE(1,22)
  b.writeUInt32LE(16000,24)
  b.writeUInt32LE(32000,28)
  b.writeUInt16LE(2,32)
  b.writeUInt16LE(16,34)
  b.write('data',36)
  b.writeUInt32LE(p.byteLength,40)
  b.set(new Uint8Array(p.buffer,p.byteOffset,p.byteLength),44)
  return b
}
export function cozum(metin='Boru al',iyi=true):Cozum {
  return {metin,dil:'tr',bolumler:[{metin,basMs:0,sonMs:300,avgLogprob:iyi?-.1:null,noSpeechProb:.01,
    tokenler:[{metin,p:.95,plog:null}]}]}
}
export function sahte(kok='',kes=0,mod='') {
  const s={yol:'',hata:false,iyi:true,kapanan:0,izin:true,coz:0,konu:null as string|null,
    veri:(_:Pcm)=>{},kesildi:(_:Bitis)=>{},bekle:null as Promise<Cozum>|null}
  const dosya=new Map<string,Buffer>()
  const yol=(ad:string)=>join(kok,ad)
  const al=(ad:string)=>kok ? existsSync(yol(ad))?oku(yol(ad)):undefined : dosya.get(ad)
  function sil(ad:string) {
    if(kok) {if(existsSync(yol(ad))) unlinkSync(yol(ad))}
    else dosya.delete(ad)
  }
  function yaz(ad:string,b:Buffer) {
    if(kok) writeFileSync(yol(ad),b)
    else dosya.set(ad,b)
  }
  const saat=saatKur(), vt=vtKur(kok?yol('vt.db'):undefined),yerel=vtKur(kok?yol('yerel.db'):undefined)
  const defter=defterAc({vt,yerel,saat,kimlik})
  const ayar:KayitAyari={dil:'tr',sozluk:[],duzeltme:[],sesSakla:'30gun',
    bitis:{basEsik:.5,surEsik:.35,susMs:1600,bosMs:6000,enMs:300000,azMs:200},
    guven:{minLog:-1,maxSessizlik:.6,sessizLog:-.5,minToken:.3,minAnlasilanPay:.5}}
  function besle(n=8,deger=3000) {
    const veri=new Int16Array(n*512).fill(deger)
    const once=al(s.yol)?.subarray(44)??Buffer.alloc(0)
    const p=new Int16Array(once.length/2+veri.length)
    new Uint8Array(p.buffer).set(once)
    p.set(veri,once.length/2)
    yaz(s.yol,wav(p))
    s.veri({veri,hiz:16000,kanal:1})
  }
  const mikrofon:Mikrofon={
    async izin(){return s.izin},
    async basla(y,veri,kesildi){ Object.assign(s,{yol:y,veri,kesildi});yaz(y,wav(new Int16Array())) },
    async bitir(){s.kapanan++},async vazgec(){sil(s.yol)}
  }
  const depo:SesDosyasi={
    async tara(){return (kok?readdirSync(kok):[...dosya.keys()]).filter(x=>x.endsWith('.wav'))},
    async oku(y,i,n){return al(y)!.subarray(i,i+n)},
    async boyut(y){return al(y)?.length??0},
    async sakla(id,y){if(s.hata) throw Error('dolu'); yaz(id+'.ses',al(y)!)},
    async sesYolu(id){return al(id+'.ses')?id+'.ses':null},
    async sil(y){sil(y)},async eskit(){}
  }
  const sonuc=(metin:string):Yerlesim=>({metin,konu:s.konu,oner:null,neden:s.konu?{tur:'benzer',sozler:[]}:null})
  const yer:Yer={kur(){},yazilar:()=>[],puan:()=>[],yerlestir:sonuc,bul:async t=>sonuc(t),
    hemen:sonuc,oner:()=>[],bekleyen:()=>[],yakin:()=>[]}
  const vad:Vad={async sifirla(){},async birak(){},async ver(p){
    if(p.length!==512) throw Error('Blok')
    return p[0] ? .8 : 0
  }}
  const whisper:Whisper={async yukle(){},async birak(){},coz(){
    s.coz++
    return {dur(){},sonuc:s.bekle??Promise.resolve(cozum(undefined,s.iyi))}
  }}
  const iz:string[]=[]
  function adim(ad:string) {
    iz.push(ad)
    if(iz.length===kes) process.exit(91)
  }
  function izle<T extends object>(ad:string,x:T):T {
    if(!mod) return x
    return new Proxy(x,{get(o,key) {
      const f=Reflect.get(o,key), isim=ad+'.'+String(key)
      if(typeof f!=='function') return f
      return (...p:unknown[])=>{
        const v=f.apply(o,p)
        if(v instanceof Promise) return v.then(q=>{adim(isim);return q})
        if(isim==='whisper.coz') v.sonuc=v.sonuc.then((q:Cozum)=>{adim('sonuc');return q})
        adim(isim)
        return v
      }
    }})
  }
  const kayit=kayitKur({defter:izle('defter',defter),yerel:izle('yerel',yerel),yer:izle('yer',yer),
    saat:izle('saat',saat),kimlik:izle('kimlik',kimlik),zaman:izle('zaman',zaman),mikrofon:izle('mik',mikrofon),
    depo:izle('dosya',depo),vad:izle('vad',vad),taramaVad:izle('vad',vad),whisper:izle('whisper',whisper),ayar:()=>{adim('ayar');return ayar}})
  const olay:KayitOlay[]=[]
  kayit.dinle(e=>olay.push(e))
  return {s,ayar,kayit,defter,vt,yerel,saat,yer,olay,iz,besle,dosya,depo,adim,mikrofon,whisper,vad,
    kapat(){vt.kapat();yerel.kapat()}}
}

if(process.argv[2]==='kes') {
  const [kok,kes,mod]=process.argv.slice(3)
  const t=sahte(kok,Number(kes),mod)
  if(mod==='canli') {
    await t.kayit.basla()
    t.besle()
    t.adim('wav')
    await t.kayit.bitir()
  } else await t.kayit.kurtar()
  await t.kayit.kapat()
  t.kapat()
  process.stdout.write(JSON.stringify(t.iz))
}
