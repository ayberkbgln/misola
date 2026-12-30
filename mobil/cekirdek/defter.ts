import type { Id, Tarih, Kimlik, Saat, Vt, Parametre } from './temel.ts'
import { bosluk, kat, karsilastir, MisolaHata, ozet, soz, temiz_ad } from './temel.ts'
import type { Neden, KonuVerisi, Ornek } from './konu.ts'
import type { HazirKod } from './hazir.ts'
import type { Kusku } from './yazi.ts'

export const KUTU = 'Gelen Kutusu'
const SILINDI = 'Silindi'
export const ANLAMADIM = 'Anlayamadım, sesi dinle'

export type Surum = Record<string, number>
export type Kaynak = 'ses' | 'kurtarıldı' | 'yazi'

export interface Durum {
  id: Id
  tarih: Tarih
  cakisma: Id | null
  metin: string
  mv: Surum
  mz: number
  mc: string
  konu: string
  renk: string | null
  sil: 0 | 1
  sg: Surum
  yv: Surum
  yz: number
  yc: string
  dalga: readonly number[] | null
  sure: number | null
  kaynak: string | null
  /** Yazısı temizlenmiş notta: hangi sürüme kadar silindiği. */
  tv?: Surum
  /** Yazısı yaşayan notta: yerin son sözü silmekti. */
  ys?: number
  /** Satırın tek başına anlatamadığı: yan yana duran yazılar ve bilinen silmeler. Alan da aynı kararı versin diye gider. */
  dal?: {L:Yazi[],K:Silme[]}
}

export interface Not {
  id: Id
  konu: string
  renk: string
  metin: string
  tarih: Tarih
  dalga: readonly number[] | null
  sure: number | null
  neden: Neden | null
  oner: readonly string[] | null
  kusku: readonly Kusku[]
  kaynak: string | null
  cakisma: Id | null
  sil: boolean
  ses: boolean
  sesEksik: boolean
  rev: number
}

export interface Konu {
  ad: string
  sayi: number
  bugun: number
  tarih: string
  son: string
  dalga: readonly number[] | null
  renk: string
}

export interface YeniNot {
  metin: string
  id?: Id
  tarih?: Tarih
  konu?: string | null
  dalga?: readonly number[] | null
  sure?: number | null
  neden?: Neden | null
  oner?: readonly string[] | null
  kusku?: readonly Kusku[]
  kaynak?: Kaynak
  ses?: boolean
}

export interface Sorgu {
  konu?: string
  gun?: string
  ara?: string
  en?: number
  once?: { tarih: Tarih; id: Id }
}

export type IslemTuru =
  | 'metin' | 'yer' | 'sil' | 'birlestir' | 'adlandir'

export interface Islem {
  secilen?: readonly Id[]
  hedef?: string
  no: number
  tur: IslemTuru
  idler: readonly Id[]
}

export interface Tasima {
  no: number | null
  tasinan: readonly Id[]
  atlanan: readonly Id[]
}

export interface MdDosya {
  id: Id
  yol: string
  icerik: string
}

export interface DefterOlay {
  tur: 'eklendi' | 'degisti' | 'tasindi' | 'silindi'
    | 'geri' | 'konu' | 'oneri' | 'ses' | 'birles'
  idler: readonly Id[]
  surum: number
}

export interface Defter {
  readonly surum: number
  readonly cihaz: string

  dinle(f: (o: DefterOlay) => void): () => void
  kapat(): void

  not(id: Id): Not | null
  notlar(s?: Sorgu): Not[]
  ara(metin: string, en?: number): Not[]
  konular(bugun?: string): Konu[]
  renk(ad: string): string
  konuVar(ad: string): boolean
  konuAdi(ad: string): string
  konuAc(ad: string): string
  adlandir(eski: string, yeni: string): number | null
  birlestir(kaynak: string, hedef: string): number | null

  ekle(n: YeniNot): Id
  duzenle(id: Id, metin: string, rev: number): number | null
  tasi(
    idler: readonly Id[],
    konu: string,
    o?: {
      secilen?: readonly Id[]
      acan?: Id
      beklenen?: Readonly<Record<Id, number>>
    }
  ): Tasima
  sil(idler: readonly Id[], rev?: Readonly<Record<Id, number>>): number | null

  islem(no?: number): Islem | null
  geriAl(no?: number): IslemTuru | 'degismis' | null

  konuVerisi(): KonuVerisi
  bekleyen(): Not[]
  haric(id: Id): string[]
  reddet(idler: readonly Id[], konu: string): void
  acma(kod: HazirKod, engelle: boolean): void
  onerKoy(id: Id, oner: readonly string[], rev: number): boolean
  kuskuKoy(id: Id, kusku: readonly Kusku[], rev: number): boolean

  sesKoy(id: Id, varMi: boolean): void
  korunacakSesler(): ReadonlySet<Id>
  bakim(gun?: number): void

  durum(id: Id): Durum
  birles(u: Durum): boolean
  ayir(u: Durum): void
  yeniCihaz(): string
  readonly kimlikler: string[]
  bilgi(ad:string,deger?:string): string|undefined
  siradakiler(en?:number): Sira[]
  onayla(l:readonly Sira[]): void
  say(): number
  tumu(): {id:Id,sil:number}[]
  sirayiKur(l:Id[]): void
  sirayaKoy(id:Id): void
  /** Başka kasadayken silinmiş notlar: bu kasaya yalnız silindikleri gider. Kasa değişince (ekle yoksa) öteki kasada notların yanında kalmış yazılar da unutulur. */
  yazisizYap(l:Id[],ekle?:boolean): void
  islenen(): Set<string>
  isle(ad:string): void
  toplu(f:()=>void): void

  disariAktar(idler?: readonly Id[]): Iterable<MdDosya>
}

