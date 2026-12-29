import * as kasa from 'expo-secure-store'
import { bayt,hex,type Anahtar,type Depo } from '../../cekirdek/esit.ts'
import type { Defter } from '../../cekirdek/defter.ts'

const ad='misola.kasa',aday='misola.aday',ayar={keychainAccessible:kasa.WHEN_UNLOCKED_THIS_DEVICE_ONLY}

export async function anahtarDeposu(d:Defter):Promise<Depo>{
  const kur=d.bilgi('kurulum')
  if(!kur) throw new Error()
  for(const k of [ad,aday]){
    const t=await kasa.getItemAsync(k,ayar)
    if(t&&JSON.parse(t).kur!==kur) await kasa.deleteItemAsync(k,ayar)
  }
  function oku(k:string){
    const t=kasa.getItem(k,ayar)
    if(!t) return null
    const o=JSON.parse(t)
    if(o.kur!==kur||!/^[0-9a-f]{24}$/.test(o.kasa)) return null
    return {kasa:o.kasa,ham:bayt(o.ham,16)}
  }
  const yaz=(k:string,a:Anahtar|null)=>kasa.setItem(k,a?JSON.stringify({kur,kasa:a.kasa,ham:hex(a.ham)}):'',ayar)
  return {oku:()=>oku(ad),yaz:a=>yaz(ad,a),adayOku:()=>oku(aday),adayYaz:a=>yaz(aday,a)}
}
