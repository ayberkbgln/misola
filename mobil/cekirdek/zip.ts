import { crc32, MisolaHata, utf8 } from './temel.ts'

export function zipYaz(dosyalar:Iterable<{yol:string,icerik:Uint8Array}>):Uint8Array {
  const liste=[]
  const yollar=new Set<string>()
  let boy=0, merkez=0
  for(const {yol,icerik} of dosyalar) {
    const ad=utf8(yol)
    if(!yol || /[\\:\x00]/.test(yol) || yol.split('/').some(a=>!a || a==='.' || a==='..') ||
       ad.length>65535 || yollar.has(yol)) throw new MisolaHata('gecersiz','Geçersiz ZIP yolu')
    yollar.add(yol)
    liste.push({ad,icerik,crc:crc32(icerik),bas:boy})
    boy+=30+ad.length+icerik.length
    merkez+=46+ad.length
  }
  if(boy+merkez+22>=2**32 || liste.length>=65535) throw new MisolaHata('gecersiz','ZIP sınırı aşıldı')
  const b=new Uint8Array(boy+merkez+22),v=new DataView(b.buffer)
  let i=0
  function k(n:number){v.setUint16(i,n,true);i+=2}
  function u(n:number){v.setUint32(i,n,true);i+=4}
  function ekle(x:Uint8Array){b.set(x,i);i+=x.length}
  for(const dizin of [false,true]) for(const {ad,icerik,crc,bas} of liste) {
    u(dizin?0x02014b50:0x04034b50)
    if(dizin) k(20)
    k(20); k(0x800); k(0); k(0); k(33)
    u(crc); u(icerik.length); u(icerik.length)
    k(ad.length); k(0)
    if(dizin) { k(0); k(0); k(0); u(0); u(bas) }
    ekle(ad)
    if(!dizin) ekle(icerik)
  }
  u(0x06054b50); u(0); k(liste.length); k(liste.length); u(merkez); u(boy); k(0)
  return b
}
