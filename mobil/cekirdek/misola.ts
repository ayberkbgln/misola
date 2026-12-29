import type { Id, Saat, Dil, Zamanlayici } from './temel.ts'
import type { Defter, Not, Konu, Sorgu, IslemTuru, Tasima, MdDosya } from './defter.ts'
import type { Kayit } from './kayit.ts'
import type { Yer } from './konu.ts'
import type { Anlam } from './parca.ts'
import type { Hazir } from './hazir.ts'
import { KUTU, ANLAMADIM } from './defter.ts'

export interface Misola {
  readonly defter: Defter
  readonly kayit: Kayit

  baslat(): Promise<void>
  kapat(): Promise<void>

  bugun(): Not[]
  not(id: Id): Not | null
  notlar(s?: Sorgu): Not[]
  konular(): Konu[]
  yakin(id: Id, en?: number): Not[]

  yaz(metin: string, konu?: string): Promise<Id>
  duzenle(id: Id, metin: string, rev: number): number | null
  konuya(idler: readonly Id[], ad: string): Tasima
  konuAc(ad: string): string
  adlandir(eski: string, yeni: string): number | null
  birlestir(kaynak: string, hedef: string): number | null
  sil(idler: readonly Id[]): number | null
  geriAl(no?: number): IslemTuru | 'degismis' | null
  kutuyaAl(id: Id, grupNo?: number): void

  oneriler(id: Id): readonly {
    ad: string
    renk: string
    yeni: boolean
  }[]

  onerileriYenile(): Promise<number>
  anlamGeldi(): Promise<void>
  dilDegisti(): Promise<void>
  bellekUyarisi(): Promise<void>
  disariAktar(idler?: readonly Id[]): Iterable<MdDosya>
}

export function misolaKur(o: {
  defter: Defter
  kayit: Kayit
  yer: Yer
  anlam: () => Anlam | null
  hazir: Hazir
  saat: Saat
  zaman: Zamanlayici
  dil: () => Dil
}): Misola {
  const {defter:d,kayit,yer,hazir,anlam,saat,zaman}=o
  let kapali=false, sira=0
  const kur=()=>yer.kur(d.konuVerisi())
  function acma(ad:string,kapat:boolean) {
    const kod=hazir.kod(ad)
    if(kod) d.acma(kod,kapat)
  }
  function istemedi(idler:readonly Id[],ad:string) {
    if(!idler.length || ad===KUTU) return
    d.reddet(idler,ad)
    if(!d.konuVar(ad)) acma(ad,true)
    for(const id of idler) {
      const n=d.not(id)
      if(n && !n.sil && n.konu===KUTU)
        d.onerKoy(id,yer.oner(n.metin,d.haric(id)),n.rev)
    }
  }
  function istedi(idler:readonly Id[]) {
    for(const id of idler) {
      const n=d.not(id)
      if(n && !n.sil && d.haric(id).includes(n.konu)) d.reddet([id],n.konu)
    }
  }
  const birak=d.dinle(e=>{
    if(e.tur==='oneri' || e.tur==='ses') return
    kur()
    if(e.tur==='eklendi') for(const id of e.idler) {
      const n=d.not(id)
      if(n?.neden?.tur==='söyledin') acma(n.konu,false)
    }
  })
  async function onerileriYenile() {
    const no=++sira
    const model=anlam()
    if(model) {
      await model.tamamla(yer.yazilar(),()=>kapali || no!==sira)
      if(kapali || no!==sira) return 0
      kur()
    }
    let say=0
    for(const n of d.bekleyen()) {
      if(kapali || no!==sira) break
      if(n.metin===ANLAMADIM) continue
      const oner=yer.oner(n.metin,d.haric(n.id))
      if(JSON.stringify(oner)!==JSON.stringify(n.oner) && d.onerKoy(n.id,oner,n.rev)) {
        if(++say%16===0) await zaman.nefes()
      }
    }
    return say
  }
  const m:Misola={
    defter:d,kayit,
    async baslat(){
      kur()
      await kayit.kurtar()
      await onerileriYenile()
    },
    async kapat(){
      kapali=true
      await kayit.kapat()
      birak()
      await anlam()?.birak()
      d.kapat()
    },
    bugun:()=>d.notlar({gun:saat.tarih(saat.simdi()).slice(0,10),en:-1}),
    not:d.not,notlar:d.notlar,konular:d.konular,duzenle:d.duzenle,sil:d.sil,disariAktar:d.disariAktar,
    yakin:(id,en)=>yer.yakin(id,en).map(d.not).filter((n):n is Not=>!!n && !n.sil),
    async yaz(metin,konu){
      const y=konu ? {metin,konu,neden:null,oner:null} : await yer.bul(metin)
      const yeni=y.konu && !d.konuVar(y.konu)
      const id=d.ekle({...y,kaynak:'yazi'})
      if(konu) acma(konu,false)
      if(yeni && y.konu) d.tasi(yer.bekleyen(y.konu),y.konu,{secilen:[id],acan:id})
      return id
    },
    konuAc(ad){
      const a=d.konuAc(ad)
      acma(a,false)
      return a
    },
    konuya(idler,ad){
      const eski=new Map(idler.map(id=>[id,d.not(id)?.konu]))
      const yeni=!d.konuVar(ad)
      const a=yeni?m.konuAc(ad):d.konuAdi(ad)
      const ek=yeni?yer.bekleyen(a):[]
      const t=d.tasi([...idler,...ek],a,{secilen:idler})
      istedi(idler)
      if(a===KUTU) for(const k of new Set(eski.values()))
        if(k) istemedi(t.tasinan.filter(id=>eski.get(id)===k),k)
      return t
    },
    adlandir(eski,yeni){
      const ad=d.konuAdi(eski)
      const no=d.adlandir(ad,yeni)
      if(!d.konuVar(ad)) acma(ad,true)
      const hedef=d.konuAdi(yeni)
      const ids=Object.entries(d.konuVerisi().haric).filter(([,l])=>l.includes(ad)&&!l.includes(hedef)).map(([id])=>id)
      if(ids.length) d.reddet(ids,hedef)
      return no
    },
    birlestir(a,b){
      const no=d.birlestir(a,b)
      if(!d.konuVar(a)) acma(a,true)
      return no
    },
    geriAl(no){
      const v=d.islem(no), sonuc=d.geriAl(no)
      if(sonuc==='yer' && v?.hedef) {
        const idler=(v.secilen??v.idler).filter(id=>!d.not(id)?.sil)
        istedi(idler)
        istemedi(idler.filter(id=>d.not(id)?.konu!==v.hedef),v.hedef)
      }
      return sonuc
    },
    kutuyaAl(id,grupNo){
      const ad=d.not(id)?.konu
      if(grupNo && d.islem(grupNo)?.idler.includes(id)) m.geriAl(grupNo)
      if(ad && ad!==KUTU && d.not(id)?.konu===ad) m.konuya([id],KUTU)
    },
    oneriler:id=>(d.not(id)?.oner??[]).map(ad=>({ad,renk:d.renk(ad),yeni:!d.konuVar(ad)})),
    onerileriYenile,
    async anlamGeldi(){await onerileriYenile()},
    async dilDegisti(){kur();await onerileriYenile()},
    async bellekUyarisi(){sira++;await anlam()?.birak()}
  }
  return m
}
