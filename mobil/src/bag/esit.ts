import { AppState } from 'react-native'
import type { Defter } from '../../cekirdek/defter.ts'
import { anahtarOku,AnahtarYanlis,Bekle,esitYap,Giris,hata,Iptal,KasaVar,KasaYok,kodB,kodOku,
  type Depo,type EsitDurum,type Hal } from '../../cekirdek/esit.ts'
import { anahtarDeposu } from './anahtar.ts'
import { drive } from './drive.ts'
import { belirtec,cik,gir,girisIptal,googleKur,hazir } from './google.ts'
import { sifre } from './sifre.ts'
import { depo } from './depo.ts'

export type Durum=EsitDurum & {hazir:0|1,mesgul:0|1,eslestir:0|1}
export type Kod={yazi:string,bitis:number,kapat():void}
export type Yon='katil'|'ekle'
type Esit=ReturnType<typeof esitYap>
const ilk:Durum={hal:'kapali',acik:0,son:0,bekleyen:0,bozuk:0,bekle:0,hazir:0,mesgul:0,eslestir:0}
const durum=depo(ilk)
export const esitDurum=durum
/** Ekrana söylenecek sonuç. kasaVar: bu hesapta notlar var, öteki cihazın kodu gerek. */
export type Sonuc=Hal|'iptal'|'kasaVar'
const koy=(v:Partial<Durum>)=>durum.koy({...durum.al(),...v})
const yer=drive((u,o)=>fetch(u,o),belirtec)
let e:Esit|undefined,d:Defter,ana:Depo,nesil=0,bitir=()=>{},engelle=0
let on=AppState.currentState==='active',yukle:()=>Promise<void>,temizle=()=>{}
let zaman:ReturnType<typeof setTimeout>|undefined,gecikme:ReturnType<typeof setTimeout>|undefined
const simdi=()=>Date.now()
function bak(g:number){if(g!==nesil) throw new Iptal()}
function bildir(){
  const v=e!.durum()
  koy(v)
  if(v.bekle) engelle=simdi()+v.bekle*1000
}
function planla(){
  clearTimeout(zaman)
  if(on&&durum.al().acik) zaman=setTimeout(()=>void tur(),engelle>simdi()?engelle-simdi():60000)
}
function sorun(x:unknown){
  const bekle=x instanceof Bekle?x.sn:0
  if(bekle) engelle=simdi()+bekle*1000
  koy({hal:hata(x),bekle})
}
async function tur(){
  const g=nesil
  if(!on||!e||!durum.al().acik) return
  if(simdi()<engelle) return planla()
  koy({mesgul:1})
  try {await e.tur()}
  catch(x){if(g===nesil) sorun(x)}
  finally {if(g===nesil){koy({mesgul:0}); planla()}}
}
function dur(){
  nesil++
  e?.iptal()
  bitir()
  clearTimeout(zaman); clearTimeout(gecikme)
  yer.iptal()
  engelle=0
}
export function esitlemeKur(defter:Defter){
  dur(); temizle()
  d=defter
  e=undefined
  let is:Promise<void>|undefined
  async function kur(){
    const g=nesil
    googleKur(defter.bilgi('kurulum')!)
    const a=await anahtarDeposu(defter)
    if(yukle!==dene) return
    ana=a
    e=esitYap({defter,yer,sifre,depo:ana,saat:{simdi},haber:bildir})
    if(durum.al().mesgul||g!==nesil&&d.bilgi('esit_acik')!=='1') return
    e.ac()
    if(durum.al().acik) void tur()
  }
  function dene(){
    return is??=kur().catch(()=>{
      is=undefined
      if(yukle===dene) koy({hal:'anahtar'})
    })
  }
  yukle=dene
  durum.koy({...ilk,hazir:hazir()?1:0})
  const olay=AppState.addEventListener('change',h=>{
    on=h==='active'
    if(!on) clearTimeout(zaman)
    else if(!durum.al().mesgul) void (e?tur():yukle())
  })
  const birak=d.dinle(o=>{
    if(['birles','oneri','ses'].includes(o.tur)) return
    koy({bekleyen:d.say()})
    clearTimeout(gecikme)
    if(on&&durum.al().acik) gecikme=setTimeout(()=>void tur(),1500)
  })
  temizle=()=>{olay.remove(); birak()}
  void yukle()
}
async function calis(f:(g:number,e:Esit)=>Promise<void>):Promise<Sonuc>{
  const g=nesil
  try {
    await yukle()
    bak(g)
    if(!e) return 'anahtar'
    if(!hazir()) throw new Giris()
    koy({mesgul:1})
    await f(g,e)
    bak(g)
    if(e.durum().acik){
      bitir()
      koy({eslestir:0})
      await tur()
      bak(g)
      if(e.durum().hal==='kasa') return 'kasa'
    }
    return 'tamam'
  } catch(x){
    if(g!==nesil||x instanceof Iptal) return 'iptal'
    if(x instanceof KasaVar){koy({hal:'kapali',eslestir:1}); return 'kasaVar'}
    if(x instanceof KasaYok||!e?.durum().acik) sorun(x)
    return hata(x)
  } finally {if(g===nesil) koy({mesgul:0})}
}
function kodGoster(yenile?:(kod:Kod)=>void):Kod{
  bitir()
  const anahtar=e?.anahtar()
  if(anahtar) return {yazi:'MISOLA:A:'+anahtar.replace(/-/g,''),bitis:0,kapat(){}}
  if(!e||!durum.al().eslestir) throw new Giris()
  const g=nesil,esit=e
  let b=kodB(sifre),acik=true,t:ReturnType<typeof setTimeout>
  const canli=()=>acik&&g===nesil&&simdi()<b.bitis
  function kapat(){acik=false; clearTimeout(t)}
  const kod={get yazi(){return b.yazi},get bitis(){return b.bitis},kapat}
  bitir=kapat
  async function dene(){
    if(!acik||g!==nesil) return
    if(on&&!canli()){
      b=kodB(sifre)
      koy({})
      yenile?.(kod)
      if(!canli()) return
    }
    if(on&&!durum.al().mesgul&&simdi()>=engelle){
      try {
        const ham=await b.dene(yer,(h,k)=>esit.katil(h,k,canli),canli,()=>g===nesil)
        if(ham&&g===nesil){
          kapat()
          koy({eslestir:0})
          return tur()
        }
      } catch(x){if(canli()&&!esit.durum().acik) sorun(x)}
    }
    if(acik) t=setTimeout(()=>void dene(),2000)
  }
  t=setTimeout(()=>void dene(),2000)
  return kod
}
export const esitleme={
  durum:durum.al,dinle:durum.dinle,simdi:tur,kodGoster,
  anahtar:()=>e?.anahtar()??null,
  cihazlar:()=>e?.cihazlar()??[],
  ac(){
    dur()
    koy({acik:0,mesgul:1,eslestir:0})
    return calis(async(g,e)=>{
      try {await gir()}
      catch(x){                                          // yeniden girişten vazgeçti, bağlantı eskisi gibi kalır
        bak(g)
        if(d.bilgi('esit_acik')==='1'){e.ac(); sorun(x)}
        throw x
      }
      bak(g)
      if(d.bilgi('esit_acik')==='1'){
        e.ac()
        if(e.durum().acik) return
        const l=await yer.liste()
        bak(g)
        if(!l.some(x=>x.ad==='kasa.json')) throw new KasaYok()
        throw new KasaVar()
      }
      await e.kur(ana.oku())
    })
  },
  vazgec(){
    if(durum.al().acik) return
    dur()
    koy({mesgul:0,eslestir:0,hal:'kapali',bekle:0})
    if(d.bilgi('esit_acik')==='1'){
      girisIptal()
      e?.ac()
      void tur()
    } else void cik().catch(()=>{})
  },
  kapat(){
    dur()
    if(e) e.birak()
    else d?.bilgi('esit_acik','0')
    koy({...ilk,hazir:hazir()?1:0})
    void cik().catch(()=>{})
  },
  kodOkundu:(yazi:string,yon:Yon)=>calis(async(g,e)=>{
    const k=kodOku(yazi,sifre)
    if(yon==='ekle'&&k[0]==='B'&&e.durum().acik) await e.cevap(k[1],k[2])
    else if(yon==='katil'&&k[0]==='A'&&!e.durum().acik&&durum.al().eslestir){
      bitir()
      await e.katil(k[1],undefined,()=>g===nesil)
    } else throw new AnahtarYanlis()
  }),
  anahtarYaz:(yazi:string)=>calis(async(g,e)=>{
    if(!durum.al().eslestir) throw new Giris()
    bitir()
    await e.katil(anahtarOku(yazi,sifre),undefined,()=>g===nesil)
  })
}
