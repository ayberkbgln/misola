import type { Id, Dil, Tarih, Kimlik, Saat, Zamanlayici, Vt } from './temel.ts'
import { MisolaHata } from './temel.ts'
import type { Bitis, BitisAyari, Pcm, Vad, Ornekleyici, WavBilgi } from './ses.ts'
import { algilayiciKur, BLOK, dalgaKur, db, duzey, gurluk, HIZ, ornekleyiciKur, wavOku, yorum } from './ses.ts'
import type { Cozum, Whisper, YaziAyari } from './yazi.ts'
import { anlasildi, degerlendir, yankisiz } from './yazi.ts'
import type { Defter } from './defter.ts'
import { ANLAMADIM } from './defter.ts'
import type { Yer, Yerlesim } from './konu.ts'

export type Asama =
  | 'hazir' | 'basliyor' | 'dinliyor' | 'kapatiliyor'
  | 'bekliyor' | 'yaziyor' | 'yerlestiriyor'
  | 'kaydediyor' | 'hata'

export interface IsBilgi {
  id: Id
  tarih: Tarih
  dil: Dil
  dosya: string
  asama: Asama
  tamamlananOrnek: number
  cozumler: readonly Cozum[]
  bitis: Bitis | null
}

type IsKaydi=IsBilgi & {ornekler:number[],iptal?:boolean}

export interface SesDosyasi {
  tara(): Promise<readonly string[]>
  boyut(yol: string): Promise<number>
  oku(yol: string, bas: number, adet: number): Promise<Uint8Array>
  sakla(id: Id, yol: string): Promise<void>
  sesYolu(id: Id): Promise<string | null>
  sil(yol: string): Promise<void>
  eskit(koru: ReadonlySet<Id>, gun: number, mb: number): Promise<void>
}

export interface Mikrofon {
  izin(iste: boolean): Promise<boolean>
  basla(
    yol: string,
    veri: (p: Pcm) => void,
    kesildi: (neden: Bitis) => void
  ): Promise<void>
  bitir(): Promise<void>
  vazgec(): Promise<void>
}

export interface KayitAyari extends YaziAyari {
  sesSakla: 'hemen' | '30gun'
  bitis: BitisAyari
}

export interface KayitDurumu {
  asama: Asama
  id: Id | null
  sure: number
  seviye: number
  konusuyor: boolean
  bekleyen: number
}

export type KayitOlay =
  | { tur: 'durum'; durum: KayitDurumu }
  | { tur: 'seviye'; id: Id; deger: number; sure: number }
  | { tur: 'bos'; id: Id; neden: Bitis | 'vazgecti' }
  | { tur: 'ara'; id: Id; metin: string }
  | {
      tur: 'bitti'
      id: Id
      anladi: boolean
      kurtarildi: boolean
      yeniKonu: boolean
      tasinan: number
      geriNo: number | null
    }
  | { tur: 'hata'; id: Id | null; hata: MisolaHata; sesKorundu: boolean }

export interface Kayit {
  durum(): KayitDurumu
  dinle(f: (o: KayitOlay) => void): () => void
  basla(): Promise<Id>
  bitir(neden?: Bitis): Promise<void>
  vazgec(id?: Id): Promise<boolean>
  arkaPlan(neden: Bitis): Promise<void>
  onPlan(): Promise<void>
  kurtar(): Promise<number>
  tekrar(id: Id): Promise<void>
  sesYolu(id: Id): Promise<string | null>
  bakim(): Promise<void>
  kapat(): Promise<void>
}