export type Sira = {id:Id,no:number}
const renkler = ['#7CE0B8','#8FB8FF','#FF9E8A','#E8D27A','#C9A9FF','#7FD0E0','#F2A7C6','#B7D97F']
const kenar = new RegExp('^'+bosluk+'+|'+bosluk+'+$','gu')
const ara = new RegExp(soz+'+','gu')
const ayir = new RegExp(bosluk+'+','gu')
const seste = [ANLAMADIM, 'Yazıya çeviremedim, sesi dinle']
function json(x:unknown) {
  return JSON.stringify(x, function(k,v:unknown) {
    return k==='tahmin' && this.tur==='anlasilmadi' ? undefined : v
  })
}

export function govde(n: Not) {
  return '---\nmisola: '+n.id+'\ntarih: '+n.tarih+(n.cakisma ? '\nçakışma: '+n.cakisma : '')+'\n---\n\n'+n.metin+'\n'
}
export function dosyaAdi(n: Not) {
  const t = n.tarih.slice(0,16).replace('T',' ').replace(':','.')
  const m = n.metin.replace(/[*_`>#\[\]()]/g,'').split(ayir).filter(Boolean).slice(0,7)
  return (temiz_ad(t+' '+m.join(' '),80) || n.id)+'.md'
}

export function kapsar(a: Surum, b: Surum) {
  return Object.entries(b).every(([k,v]) => Object.prototype.hasOwnProperty.call(a,k) && a[k]! >= v)
}
export function birlesik(a: Surum, b: Surum): Surum {
  return Object.fromEntries([...new Set([...Object.keys(a),...Object.keys(b)])].sort().map(k =>
    [k,Math.max(typeof a[k]==='number'?a[k]!:0, typeof b[k]==='number'?b[k]!:0)]))
}

const ayniSurum=(a:Surum,b:Surum)=>kapsar(a,b) && kapsar(b,a)
const surumSira=(...l:Surum[])=>json(l.map(v=>Object.entries(v).sort(([x],[y])=>karsilastir(x,y))))
const yazi=(u:Durum):Yazi=>({metin:u.metin,mv:u.mv,mz:u.mz,mc:u.mc,yv:u.sil?{}:u.yv})
/** Yan yana duran yazılar: başkasının eski hâli olan düşer, kazanan başta durur. Geliş sırası sonucu değiştirmez. */
function birik(L:Yazi[]):Yazi[] {
  const son:Yazi[]=[]
  for(const a of L) {
    if(L.some(b=>kapsar(b.mv,a.mv) && !kapsar(a.mv,b.mv))) continue
    const i=son.findIndex(b=>b.metin===a.metin && ayniSurum(a.mv,b.mv)), b=son[i]
    if(!b) son.push(a)
    else son[i]={...((a.mz-b.mz || karsilastir(a.mc,b.mc))>0?a:b),yv:birlesik(a.yv,b.yv)}
  }
  return son.sort((a,b)=>b.mz-a.mz || karsilastir(b.mc,a.mc) || karsilastir(ozet(b.metin),ozet(a.metin)) || karsilastir(surumSira(b.mv),surumSira(a.mv)))
}
/** Bu yazı silinmiş ve silmeyi gören biri geri almamış. */
const olu=(a:Yazi,K:Silme[])=>K.some(([m,v])=>kapsar(m,a.mv) && !kapsar(a.yv,v))
/** Bilinen silmeler. İki bakımdan da başkasının içinde kalan düşer; sildiği her şeyin yerini yaşayan bir yazı almışsa artık bir şey söylemez, o da düşer. */
function silme(once:Silme[],L:Yazi[]):Silme[] {
  const K=once.filter((a,i)=>!once.slice(0,i).some(b=>ayniSurum(a[0],b[0]) && ayniSurum(a[1],b[1])))
  return K.filter(a=>!K.some(b=>a!==b && kapsar(b[0],a[0]) && kapsar(b[1],a[1])) && !L.some(b=>kapsar(b.mv,a[0]) && !olu(b,[a])))
    .sort((a,b)=>karsilastir(surumSira(...a),surumSira(...b)))
}

function gecersiz(): never { throw new MisolaHata('gecersiz','Geçersiz not veya konu') }
function metin(t:string) { return t.replace(kenar,'') || gecersiz() }

function tarih(t:string) {
  const m = typeof t === 'string' && /^([0-9]{4})-([0-9]{2})-([0-9]{2})(?:[T ]([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:[.,]([0-9]+))?)?([+-][0-9]{2}:[0-9]{2})?)?$/.exec(t)
  if (!m) return gecersiz()
  const [,y,ay,g,h='00',d='00',s='00',ms='',z=''] = m
  const yil = Number(y)
  const subat = yil%4===0 && (yil%100!==0 || yil%400===0) ? 29 : 28
  if (!yil || !(Number(g)>0 && Number(g)<=[31,subat,31,30,31,30,31,31,30,31,30,31][Number(ay)-1]!) ||
    +h>23 || +d>59 || +s>59 || +z.slice(1,3)>23 || +z.slice(4)>59) gecersiz()
  const kesir = ms.slice(0,6).padEnd(6,'0')
  return y+'-'+ay+'-'+g+'T'+h+':'+d+':'+s+(+kesir ? '.'+kesir : '')+z
}

const surumMu=(v:unknown)=>!!v && typeof v==='object' && !Array.isArray(v) &&
  Object.values(v).every(n=>Number.isSafeInteger(n) && (n as number)>0)
const dalMi=(x:NonNullable<Durum['dal']>|null)=>!!x && Array.isArray(x.L) && Array.isArray(x.K) &&
  x.L.every(a=>!!a && typeof a.metin==='string' && !!metin(a.metin) && Number.isSafeInteger(a.mz) && a.mz>=0 &&
    typeof a.mc==='string' && surumMu(a.mv) && surumMu(a.yv)) &&
  x.K.every(k=>Array.isArray(k) && k.length===2 && k.every(surumMu))

export function durumDogrula(x:unknown): Durum {
  const u = x as Durum
  const id = (s:string) => typeof s==='string' && /^[a-f0-9]{16,32}$/.test(s)
  if (!u || !id(u.id) || (u.cakisma!==null && !id(u.cakisma)) ||
    typeof u.metin!=='string' || !metin(u.metin) || typeof u.konu!=='string' ||
    ![u.mz,u.yz].every(v=>Number.isSafeInteger(v) && v>=0) ||
    typeof u.mc!=='string' || typeof u.yc!=='string' ||
    ![0,1,true,false].includes(u.sil) || ![undefined,0,1].includes(u.ys) ||
    ![u.mv,u.yv,u.sg,u.tv??{}].every(surumMu) || u.dal!==undefined && !(dalMi(u.dal) && (u.dal.L.length || u.sil && u.metin===SILINDI)) ||
    (u.dalga!=null && !(Array.isArray(u.dalga) && u.dalga.length<=512 &&
      u.dalga.every(n=>Number.isInteger(n) && n>=0 && n<=100)))) gecersiz()
  return {id:u.id,...(u.tv?{tv:u.tv}:{}),...(u.ys?{ys:1}:{}),...(u.dal?{dal:{
    L:u.dal.L.map(a=>({metin:a.metin,mv:a.mv,mz:a.mz,mc:a.mc,yv:a.yv})),K:u.dal.K}}:{}),tarih:tarih(u.tarih),cakisma:u.cakisma,metin:u.metin,mv:u.mv,mz:u.mz,mc:u.mc,
    konu:u.konu,renk:typeof u.renk==='string'?u.renk:null,sil:u.sil?1:0,sg:u.sg,yv:u.yv,yz:u.yz,yc:u.yc,
    dalga:u.dalga??null,sure:Number.isFinite(u.sure)?u.sure:null,kaynak:typeof u.kaynak==='string'?u.kaynak:null}
}

type Ek = Pick<Not,'neden'|'oner'|'kusku'>
type Kayit = Durum & Ek & { rev:number }
/** Yan yana duran bir yazı. yv: yazıyı canlı taşıyan hâllerin yer sürümü; silinmiş hâlden gelen yazıda boştur. */
type Yazi = Pick<Durum,'metin'|'mv'|'mz'|'mc'|'yv'>
/** Bilinen silme: hangi yazı sürümüne kadar, hangi yer sürümünde. */
type Silme = [Surum,Surum]
/** Bir notun birleştirme hâli. ys: yerin son sözü silmek mi. */
type Dal = {L:Yazi[]|null,K:Silme[],ys:number}
type Satir = Pick<Kayit,'id'|'konu'|'metin'|'tarih'|'sil'|'rev'> & { veri:string }
type Baslik = { ad:string, renk:string, acilis:number, acik:number }
type Eski = [Id,string,Neden|null]
type Gecmis = {id:Id,eski:string,yeni:string} | {idler:Id[]} |
  {eski:Eski[],yeni:string,secilen?:readonly Id[],konu?:[string,string,string,number]}
type Adim = {no:number,tur:IslemTuru,veri:string}
const sema = [
  'table nt(id text primary key,konu text,metin text,tarih text,sil integer,rev integer,veri text)',
  'index tarih on nt(sil,tarih,id)', 'index konu_t on nt(konu,sil,tarih)',
  'table konu(k text primary key,ad text,renk text,acilis real,acik integer)',
  'table gecmis(no integer primary key autoincrement,an integer,tur text,veri text)',
  'table bilgi(k text primary key,v text)',
  'table sira(no integer primary key autoincrement,id text unique)',
  'table esit(ad text primary key)',
  'table haric(id text,konu text,primary key(id,konu))',
  'table dal(id text primary key,veri text)',
  'table acma(kod text primary key)'
]

export function defterAc(o:{vt:Vt,yerel:Vt,saat:Saat,kimlik:Kimlik}):Defter {
  const {vt,yerel,saat,kimlik} = o
  const sql = vt.calistir.bind(vt)
  for(const s of sema) sql('create '+s.replace(' ',' if not exists '))
  sql("create virtual table if not exists ara using fts5(id unindexed,k,tokenize='unicode61')")
  yerel.calistir('create table if not exists kurulum(id text primary key)')
  yerel.calistir('create table if not exists ses(id text primary key,var integer,tahmin text)')
  let kur = yerel.tek<{id:string}>('select id from kurulum')?.id
  if(!kur) {
    kur = kimlik.hex(16)
    yerel.calistir('insert into kurulum values(?)',kur)
  }
  const bilgi = (k:string) => vt.tek<{v:string}>('select v from bilgi where k=?',k)?.v
  const koy = (k:string,v:string) => sql('insert or replace into bilgi values(?,?)',k,v)
  function kimlikler():string[] {
    return JSON.parse(bilgi('kimlikler') || 'null') ?? (bilgi('cihaz')?[bilgi('cihaz')!]:[])
  }
  function yeniCihaz() {
    const ad = 'tel-'+kimlik.hex(10)
    koy('kimlikler',json([...kimlikler(),ad]))
    koy('cihaz',ad)
    return ad
  }
  vt.islem(()=>{
    if(!bilgi('cihaz') || bilgi('kurulum')!==kur) yeniCihaz()
    koy('kurulum',kur!)
  })
  function an() {
    const z = Math.max(Math.floor(saat.simdi()),Number(bilgi('an')||0)+1)
    if(!Number.isSafeInteger(z)) gecersiz()
    koy('an',String(z))
    return z
  }
  let surum = 0, kapali = false, icinde = false
  /** İç içe çağrılınca dıştaki işleme katılır: ya hepsi yazılır ya hiçbiri. */
  function toplu<T>(f:()=>T):T {
    if(icinde) return f()
    icinde=true
    try { return vt.islem(f) }
    finally { icinde=false }
  }
  const dinleyen = new Set<(e:DefterOlay)=>void>()
  function is<T>(tur:DefterOlay['tur'],idler:readonly Id[],f:()=>T):T {
    if(kapali) throw new MisolaHata('iptal','Defter kapalı')
    let r:T
    try { r = toplu(f) }
    catch(e) {
      if(e instanceof MisolaHata) throw e
      throw new MisolaHata('veritabani',String(e))
    }
    if(r!==false) {
      const olay = {tur,idler,surum:++surum}
      for(const dinle of dinleyen) dinle(olay)
    }
    return r
  }
  const baslik = (ad:string) => vt.tek<Baslik>('select * from konu where k=?',kat(ad))
  const renk = (ad:string) => baslik(ad)?.renk ?? '#A9C8FF'
  function konuAdi(t:string,ac=false,r?:string|null) {
    const ad = temiz_ad(t) || KUTU, k = kat(ad)
    if(k===kat(KUTU)) return KUTU
    const b = baslik(ad)
    if(b) return b.ad
    if(ac) {
      const say = new Map(vt.hepsi<{renk:string,n:number}>('select renk,count(*) n from konu group by renk').map(q=>[q.renk,q.n]))
      const sec = r && /^#[0-9a-fA-F]{6}$/.test(r) ? r : renkler.reduce((a,b)=>(say.get(a)??0)<=(say.get(b)??0)?a:b)
      sql('insert into konu values(?,?,?,?,0)',k,ad,sec,saat.simdi()/1000)
    }
    return ad
  }
  const konuVar = (a:string) => {
    const ad = konuAdi(a)
    return ad===KUTU || !!baslik(ad)?.acik
  }
  function konular(gun=saat.tarih(saat.simdi()).slice(0,10)) {
    const liste:Konu[] = []
    for(const q of vt.hepsi<{ad:string,sayi:number,bugun:number,tarih:string}>(
      'select konu ad,count(*) sayi,sum(substr(tarih,1,10)=?) bugun,max(tarih) tarih from nt where sil=0 group by konu',gun)) {
      const r = vt.tek<Satir>('select * from nt where sil=0 and konu=? order by tarih desc,rowid desc limit 1',q.ad)!
      liste.push({...q,son:[...r.metin].slice(0,160).join(''),dalga:JSON.parse(r.veri).dalga,renk:renk(q.ad)})
    }
    const varlar = new Set(liste.map(q=>q.ad))
    for(const {ad,renk} of vt.hepsi<Baslik>('select * from konu where acik=1 order by rowid'))
      if(!varlar.has(ad)) liste.push({ad,renk,sayi:0,bugun:0,tarih:'',son:'',dalga:null})
    return liste.sort((a,b)=>Number(a.ad===KUTU)-Number(b.ad===KUTU)||karsilastir(b.tarih,a.tarih))
  }
  function oku({veri,...s}:Satir):Kayit { return {...s,...JSON.parse(veri),renk:renk(s.konu)} }
  function al(id:Id) {
    const s = vt.tek<Satir>('select * from nt where id=?',id)
    return s ? oku(s) : null
  }
  function bul(id:Id) {
    const r = al(id)
    if(!r) throw new MisolaHata('bulunamadi','Not yok',id)
    return r
  }
  function not(r:Kayit):Not {
    const {id,konu,metin,tarih,dalga,sure,neden,oner,kusku,kaynak,cakisma,rev} = r
    const s = yerel.tek<{var:number,tahmin:string|null}>('select * from ses where id=?',id)
    if(neden?.tur==='anlasilmadi') neden.tahmin=s?.tahmin??''
    return {id,konu,metin,tarih,renk:r.renk!,dalga,sure,neden,oner,kusku,kaynak,cakisma,rev,
      sil:!!r.sil,ses:!!s?.var,sesEksik:!s?.var && seste.includes(metin)}
  }
  function notlar(s:Sorgu={}) {
    const p:Parametre[] = [], kosul = ['nt.sil=0']
    let tablo = 'nt'
    if(s.ara!==undefined) {
      const sozcuk = kat(s.ara).match(ara)
      if(!sozcuk) return []
      tablo += ' join ara on ara.id=nt.id'
      kosul.push('ara match ?')
      p.push(sozcuk.map(x=>'"'+x+'"*').join(' '))
    }
    if(s.konu) { kosul.push('nt.konu=?'); p.push(konuAdi(s.konu)) }
    if(s.gun) { kosul.push('substr(nt.tarih,1,10)=?'); p.push(s.gun) }
    if(s.once) { kosul.push('(nt.tarih,-nt.rowid)<(?,(select -rowid from nt where id=?))'); p.push(s.once.tarih,s.once.id) }
    return vt.hepsi<Satir>('select nt.* from '+tablo+' where '+kosul.join(' and ')+
      ' order by nt.tarih desc,nt.rowid asc limit ?',...p,s.en??200).map(r=>not(oku(r)))
  }
  const sirala = (id:Id) => sql('insert or replace into sira(id) values(?)',id)
  function yaz(r:Kayit, eski?:string) {
    const {id,konu,metin,tarih,sil,rev,renk:_,...veri} = r
    sql('insert into nt values(?,?,?,?,?,?,?) on conflict(id) do update set konu=excluded.konu,metin=excluded.metin,sil=excluded.sil,rev=excluded.rev,veri=excluded.veri',
      id,konu,metin,tarih,sil,rev+1,json(veri))
    sql('delete from ara where id=?',id)
    if(!sil) {
      sql('insert into ara values(?,?)',id,kat(metin+' '+konu))
      sql('update konu set acik=1 where k=?',kat(konu))
    }
    if(eski && (eski!==konu || sil))
      sql('update konu set acik=0 where k=? and not exists(select 1 from nt where konu=? and sil=0)',kat(eski),eski)
  }
  function art(v:Surum) {
    const c = d.cihaz
    return {...v,[c]:(v[c]??0)+1}
  }
  function bas(r:Kayit,tur:'metin'|'yer',eski=r.konu) {
    if(tur==='metin') { r.mv=art(r.mv); r.mz=an(); r.mc=d.cihaz }
    else { r.yv=art(r.yv); r.yz=an(); r.yc=d.cihaz }
    dalKes(r,tur)
    yaz(r,eski)
    sirala(r.id)
  }
  function gecmis(tur:IslemTuru,v:Gecmis) {
    return sql('insert into gecmis(an,tur,veri) values(?,?,?)',saat.simdi(),tur,json(v)).sonId
  }
  function adim(no?:number) {
    const s = no===undefined ? vt.tek<Adim>('select * from gecmis order by no desc limit 1') :
      vt.tek<Adim>('select * from gecmis where no=?',no)
    if(!s) return null
    const v:Gecmis = JSON.parse(s.veri)
    const idler = 'id' in v ? [v.id] : 'idler' in v ? v.idler : v.eski.map(e=>e[0])
    return {no:s.no,tur:s.tur,idler,v}
  }
  function denetle(r:Kayit,rev?:number) {
    if(rev!==undefined && (r.sil || r.rev!==rev)) throw new MisolaHata('degismis','Not değişti',r.id)
  }
  function yer(r:Kayit,ad:string,neden:Neden|null=null) {
    const eski = r.konu
    r.konu=ad
    r.oner=null
    r.neden=neden
    bas(r,'yer',eski)
  }
  function tasi(idler:readonly Id[],ad:string,o:Parameters<Defter['tasi']>[2]={},birles=false):Tasima {
    const yeni=konuAdi(ad,true), eski:Eski[]=[], tasinan:Id[]=[], atlanan:Id[]=[]
    const secilen=o.secilen?.length ? o.secilen : undefined
    if(o.acan) eski.push([o.acan,KUTU,null])
    for(const id of new Set(idler)) {
      const r=bul(id)
      denetle(r,o.beklenen?.[id])
      if(r.sil || r.konu===yeni || secilen && !secilen.includes(id) && r.konu!==KUTU) {
        atlanan.push(id)
        continue
      }
      eski.push([id,r.konu,r.neden])
      yer(r,yeni,r.neden?.tur==='anlasilmadi'?r.neden:null)
      tasinan.push(id)
    }
    const no=eski.length ? gecmis(birles?'birlestir':'yer',{eski,yeni,secilen}) : null
    return {no,tasinan,atlanan}
  }
  function birlestir(a:string,b:string) {
    const x=konuAdi(a), y=konuAdi(b,true)
    if(kat(x)===kat(y)) return null
    const idler=vt.hepsi<{id:Id}>('select id from nt where konu=? and sil=0 order by tarih,rowid',x).map(r=>r.id)
    const {no}=tasi(idler,y,{},true), q=baslik(x)
    if(q && no) {
      const v=adim(no)!.v
      sql('update gecmis set veri=? where no=?',json({...v,konu:[kat(x),q.ad,q.renk,q.acilis]}),no)
    }
    sql('delete from konu where k=?',kat(x))
    return no
  }
  /** Silinmiş ve bu kasada yazısı yok: ya temizlenmiş ya da başka kasadayken silinmiş (orada yazılan burada geri gelmez). */
  function yazisiz(e:Kayit) {
    return !!e.sil && (e.metin===SILINDI || JSON.parse(bilgi('esit_sade')||'[]').includes(e.id))
  }
  function durum(id:Id):Durum {
    const r=bul(id),{rev,neden,oner,kusku,...u}=r
    const x=dalOku(id)
    // Ayrı ayrı silinmişse silmeler de gider: tek silme sayılırsa birinin geri alınması boşa gider.
    if(yazisiz(r)) return {...u,metin:SILINDI,mv:{},tv:u.mv,konu:KUTU,renk:null,dalga:null,sure:null,...(x && x.K.length>1?{dal:{L:[],K:x.K}}:{})}
    // ys: yazısı yaşıyor ama yerin son sözü silmekti.
    return {...u,...(x?.L?.length?{dal:{L:x.L,K:x.K}}:{}),...(x?.ys && !u.sil?{ys:1}:{})}
  }
  function dalOku(id:Id):Dal|null {
    const r=vt.tek<{veri:string}>('select veri from dal where id=?',id)
    return r?JSON.parse(r.veri):null
  }
  function dalYaz(id:Id,x:Dal|null) {
    if(x) sql('insert or replace into dal values(?,?)',id,json(x))
    else sql('delete from dal where id=?',id)
  }
  /** Burada yazılan yazı bildiğimiz bütün yazıların, yapılan taşıma da bildiğimiz silmelerin yerini alır. */
  function dalKes(r:Kayit,tur:'metin'|'yer') {
    const x=dalOku(r.id)
    if(!x) return
    const y:Dal=tur==='metin'?{L:null,K:[],ys:x.ys}:
      {K:x.K,ys:0,L:x.L && x.L.map(a=>a.metin===r.metin?{...a,yv:birlesik(a.yv,r.yv)}:a)}
    dalYaz(r.id,y.L||y.ys?y:null)
  }
  function kopya(u:Durum,hedef:Durum) {
    let id=ozet(u.id+'|'+u.metin).slice(0,20)
    const r=al(id)
    // Kopyası silindikten sonra aynı yazı yeniden yazılmış.
    if(r?.sil && u.mz>r.yz) id=ozet(u.id+'|'+u.mz+'|'+u.metin).slice(0,20)
    if(al(id)) return
    const v={'çakışma':1}
    birles({id,tarih:u.tarih,cakisma:u.id,metin:u.metin,mv:v,mz:u.mz,mc:u.mc,konu:hedef.konu,
      renk:hedef.renk,sil:0,sg:{},yv:v,yz:u.mz,yc:u.mc,dalga:null,sure:null,kaynak:null})
    sirala(id)
  }
  /** Satırdaki sayaç hepsinin toplamıdır, hangi yazının hangisini geçersiz kıldığını tek başına söylemez. Satır yetiyorsa `dal` kaydı olmaz. */
  function dal(e:Kayit,bos:boolean):Dal&{L:Yazi[]} {
    const x=dalOku(e.id)
    if(x?.L) return {...x,L:x.L}
    return {L:bos?[]:[yazi(e)],K:e.sil?[[e.mv,e.yv]]:[],ys:x?x.ys:e.sil}
  }
  /** İki cihaz aynı yazıyı ayrı ayrı değiştirmişse ikisi de kalır: yenisi notta, öteki aynı konuda bir kopyada.
   *  Yerini yeni yazıya bırakan ve daha hiçbir yere gönderilmemiş kopya kalkar. */
  function kopyalar(e:Durum,once:Yazi[],y:Kayit,son:Yazi[]) {
    const ayri=son.filter(a=>a.metin!==y.metin)
    for(const a of once) {
      if(a.metin===e.metin || e.konu===y.konu && ayri.some(b=>b.metin===a.metin)) continue
      const id=ozet(e.id+'|'+a.metin).slice(0,20)
      const r=al(id)
      if(r?.cakisma===e.id && r.metin===a.metin && [r.mv,r.yv].every(v=>ayniSurum(v,{'çakışma':1})) && vt.tek('select 1 from sira where id=?',id)) {
        sql('delete from sira where id=?',id)
        sql('delete from ara where id=?',id)
        sql('delete from nt where id=?',id)
        sql('update konu set acik=0 where k=? and not exists(select 1 from nt where konu=? and sil=0)',kat(r.konu),r.konu)
      }
    }
    for(const a of ayri) kopya({...e,metin:a.metin,mz:a.mz,mc:a.mc},y)
  }
  function birles(gelen:Durum) {
    const {tv,ys:gelenYs,dal:yan,...u}=gelen, e=al(u.id), uy=gelenYs||u.sil
    const bos=!!e && yazisiz(e), silik=!!u.sil && u.metin===SILINDI
    // Aynı konu iki cihazda ayrı renkle açılmışsa geliş sırası belirleyici olmasın.
    if(u.renk && /^#[0-9a-fA-F]{6}$/.test(u.renk)) {
      konuAdi(u.konu,true,u.renk)
      sql('update konu set renk=min(renk,?) where k=?',u.renk,kat(temiz_ad(u.konu)))
    }
    const z=Math.max(u.mz,u.yz)
    if(z>Number(bilgi('an')||0)) koy('an',String(z))
    const x=e?dal(e,bos):{L:[],K:[],ys:uy}, once=x.L
    const gelenK:Silme[]=yan?yan.K:u.sil?[[[tv,u.mv].find(v=>v && Object.keys(v).length)??u.sg,u.yv]]:[]      // 1.0.0 yazısı olmayan silmede tv yerine yalnız sg gönderir
    let L=birik([...once,...(yan?yan.L:silik?[]:[yazi(u)])]), ys=x.ys
    const K=silme([...x.K,...gelenK],L)
    const y:Kayit=e ? {...e} : {...u,rev:0,neden:null,oner:null,kusku:[]}
    for(const v of [u.mv,...L.map(a=>a.mv),...gelenK.map(k=>k[0])]) y.mv=birlesik(y.mv,v)
    if(e) {
      const t=Number(kapsar(u.yv,e.yv))-Number(kapsar(e.yv,u.yv))
      // Sürümler eşitken de bakılır: iki cihaz aynı kopyayı ayrı konularda açmış olabilir.
      if(t>0 || !t && (u.yz-e.yz || karsilastir(u.yc,e.yc) || karsilastir(u.konu,e.konu) || uy-ys)>0) {
        y.konu=u.konu; y.renk=u.renk; y.sg=u.sg; y.yz=u.yz; y.yc=u.yc
        ys=uy
      }
      y.yv=birlesik(e.yv,u.yv)
    }
    if(!L.length) ys=1
    const diri=L.filter(a=>!olu(a,K))
    y.sil=ys && !diri.length?1:0                         // silmeyi görmeden değiştirilen yazı yaşar
    if(e) {
      if(!bos || !y.sil) { y.dalga??=u.dalga; y.sure??=u.sure }
      y.kaynak??=u.kaynak
    }
    let son:Yazi[]=[]
    if(y.sil) {
      y.sg=y.mv
      // Yazısı burada temizlenmiş: silindiği bilinen eski yazı geri gelmez.
      if(bos) L=L.filter(a=>once.includes(a) || !x.K.some(k=>kapsar(k[0],a.mv)))
    } else son=diri.length?diri:L.slice(0,1)
    const ilk=y.sil?(bos?undefined:L[0]):son[0]
    if(ilk) { y.metin=ilk.metin; y.mz=ilk.mz; y.mc=ilk.mc }
    if(e) {
      // Gelen, bizdekinin aynısı ya da yenisi: göndereceğimiz kalmadı.
      if(kapsar(u.mv,y.mv) && kapsar(u.yv,y.yv) && u.metin===y.metin && u.sure===y.sure && u.kaynak===y.kaynak && json(u.dalga)===json(y.dalga))
        sql('delete from sira where id=?',u.id)
    }
    kopyalar(e??u,once,y,son)
    const tek=L.length===1 && ayniSurum(L[0]!.mv,y.mv)
    const tam=y.sil?K.length===1 && ayniSurum(K[0]![0],y.mv) && ayniSurum(K[0]![1],y.yv) && (bos||!e&&silik?!L.length:tek):tek && !!diri.length
    dalYaz(u.id,tam && ys===y.sil?null:{L,K,ys})         // tamsa satırın kendisi her şeyi anlatıyor
    if(e) {
      const ayni=(r:Kayit)=>json({...r,renk:null,mv:birlesik(r.mv,{}),yv:birlesik(r.yv,{}),sg:birlesik(r.sg,{})})
      if(ayni(e)===ayni(y)) return false
      if(y.metin!==e.metin) y.kusku=[]
      if(y.konu!==e.konu) {
        if(y.neden?.tur!=='anlasilmadi') y.neden=null
        y.oner=null
      }
    }
    y.konu=konuAdi(y.konu,true,y.renk)
    yaz(y,e?.sil?undefined:e?.konu)
    return true
  }
  function ek(id:Id,rev:number,x:Partial<Ek>) {
    const r=al(id)
    if(!r || r.rev!==rev || r.sil || x.oner && r.konu!==KUTU) return false
    const {id:_,konu,metin,tarih,sil,rev:no,renk,...veri}=r
    sql('update nt set veri=? where id=?',json({...veri,...x}),id)
    return true
  }
  const d:Defter={
    get cihaz(){return bilgi('cihaz')!},
    get surum(){return surum},
    dinle(f){dinleyen.add(f); return ()=>dinleyen.delete(f)},
    kapat(){kapali=true; dinleyen.clear()},
    not(id){ const r=al(id); return r?not(r):null },
    notlar, ara:(ara,en)=>notlar({ara,en}), konular, renk, konuVar,
    konuAdi:ad=>konuAdi(ad),
    konuAc:ad=>is('konu',[],()=>{
      const a=konuAdi(ad,true)
      sql('update konu set acik=1 where k=?',kat(a))
      return a
    }),
    adlandir:(a,b)=>is('konu',[],()=>{
      const x=konuAdi(a),y=temiz_ad(b)
      if(!y || kat(y)===kat(KUTU) || x===KUTU) gecersiz()
      if(kat(x)===kat(y)) {
        sql('update konu set ad=? where k=?',y,kat(x))
        for(const s of vt.hepsi<Satir>('select * from nt where konu=? and sil=0 order by tarih,rowid',x))
          bas({...oku(s),konu:y},'yer')
        return null
      }
      if(konuVar(y)) gecersiz()
      sql('delete from konu where k=?',kat(y))
      konuAdi(y,true,renk(x))
      return birlestir(x,y)
    }),
    birlestir:(a,b)=>is('konu',[],()=>birlestir(a,b)),
    ekle(n){
      const id=n.id??kimlik.hex(10)
      return is('eklendi',[id],()=>{
        if(al(id) || !/^[a-f0-9]{20}$/.test(id)) gecersiz()
        const m=metin(n.metin),konu=konuAdi(n.konu||KUTU,true),c=d.cihaz,v={[c]:1},z=an()
        const neden=n.neden??null
        const gizli=neden?.tur==='anlasilmadi'
        if(gizli || n.ses)
          yerel.calistir('insert or replace into ses values(?,?,?)',id,Number(!!n.ses),gizli?neden.tahmin:null)
        yaz({id,konu,metin:m,tarih:n.tarih??saat.tarih(saat.simdi()),renk:null,sil:0,rev:0,
          mv:v,mz:z,mc:c,yv:v,yz:z,yc:c,sg:{},cakisma:null,dalga:n.dalga??null,sure:n.sure??null,
          neden,oner:n.oner??null,kusku:n.kusku??[],kaynak:n.kaynak??null})
        sirala(id)
        return id
      })
    },
    duzenle:(id,t,rev)=>is('degisti',[id],()=>{
      const m=metin(t),r=bul(id)
      denetle(r,rev)
      if(m===r.metin) return null
      const no=gecmis('metin',{id,eski:r.metin,yeni:ozet(m)})
      bas({...r,metin:m},'metin')
      return no
    }),
    tasi:(idler,ad,o)=>is('tasindi',idler,()=>tasi(idler,ad,o)),
    sil:(idler,rev)=>is('silindi',idler,()=>{
      const giden:Id[]=[]
      for(const id of new Set(idler)) {
        const r=bul(id)
        denetle(r,rev?.[id])
        if(r.sil) continue
        dalYaz(id,null)
        bas({...r,sil:1,sg:r.mv},'yer')
        giden.push(id)
      }
      return giden.length?gecmis('sil',{idler:giden}):null
    }),
    islem(no){
      const a=adim(no)
      if(!a) return null
      const {v,...r}=a
      if('id' in v || 'idler' in v) return r
      return {...r,hedef:v.yeni,secilen:v.secilen}
    },
    geriAl(no){
      const a=adim(no)
      if(!a) return null
      return is('geri',a.idler,()=>{
        const {v,tur}=a
        const sil=()=>sql('delete from gecmis where no=?',a.no)
        if('id' in v) {
          const r=bul(v.id)
          if(r.sil || ozet(r.metin)!==v.yeni) {
            if(no===undefined) sil()
            return 'degismis' as const
          }
          bas({...r,metin:v.eski},'metin')
        } else if('idler' in v) {
          for(const id of v.idler) {
            const r=bul(id)
            if(r.sil) { dalYaz(id,null); bas({...r,sil:0},'yer') }
          }
        } else {
          if(v.konu) sql('insert or ignore into konu values(?,?,?,?,0)',...v.konu)
          for(const [id,ad,neden] of v.eski) {
            const r=bul(id)
            if(!r.sil && kat(r.konu)===kat(v.yeni)) yer(r,konuAdi(ad,true),neden)
          }
        }
        sil()
        return tur
      })
    },
    konuVerisi(){
      const haric:Record<Id,string[]>={}
      for(const {id,konu} of vt.hepsi<{id:Id,konu:string}>('select * from haric order by rowid'))
        (haric[id]??=[]).push(konu)
      return {surum,adlar:konular().map(k=>k.ad),
        notlar:vt.hepsi<Ornek>('select id,konu,metin from nt where sil=0 and metin not in (?,?) order by rowid',...seste),
        acma:vt.hepsi<{kod:HazirKod}>('select kod from acma').map(r=>r.kod),haric}
    },
    bekleyen:()=>notlar({konu:KUTU,en:-1}),
    haric:id=>vt.hepsi<{konu:string}>('select konu from haric where id=? order by rowid',id).map(q=>q.konu),
    reddet:(idler,konu)=>is('konu',idler,()=>{
      for(const id of idler) {
        const r=bul(id)
        if(r.konu===konu) sql('delete from haric where id=? and konu=?',id,konu)
        else sql('insert or replace into haric values(?,?)',id,konu)
      }
    }),
    acma:(kod,engelle)=>is('konu',[],()=>{
      sql(engelle?'insert or ignore into acma values(?)':'delete from acma where kod=?',kod)
    }),
    onerKoy:(id,oner,rev)=>is('oneri',[id],()=>ek(id,rev,{oner})),
    kuskuKoy:(id,kusku,rev)=>is('oneri',[id],()=>ek(id,rev,{kusku})),
    sesKoy:(id,varMi)=>is('ses',[id],()=>{
      yerel.calistir('insert into ses(id,var) values(?,?) on conflict(id) do update set var=excluded.var',id,Number(varMi))
    }),
    korunacakSesler(){
      const koru=new Set<Id>(),sil=new Set<Id>()
      for(const {veri} of vt.hepsi<Adim>("select veri from gecmis where tur in ('metin','sil')")) {
        const v:Gecmis=JSON.parse(veri)
        if('idler' in v) for(const id of v.idler) sil.add(id)
        if('id' in v && seste.includes(v.eski)) koru.add(v.id)
      }
      for(const r of vt.hepsi<Satir>('select id,sil from nt where metin in (?,?)',...seste))
        if(!r.sil || sil.has(r.id)) koru.add(r.id)
      return koru
    },
    bakim(gun=30){
      const sinir=saat.simdi()-gun*86400000
      vt.islem(()=>{
        sql('delete from gecmis where an<?',sinir)
        const dursun=new Set(vt.hepsi<Adim>("select * from gecmis where tur='sil'").flatMap(s=>(JSON.parse(s.veri) as {idler:Id[]}).idler))
        for(const {id,veri} of vt.hepsi<Satir>('select * from nt where sil=1 and metin<>?',SILINDI)) {
          const v:Durum=JSON.parse(veri)
          if(v.yz>=sinir || dursun.has(id)) continue
          sql('update nt set metin=?,konu=?,veri=? where id=?',SILINDI,KUTU,
            json({...v,dalga:null,sure:null,neden:null,oner:null,kusku:[]}),id)
          const x=dalOku(id)
          if(x) dalYaz(id,{...x,L:[]})
          sql('delete from haric where id=?',id)
          yerel.calistir('delete from ses where id=?',id)
        }
        // Yaşayan notun yanında kalmış silinmiş yazılar.
        for(const {id} of vt.hepsi<{id:string}>('select id from dal')) {
          const x=dalOku(id)!, L=x.L?.filter(a=>a.mz>=sinir || !olu(a,x.K))
          if(L?.length && L.length<x.L!.length) dalYaz(id,{...x,L})
        }
      })
    },
    durum,yeniCihaz:()=>toplu(yeniCihaz),
    birles:u=>is('birles',[u.id],()=>birles(durumDogrula(u))),
    ayir:x=>is('birles',[x.id],()=>{
      const u=durumDogrula(x),r=al(u.id)
      if(!r) return
      const m=!r.sil && r.mz>u.mz && r.metin!==u.metin
      const y=r.yz>u.yz && (r.konu!==u.konu || r.sil!==u.sil)
      if(m && !u.sil && Object.keys(u.mv).length) kopya(u,r)
      // Silen, aynı sayıyı taşıyan öteki yazıyı hiç görmemiştir. Sayısı küçükse zaten bildiğimiz eski hâl olabilir.
      if(r.sil && !u.sil && r.mz>u.mz && r.metin!==u.metin && kimlikler().some(c=>u.mv[c]!==undefined && u.mv[c]===r.mv[c])) kopya(u,u)
      if(m) { r.mv=art(r.mv); dalKes(r,'metin') }
      if(y) { r.yv=art(r.yv); if(r.sil) dalYaz(r.id,null); else dalKes(r,'yer') }
      if(m||y) { yaz(r); sirala(r.id) }
    }),
    get kimlikler(){return kimlikler()},
    bilgi(k,v){if(v===undefined) return bilgi(k); koy(k,v); return v},
    siradakiler:(en=200)=>vt.hepsi<Sira>('select id,no from sira order by no limit ?',en).map(({id,no})=>({id,no})),
    onayla:l=>toplu(()=>{for(const {id,no} of l) sql('delete from sira where id=? and no=?',id,no)}),
    say:()=>vt.tek<{n:number}>('select count(*) n from sira')!.n,
    tumu:()=>vt.hepsi<{id:Id,sil:number}>('select id,sil from nt'),
    sirayaKoy:sirala,
    yazisizYap(l,ekle) {
      koy('esit_sade',json([...(ekle?JSON.parse(bilgi('esit_sade')||'[]'):[]),...l]))
      if(ekle) for(const id of l) dalYaz(id,null)
      else sql('delete from dal')
    },
    sirayiKur(l){sql('delete from sira'); for(const id of l) sirala(id)},
    islenen:()=>new Set(vt.hepsi<{ad:string}>('select ad from esit').map(r=>r.ad)),
    isle(ad){sql('insert or ignore into esit values(?)',ad)},
    toplu,
    *disariAktar(idler) {
      const sec=idler && new Set(idler), yollar=new Set<string>()
      let once:Sorgu['once']
      for(;;) {
        const sayfa=notlar({once})
        if(!sayfa.length) break
        for(const n of sayfa) {
          once={id:n.id,tarih:n.tarih}
          if(sec && !sec.has(n.id)) continue
          const ad=n.konu+'/'+dosyaAdi(n).slice(0,-3)
          let yol=ad+'.md', i=1
          while(yollar.has(kat(yol))) yol=ad+' '+(++i)+'.md'
          yollar.add(kat(yol))
          yield {id:n.id,yol,icerik:govde(n)}
        }
      }
    }
  }
  return d
}
