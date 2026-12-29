import test from 'node:test'
import assert from 'node:assert/strict'
import { acik_soz, yerKur } from '../konu.ts'
import type { KonuVerisi, Ornek, Yerlesim, KelimePuani } from '../konu.ts'
import { hazirOku } from '../hazir.ts'
import type { Puan } from '../hazir.ts'
import type { Dil } from '../temel.ts'
import { ornekler, model, veri, yonlu } from './ortakA.ts'

const hazir = hazirOku(veri('konular'))
const acik = ornekler<{ t: string, konular: string[], hazir: string[] },{ sonuc: unknown }>('acik_soz')
test('açık söz ' + acik.length, () => {
  for (const { ad, girdi: g, beklenen } of acik)
    assert.deepEqual(acik_soz(g.t,g.konular,g.hazir), beklenen.sonuc, ad)
  const y = yerKur({ hazir, anlam: () => null, dil: () => 'en' })
  assert.equal(y.hemen('Garden: install irrigation').metin, 'Install irrigation')
})

type Girdi = Omit<KonuVerisi,'surum'|'notlar'> & {
  t: string, dil: Dil, yonler: boolean, yonsuz?: string[], notlar: [string,string,string][]
}
type Beklenen = {
  puan: KelimePuani[], sira: Puan<string>[], kararKonu: string | null,
  bul: Yerlesim, oner: string[], bekleyen: Record<string,string[]>, yakin: string[]
}
const liste = ornekler<Girdi,Beklenen>('konu')
test('konu ' + liste.length, yonlu, async () => {
  let olasilik = 0, benzer = 0
  for (const { ad, girdi: g, beklenen: b } of liste) {
    const anlam = g.yonler ? model(g.yonsuz) : null
    const y = yerKur({ hazir, anlam: () => anlam, dil: () => g.dil })
    const notlar = g.notlar.map(([id,konu,metin]) => ({ id, konu, metin }))
    y.kur({ ...g, surum: 1, notlar })
    const k = y.karar(g.t,anlam?.hazir(g.t) ?? null)
    assert.equal(k.konu,b.kararKonu,ad)
    assert.deepEqual(k.puan.map(([a,,c,d]) => [a,c,d]), b.puan.map(([a,,c,d]) => [a,c,d]),ad)
    assert.deepEqual(k.sira.map(a => a[0]),b.sira.map(a => a[0]),ad)
    k.puan.forEach((q,i) => olasilik = Math.max(olasilik,Math.abs(q[1]-b.puan[i]![1])))
    k.sira.forEach((q,i) => benzer = Math.max(benzer,Math.abs(q[1]-b.sira[i]![1])))
    assert.deepEqual(await y.bul(g.t),b.bul,ad)
    assert.deepEqual(y.hemen(g.t),b.bul,ad)
    assert.deepEqual(y.oner(g.t,g.haric.bu),b.oner,ad)
    for (const [a,l] of Object.entries(b.bekleyen)) assert.deepEqual(y.bekleyen(a),l,ad + ' ' + a)
    const son = notlar[notlar.length-1]
    assert.deepEqual(son ? y.yakin(son.id) : [],b.yakin,ad)
  }
  console.log('Konu en büyük fark', { olasilik, benzer })
  assert.ok(olasilik <= 1e-12 && benzer <= 1e-5)
})

test('artımlı sonuçlar baştan kurmayla aynı', yonlu, () => {
  let tohum = 0x4754
  function sec(n: number) {
    tohum = (Math.imul(tohum,1664525) + 1013904223) >>> 0
    return Math.floor(tohum * n / 4294967296)
  }
  const taban = liste.find(r => r.ad === 'eksik0')!.girdi
  const anlam = model(), eksik = new Set(taban.yonsuz)
  let bakis = 0
  const yon = { ...anlam, surum: 1, hazir(t: string) {
    bakis++
    return eksik.has(t) ? null : anlam.hazir(t)
  } }
  const o = { hazir, anlam: () => yon, dil: () => taban.dil }
  const y = yerKur(o)
  const notlar: Ornek[] = []
  const adlar = [...taban.adlar,'Gelen Kutusu']
  const konu = () => adlar[sec(adlar.length)]!
  const metin = () => taban.notlar[sec(taban.notlar.length)]![2]
  const say = [0,0,0,0]
  for (let i = 1; i <= 500; i++) {
    const j = sec(notlar.length), tur = notlar.length < 8 ? 0 : sec(4)
    say[tur] = say[tur]! + 1
    if (tur === 0) notlar.push({ id: String(i), konu: konu(), metin: metin() })
    if (tur === 1) notlar[j]!.konu = konu()
    if (tur === 2) notlar[j]!.metin = metin()
    if (tur === 3) notlar.splice(j,1)
    if (i % 20 === 0) {
      eksik.delete([...eksik][0]!)
      yon.surum++
    }
    const acik = i % 13 === 0 ? adlar.slice(1) : adlar
    const v = { surum: i, notlar, adlar: acik, acma: [], haric: {} }
    bakis = 0
    y.kur(v)
    if (i > 220 && i % 13 !== 1) assert.ok(bakis <= 1)
    const z = yerKur(o)
    z.kur(v)
    const t = metin(), a = anlam.hazir(t)
    assert.deepEqual(y.karar(t,a),z.karar(t,a),String(i))
    assert.deepEqual(y.yerlestir(t,a),z.yerlestir(t,a))
    assert.deepEqual(y.oner(t),z.oner(t))
    assert.deepEqual(y.yakin(notlar[0]!.id),z.yakin(notlar[0]!.id))
    assert.deepEqual(y.yazilar(),z.yazilar())
  }
  console.log('Ekleme, taşıma, düzenleme, silme',say)
})

test('5000 not ve 20 konuda yerleştirme', yonlu, () => {
  const kaynak = model()
  const adlar = [...new Set(liste.flatMap(q => q.girdi.adlar).filter(a => kaynak.hazir(a)))].slice(0,20)
  assert.equal(adlar.length,20)
  const havuz = [...new Set(liste.flatMap(q => q.girdi.notlar.map(r => r[2])))]
  const yazilar = havuz.map(m => [m,kaynak.hazir(m)] as const).filter(q => q[1])
  const yonler = new Map<string,Float32Array>()
  const notlar = Array.from({length:5000},(_,i) => {
    const [m,a] = yazilar[i % yazilar.length]!
    const metin = m + ' ' + i
    yonler.set(metin,a!)
    return { id: String(i), konu: adlar[i%20]!, metin }
  })
  const anlam = { ...kaynak, hazir: (s: string) => yonler.get(s) ?? kaynak.hazir(s) }
  const y = yerKur({ hazir, anlam: () => anlam, dil: () => 'tr' })
  const bas = performance.now()
  y.kur({ surum: 1, adlar, notlar, acma: [], haric: {} })
  const kur = performance.now()-bas
  // Bilgisayar o an başka işle doluysa ölçüm uzar: üç turun en iyisi sayılır.
  const sure = [1,2,3].map(() => Array.from({length:500},(_,i) => {
    const [m,a] = yazilar[i % yazilar.length]!
    const gir = performance.now()
    y.yerlestir(m,a)
    return performance.now()-gir
  }).sort((a,b) => a-b)).sort((a,b) => a[499]!-b[499]!)[0]!
  const ort = sure.reduce((a,b) => a+b)/sure.length
  console.log('ms', { kur, ort, p95: sure[474], en: sure[499] })
  assert.ok(sure[499]! < 20)
})