export function kayitKur(o: {
  defter: Defter
  yer: Yer
  saat: Saat
  kimlik: Kimlik
  zaman: Zamanlayici
  mikrofon: Mikrofon
  yerel: Vt
  depo: SesDosyasi
  vad: Vad
  /** Yarım kalan kayıtları inceler. Canlı kaydın durumunu bozmasın diye ayrıdır. */
  taramaVad: Vad
  whisper: Whisper
  ayar: () => KayitAyari
}): Kayit {
  const {defter:d,yerel:vt,mikrofon:m,depo:f,saat,yer,vad,taramaVad,whisper,zaman}=o
  vt.calistir('create table if not exists kayit_is(id text primary key,veri text)')
  const bekleyen=()=>vt.hepsi<{veri:string}>('select veri from kayit_is order by rowid').map(r=>JSON.parse(r.veri) as IsKaydi)
  function isKaydi(id:Id):IsKaydi|null {
    const r=vt.tek<{veri:string}>('select veri from kayit_is where id=?',id)
    return r?JSON.parse(r.veri):null
  }
  function guncelle(i:IsBilgi) {
    vt.calistir('update kayit_is set veri=? where id=?',JSON.stringify(i),i.id)
  }
  function olustur(id:Id,dosya:string,dil:Dil) {
    const i:IsKaydi={id,ornekler:[],dosya,dil,tarih:saat.tarih(saat.simdi()),asama:'basliyor',bitis:null,tamamlananOrnek:0,cozumler:[]}
    vt.calistir('insert into kayit_is values(?,?)',id,JSON.stringify(i))
    return i
  }
  async function tamamla(i:IsBilgi) {
    await f.sil(i.dosya)
    vt.calistir('delete from kayit_is where id=?',i.id)
  }
  async function temizle(i:IsBilgi) {
    try { await tamamla(i) } catch { /* Kalan işi kurtarma temizler. */ }
  }
  const dinleyen=new Set<(o:KayitOlay)=>void>()
  function bildir(e:KayitOlay) { for(const dinle of dinleyen) dinle(e) }
  function hata(e:unknown,i?:IsBilgi,sesKorundu=!!i) {
    bildir({tur:'hata',id:i?.id??null,hata:e instanceof MisolaHata?e:new MisolaHata('disk',String(e),i?.id),sesKorundu})
  }
  const pay=6400
  const uzunluk=(b:WavBilgi)=>Math.ceil(b.bayt*HIZ/(2*b.kanal*b.hiz))
  function oturum(i:IsKaydi,a:KayitAyari) {
    return {i,a,algi:algilayiciKur(a.bitis),olcum:[] as [number,number][],seviye:0,
      parca:new Int16Array(BLOK),adet:0,ornek:null as Ornekleyici|null,
      kurtar:false,veri:Promise.resolve(),dur:null as null|(()=>void),sorun:null as unknown,
      acilis:Promise.resolve(),kapanis:null as Promise<void>|null,kesim:i.tamamlananOrnek,iptalSaat:()=>{}}
  }
  type Is=ReturnType<typeof oturum>
  let aktif:Is|null=null, isci:Is|null=null, kapali=false, arka=false
  let kurtarma:Promise<number>|null=null, kuyruk=Promise.resolve()
  const sirada=new Map<Id,Is>()
  let son:Id|null=null
  function durum():KayitDurumu {
    const k=aktif??isci,s=k?.algi.durum()
    return {asama:k?.i.asama??'hazir',id:k?.i.id??null,sure:(s?.toplam??0)/HIZ,
      seviye:k?.seviye??0,konusuyor:s?.konusuyor??false,bekleyen:sirada.size}
  }
  function asama(k:Is,a:Asama) {
    k.i.asama=a
    bildir({tur:'durum',durum:durum()})
  }
  async function baslik(i:IsBilgi) {
    const boy=await f.boyut(i.dosya)
    if(!boy) return null
    return wavOku(await f.oku(i.dosya,0,Math.min(4096,boy)),boy)
  }
  // Kesirli fazı korumak için okumaya önceki tam saniyeden başla.
  async function oku(i:IsBilgi,b:WavBilgi,ilk:number,son:number,ver:(p:Int16Array)=>void|Promise<void>) {
    const r=ornekleyiciKur(b.hiz,b.kanal)
    let n=Math.floor(Math.max(0,ilk-128)/HIZ)*HIZ
    const adim=2*b.kanal
    let konum=n/HIZ*b.hiz*adim
    const sinir=Math.min(b.bayt,Math.ceil((son+128)*b.hiz/HIZ)*adim)
    async function ilet(p:Int16Array) {
      const bas=Math.max(0,ilk-n),bit=Math.min(p.length,son-n)
      if(bit>bas) await ver(p.subarray(bas,bit))
      n+=p.length
    }
    while(konum<sinir && n<son) {
      const adet=Math.min(65536,sinir-konum)
      const x=await f.oku(i.dosya,b.bas+konum,adet)
      if(x.length!==adet) throw new MisolaHata('disk','Ses eksik okundu',i.id)
      const v=new DataView(x.buffer,x.byteOffset,x.length)
      const p=new Int16Array(adet/2)
      for(let j=0;j<p.length;j++) p[j]=v.getInt16(j*2,true)
      await ilet(r.ver(p))
      konum+=adet
    }
    await ilet(r.bitir())
    if(n<son) throw new MisolaHata('ses','Ses henüz tamamlanmadı',i.id)
  }
  async function coz(k:Is,b:WavBilgi,bit:number) {
    const {i}=k
    const bas=i.tamamlananOrnek || Math.max(0,(k.algi.durum().ilkSes??0)-pay)
    const son=Math.min(bit+pay,uzunluk(b))
    if(bit<=i.tamamlananOrnek || k.i.iptal) return
    const p=new Int16Array(son-bas)
    let j=0
    await oku(i,b,bas,son,q=>{p.set(q,j);j+=q.length})
    if(k.i.iptal) return
    const is=whisper.coz(p,k.a)
    k.dur=()=>is.dur()
    let c:Cozum
    try { c=await is.sonuc } finally { k.dur=null }
    if(k.i.iptal) return
    c=yankisiz(c,k.a.sozluk)
    i.cozumler=[...i.cozumler,c]
    i.ornekler.push(c.metin ? p.length : 0)              // boş bölüm süreye girmez
    i.tamamlananOrnek=bit
    guncelle(i)
    if(aktif===k) bildir({tur:'ara',id:i.id,metin:i.cozumler.map(q=>q.metin).join(' ')})
  }
  function kesin(k:Is,bit:number) {
    k.kesim=bit
    kuyruk=kuyruk.then(async()=>{
      if(k.i.iptal || k.sorun) return
      const b=await baslik(k.i)
      if(!b || b.sure*HIZ<bit) throw new MisolaHata('disk','Canlı ses yazılmadı',k.i.id)
      await coz(k,b,bit)
    }).catch(e=>{if(!k.i.iptal) k.sorun=e})
  }
  async function incele(k:Is,p:Int16Array,dosya?:WavBilgi) {
    for(let j=0;j<p.length && !k.i.iptal;) {
      const adet=Math.min(BLOK-k.adet,p.length-j)
      k.parca.set(p.subarray(j,j+adet),k.adet)
      j+=adet
      k.adet+=adet
      if(k.adet===BLOK) await blok(k,dosya)
    }
  }
  async function blok(k:Is,dosya?:WavBilgi) {
    if(k.adet<BLOK) k.parca.fill(0,k.adet)
    const q=await (dosya?taramaVad:vad).ver(k.parca)
    k.olcum.push([db(k.parca.subarray(0,k.adet)),q])
    const neden=k.algi.ver(k.adet,q), s=k.algi.durum()
    k.adet=0
    const bit=s.sonSes??0
    if(!dosya && aktif===k && !k.i.bitis) {
      k.seviye=gurluk(k.parca)
      bildir({tur:'seviye',id:k.i.id,deger:k.seviye,sure:s.toplam/HIZ})
      if(neden) void kapat(k,neden)
    }
    const uzun=bit-k.kesim
    const kes=uzun>18*HIZ && s.toplam-bit>=.55*HIZ ? bit :
      uzun>=30*HIZ+pay ? k.kesim+30*HIZ : 0
    if(kes && dosya) {
      await coz(k,dosya,kes)
      k.kesim=kes
    } else if(kes && !k.i.bitis && !k.sorun) kesin(k,kes)
  }
  async function bitirIs(k:Is,kurtarildi:boolean) {
    const {i,a}=k, {id}=i
    if(d.not(id)) { await temizle(i); return false }
    const b=await baslik(i)
    // Arka plana geçerken son mikrofon bildirimleri JS'ye ulaşmayabilir.
    if(b && (kurtarildi || uzunluk(b)>k.algi.durum().toplam)) {
      await taramaVad.sifirla()
      k.algi.sifirla()
      k.olcum=[]
      k.adet=0
      await oku(i,b,0,uzunluk(b),p=>incele(k,p,b))
      if(k.adet && !i.iptal) await blok(k,b)
    }
    if(i.iptal) return false
    const s=k.algi.durum()
    if(!b && s.sozlu) throw new MisolaHata('disk','Kayıt dosyası bulunamadı',id)
    if(!b || s.sozlu<a.bitis.azMs*16 || !s.sonSes) {
      await tamamla(i)
      bildir({tur:'bos',id,neden:i.bitis??'bos'})
      return false
    }
    if(uzunluk(b)<s.sonSes) throw new MisolaHata('disk','Ses yarım yazıldı',id)
    asama(k,'yaziyor')
    while(!i.iptal && s.sonSes-i.tamamlananOrnek>30*HIZ) await coz(k,b,i.tamamlananOrnek+30*HIZ)
    await coz(k,b,s.sonSes)
    if(i.iptal) return false
    const ilk=Math.max(0,(s.ilkSes??0)-pay)
    const son=Math.min(s.sonSes+pay,uzunluk(b))
    const dalga=dalgaKur(son-ilk)
    await oku(i,b,ilk,son,dalga.ver)
    if(i.iptal) return false
    const g=degerlendir({dil:i.cozumler[0]?.dil??i.dil,metin:i.cozumler.map(q=>q.metin).join(' '),
      bolumler:i.cozumler.flatMap(q=>q.bolumler)},a)
    if(i.cozumler.length>1) {
      const bolumler=i.cozumler.map((c,j)=>[i.ornekler[j]!,degerlendir(c,a).anladi] as const)
      g.anladi=!!g.tahmin && anlasildi(bolumler,a.guven.minAnlasilanPay)
    }
    asama(k,'yerlestiriyor')
    let y:Yerlesim=g.anladi ? await yer.bul(g.tahmin) : {metin:ANLAMADIM,konu:null,oner:null,
      neden:{tur:'anlasilmadi',tahmin:g.tahmin,sebep:yorum(...duzey(k.olcum))}}
    const ses=!g.anladi || a.sesSakla!=='hemen'
    if(i.iptal) return false
    asama(k,'kaydediyor')
    if(ses && !i.iptal) await f.sakla(id,i.dosya)
    if(i.iptal) return false
    let yeniKonu=!!y.konu && !d.konuVar(y.konu)
    if(kurtarildi && yeniKonu) {
      y={...y,konu:null,neden:null,oner:[y.konu!]}
      yeniKonu=false
    }
    d.ekle({...y,id,tarih:i.tarih,kaynak:kurtarildi?'kurtarıldı':'ses',ses,
      kusku:g.anladi?g.kusku:[],dalga:dalga.son(),sure:Math.round((son-ilk)/1600)/10})
    let tasinan=0,geriNo:number|null=null
    if(yeniKonu && y.konu) {
      const grup=d.tasi(yer.bekleyen(y.konu),y.konu,{secilen:[id],acan:id})
      tasinan=grup.tasinan.length
      geriNo=grup.no
    }
    await temizle(i)
    bildir({tur:'bitti',id,anladi:g.anladi,kurtarildi,yeniKonu,tasinan,geriNo})
    return true
  }
  function sirala(k:Is,kurtarildi:boolean) {
    sirada.set(k.i.id,k)
    const sonuc=kuyruk.then(async()=>{
      isci=k
      try {
        if(k.i.iptal) return false
        if(k.sorun) throw k.sorun
        return await bitirIs(k,kurtarildi)
      } catch(e) {
        if(!k.i.iptal) { asama(k,'hata'); hata(e,k.i) }
        return false
      } finally {
        if(k.i.iptal) await iptaliBitir(k.i)
        sirada.delete(k.i.id)
        isci=null
        bildir({tur:'durum',durum:durum()})
      }
    })
    kuyruk=sonuc.then(()=>{})
    return sonuc
  }
  function veri(k:Is,p:Pcm) {
    if(aktif!==k || k.i.iptal) return
    const x=p.veri.slice()
    k.veri=k.veri.then(async()=>{
      if(k.i.iptal) return
      k.ornek??=ornekleyiciKur(p.hiz,p.kanal)
      await incele(k,k.ornek.ver(x))
    }).catch(e=>{ k.sorun=e; void kapat(k,'kesinti') })
  }
  async function iptaliBitir(i:IsKaydi) {
    try {
      const ses=await f.sesYolu(i.id)
      if(ses) await f.sil(ses)
      await tamamla(i)
    } catch(e) { hata(e,i) }
    bildir({tur:'bos',id:i.id,neden:'vazgecti'})
  }
  function kapat(k:Is,neden:Bitis):Promise<void> {
    if(aktif!==k) return Promise.resolve()
    if(k.kapanis) return k.kapanis
    k.i.bitis=neden
    k.kapanis=k.acilis.then(async()=>{
      k.iptalSaat()
      asama(k,'kapatiliyor')
      try {
        if(k.i.iptal) await m.vazgec()
        else await m.bitir()
        await k.veri
        if(k.ornek && !k.i.iptal) await incele(k,k.ornek.bitir())
        if(k.adet && !k.i.iptal) await blok(k)
      } catch(e) { k.sorun=e }
      if(k.i.iptal) return iptaliBitir(k.i)
      asama(k,'bekliyor')
      try { guncelle(k.i) } catch(e) { k.sorun=e }
      sirala(k,false)
    },()=>{}).finally(()=>{
      if(aktif===k) aktif=null
      if(k.kurtar) {
        const bekle=Promise.all([kurtarma?.catch(()=>{}),kuyruk])
        void taraSonra(bekle).catch(e=>hata(e))
      }
      bildir({tur:'durum',durum:durum()})
    })
    return k.kapanis
  }
  async function kurtar(tek?:Id) {
    if(kapali) return 0
    if(aktif) { aktif.kurtar=true; return 0 }
    return kurtarma??taraSonra(Promise.resolve(),tek)
  }
  function taraSonra(bekle:Promise<unknown>,tek?:Id) {
    const is=bekle.then(()=>tara(tek)).finally(()=>{if(kurtarma===is) kurtarma=null})
    return kurtarma=is
  }
  async function tara(tek?:Id) {
    const liste=vt.hepsi<{id:Id}>('select id from kayit_is order by rowid').filter(r=>r.id!==aktif?.i.id && !sirada.has(r.id))
    const a=o.ayar()
    for(const yol of await f.tara()) {
      const id=/(?:^|[/\\])([a-f0-9]{20})\.wav$/.exec(yol)?.[1]
      if(id && !vt.tek('select 1 from kayit_is where id=?',id)) liste.push(olustur(id,yol,a.dil))
    }
    let say=0
    for(const {id} of liste) {
      if(tek && id!==tek) continue
      const i=isKaydi(id)
      if(!i) continue
      if(await sirala(oturum(i,{...a,dil:i.dil}),true)) say++
      await zaman.nefes()
    }
    return say
  }
  const kayit:Kayit={
    durum,dinle(f){dinleyen.add(f);return ()=>dinleyen.delete(f)},
    async basla(){
      if(aktif || arka || kapali) throw new MisolaHata('mesgul','Kayıt başlatılamadı')
      const a=o.ayar(),id=o.kimlik.hex(10)
      const k=oturum(olustur(id,id+'.wav',a.dil),a)
      aktif=k
      son=id
      function denetle() {
        if(k.i.bitis) throw new MisolaHata('iptal','Kayıt iptal edildi',id)
      }
      k.acilis=Promise.resolve().then(async()=>{
        denetle()
        const izin=await m.izin(true).catch(e=>{denetle();throw e})
        denetle()
        if(!izin) throw new MisolaHata('izin','Mikrofon izni yok')
        await vad.sifirla()
        denetle()
        await m.basla(k.i.dosya,p=>veri(k,p),neden=>{void kapat(k,neden)})
        if(k.i.bitis) return
        k.iptalSaat=zaman.sonra(a.bitis.enMs,()=>{void kapat(k,'sinir')})
        asama(k,'dinliyor')
      })
      asama(k,'basliyor')
      try { await k.acilis; return id }
      catch(e) {
        aktif=null
        const h=e instanceof MisolaHata?e:new MisolaHata('mikrofon',String(e),id)
        if(h.kod==='izin' || h.kod==='iptal') vt.calistir('delete from kayit_is where id=?',id)
        if(h.kod!=='iptal') hata(h,k.i,h.kod!=='izin')
        else bildir({tur:'durum',durum:durum()})
        throw h
      }
    },
    bitir:(neden='elle')=>aktif?kapat(aktif,neden):Promise.resolve(),
    async vazgec(id=aktif?.i.id??son??isci?.i.id){
      if(!id || d.not(id)) return false
      const k=aktif?.i.id===id?aktif:sirada.get(id)
      const i=k?.i??isKaydi(id)
      if(!i) return false
      i.iptal=true
      guncelle(i)
      k?.dur?.()
      if(!k) await iptaliBitir(i)
      else if(k===aktif) await kapat(k,'elle')
      return true
    },
    arkaPlan(neden){arka=true;return kayit.bitir(neden)},
    async onPlan(){arka=false;await kurtar()},
    kurtar:()=>kurtar(),
    async tekrar(id){await kurtar(id)},
    sesYolu:id=>f.sesYolu(id),
    async bakim(){
      const koru=new Set(d.korunacakSesler())
      for(const i of bekleyen()) koru.add(i.id)
      await f.eskit(koru,o.ayar().sesSakla==='hemen'?0:30,100)
      for(const {id} of vt.hepsi<{id:Id}>('select id from ses where var=1'))
        if(!await f.sesYolu(id)) d.sesKoy(id,false)
    },
    async kapat(){
      if(kapali) return
      kapali=true
      await kayit.bitir('kesinti')
      await kurtarma
      await kuyruk
      await Promise.all([vad.birak(),taramaVad.birak(),whisper.birak()])
      dinleyen.clear()
    }
  }
  return kayit
}
