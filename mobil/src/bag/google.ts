import { Platform } from 'react-native'
import { requireOptionalNativeModule } from 'expo'
import Constants from 'expo-constants'
import * as Kasa from 'expo-secure-store'
import { openAuthSessionAsync } from 'expo-web-browser'
import { Giris,Iptal,hex } from '../../cekirdek/esit.ts'
import { sifre } from './sifre.ts'

type Google={hazir():boolean,belirtec(zorla:boolean,pencere:boolean):Promise<string>,vazgec():Promise<void>,cik():Promise<void>}
const android=Platform.OS==='android'?requireOptionalNativeModule<Google>('MisolaGoogle'):null
const ios=Platform.OS==='ios',id:string=Constants.expoConfig?.extra?.google?.[Platform.OS]?.trim()||''
const istemci=id.endsWith('.apps.googleusercontent.com')?id:id+'.apps.googleusercontent.com'
const donus='com.googleusercontent.apps.'+istemci.split('.')[0]+':/oauth2redirect'
const kapsam='https://www.googleapis.com/auth/drive.appdata'
const ad='misola.google',ayar={keychainAccessible:Kasa.WHEN_UNLOCKED_THIS_DEVICE_ONLY}
let nesil=0,jeton='',son=0,kurulum=''
let silme=Promise.resolve()
class Baglanti extends Error {}
export function googleKur(kur:string){
  nesil++; jeton=''; son=0
  kurulum=kur
  if(ios&&Kasa.getItem(ad,ayar)&&!yenileme()) sil()
}
function sil(){silme=Kasa.deleteItemAsync(ad,ayar).catch(()=>{})}
function yenileme():string{
  const t=Kasa.getItem(ad,ayar)
  if(!t) return ''
  const o=JSON.parse(t)
  return o.kur===kurulum?o.yenileme:''
}
export function hazir(){
  try{return !!id&&(ios||!!android?.hazir())}
  catch{return false}
}
function url64(b:Uint8Array){
  const abc='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
  let t='',x=0,n=0
  for(const c of b){
    x=x<<8|c; n+=8
    while(n>=6){n-=6;t+=abc[x>>n&63]}
  }
  return n?t+abc[(x<<(6-n))&63]:t
}
const form=(p:Record<string,string>)=>Object.entries(p).map(([k,v])=>k+'='+encodeURIComponent(v)).join('&')
async function post(p:Record<string,string>){
  const c=new AbortController(),t=setTimeout(()=>c.abort(),20000)
  try {
    const r=await fetch('https://oauth2.googleapis.com/token',{method:'POST',redirect:'error',signal:c.signal,
      headers:{'Content-Type':'application/x-www-form-urlencoded'},body:form(p)})
    if(!r.ok||r.redirected) throw new Giris()
    return await r.json()
  } catch(e){if(e instanceof Giris) throw e; throw new Baglanti()}
  finally {clearTimeout(t)}
}
async function izin(g:number){
  const state=hex(sifre.rasgele(24)),verifier=url64(sifre.rasgele(32))
  const adres='https://accounts.google.com/o/oauth2/v2/auth?'+form({client_id:istemci,redirect_uri:donus,
    response_type:'code',scope:kapsam,state,code_challenge_method:'S256',access_type:'offline',prompt:'select_account consent',
    code_challenge:url64(sifre.sha256(new TextEncoder().encode(verifier)))})
  const r=await openAuthSessionAsync(adres,donus)
  if(g!==nesil||r.type!=='success'||!r.url.startsWith(donus+'?')) throw new Giris()
  const p=new URLSearchParams(r.url.slice(donus.length+1)),code=p.get('code')
  if(!code||p.has('error')||p.get('state')!==state||p.getAll('state').length!==1||p.getAll('code').length!==1) throw new Giris()
  return post({client_id:istemci,grant_type:'authorization_code',code,redirect_uri:donus,code_verifier:verifier})
}
async function al(zorla:boolean,pencere:boolean){
  if(!hazir()) throw new Giris()
  if(!pencere&&!zorla&&jeton&&Date.now()<son) return jeton
  const g=nesil
  try {
    let t:string,sn=3000
    if(ios){
      await silme
      if(g!==nesil) throw new Iptal()
      const eski=yenileme()
      if(!eski&&!pencere) throw new Giris()
      const o=pencere?await izin(g):await post({client_id:istemci,grant_type:'refresh_token',refresh_token:eski})
      if(g!==nesil) throw new Iptal()
      if(!o?.access_token||pencere&&!o.refresh_token) throw new Giris()
      if(o.refresh_token) Kasa.setItem(ad,JSON.stringify({kur:kurulum,yenileme:o.refresh_token}),ayar)
      t=o.access_token; sn=Number(o.expires_in)||3600
    } else t=await android!.belirtec(zorla,pencere)
    if(g!==nesil||!t) throw new Giris()
    jeton=t; son=Date.now()+1000*(sn-60)
    return t
  } catch(e){
    if(g!==nesil) throw new Iptal()
    if(e instanceof Baglanti) throw e
    throw new Giris()
  }
}
export const belirtec=(zorla:boolean)=>al(zorla,false)
export async function gir(){
  nesil++
  await al(false,true)
}
export function girisIptal(){
  nesil++
  void android?.vazgec().catch(()=>{})
}
/** Yalnız bu telefondaki belirteci siler. İzin geri çekilseydi Google onu bütün cihazlardan kaldırır, öteki cihazların eşitlemesi de dururdu. */
export async function cik(){
  nesil++
  jeton=''; son=0
  if(ios){sil(); await silme}
  else await android?.cik()
}
