import assert from 'node:assert/strict'
import { test } from 'node:test'
import { register } from 'node:module'
import { sahte, vtKur } from '../../cekirdek/testler/ortakB.ts'

const tur = () => new Promise<void>(r => setImmediate(r))
const boy = new Map<string, number>(), iz: string[] = []
const Platform = { OS: 'android' }, Paths = { availableDiskSpace: Infinity }
let hata = '', bekle: Promise<void> | null = null, devam!: () => void
class Dosya {
  uri: string
  constructor(_: string, ad: string) { this.uri = ad }
  get exists() { return boy.has(this.uri) }
  get size() { return boy.get(this.uri) ?? 0 }
  delete() { boy.delete(this.uri) }
  async digest(alg: string) {
    assert.equal(alg, 'SHA-256')
    if (hata === 'oku') throw Error()
    await bekle
    return hata === 'ozet' ? '' : [y, a, b.yazi].find(m => this.uri === m.dosya + '.parca')!.sha
  }
  moveSync(f: Dosya) {
    if (hata === 'tasi') throw Error()
    boy.set(f.uri, this.size)
    this.delete()
  }
  static createDownloadTask(url: string, f: Dosya, ayar: Ayar) {
    return new Gorev(url, f.uri, ayar)
  }
}
type Ayar = { onProgress(p: { bytesWritten: number }): void }
class Gorev {
  state = 'idle'
  url: string
  ad: string
  ayar: Ayar
  constructor(url: string, ad: string, ayar: Ayar) {
    this.url = url
    this.ad = ad
    this.ayar = ayar
  }
  static fromSavable(k: { url: string; fileUri: string; resumeData: string }, ayar: Ayar) {
    iz.push(k.resumeData)
    return new Gorev(k.url, k.fileUri, ayar)
  }
  resumeAsync() { return this.downloadAsync() }
  async downloadAsync() {
    iz.push(this.ad)
    this.state = 'active'
    this.ayar.onProgress({ bytesWritten: 500 })
    if (bekle) await bekle
    if (this.state === 'paused') return null
    this.state = 'completed'
    boy.set(this.ad, [y, a, b.yazi].find(m => this.url === m.url)!.boy)
    return new Dosya('', this.ad)
  }
  async pauseAsync() {
    iz.push('dur')
    this.state = 'paused'
    devam()
    if (hata === 'dur') throw Error()
  }
  savable() { return { url: this.url, fileUri: this.ad, isDirectory: false, resumeData: 'ios-verisi' } }
}

let yuklenen = 0, durdu = 0, yol = ''
const initWhisper = async (a: { filePath: string }) => {
  yuklenen++
  yol = a.filePath
  return {
    release: async () => { await bekle },
    transcribeData: () => ({
      stop: async () => { durdu++; throw Error() },
      promise: bekle!.then(() => ({ segments: [] })),
    }),
  }
}

let buyuk = false
const taklit = { guclu: () => buyuk, Platform, Paths, File: Dosya, DownloadTask: Gorev, initWhisper }
Object.assign(globalThis, { taklit })
register('data:text/javascript,' + encodeURIComponent(`
  export function resolve(ad, baglam, sonraki) {
    if (['expo-file-system', 'react-native', './dosya.ts', 'whisper.rn'].includes(ad))
      return { shortCircuit: true, url: 'data:text/javascript,export const {Platform,Paths,File,DownloadTask,initWhisper,guclu}=globalThis.taklit, MODEL=""' }
    return sonraki(ad, baglam)
  }`))
const { modelKur, MODELLER, indir, durdur, inis } = await import('./model.ts')
const { whisper } = await import('./whisper.ts')
buyuk = true
const guclu: typeof import('./model.ts') = await import('./model.ts?guclu' as string), b = guclu.MODELLER
const { yazi: y, anlam: a } = MODELLER, parca = y.dosya + '.parca'
const vt = vtKur()
function sifirla() {
  Platform.OS = 'android'
  Paths.availableDiskSpace = Infinity
  boy.clear()
  iz.length = 0
  hata = ''
  bekle = null
  modelKur(vt)
}
function beklet() { bekle = new Promise(r => { devam = r }) }

test('Android süreç kesilince diskteki bayttan sürdürür, önce konuşma iner', async () => {
  sifirla()
  boy.set(parca, y.boy - 100)
  modelKur(vt)
  const s = inis.al()
  assert.ok(s.hal === 'durdu' && s.inen === y.boy - 100)
  Paths.availableDiskSpace = 300e6 + 99
  await indir()
  assert.deepEqual(inis.al(), { hal: 'yer_yok', gereken: 301 })
  Paths.availableDiskSpace++
  await indir()
  assert.deepEqual(iz, [String(y.boy - 100), parca])
  assert.equal(boy.get(y.dosya), y.boy)
  Paths.availableDiskSpace = Infinity
  await indir()
  assert.equal(iz[2], a.dosya + '.parca')
  assert.equal(inis.al().hal, 'hazir')
})

test('iPhone yarım dosyada baştan başlar, duraklatma verisi varsa sürdürür', async () => {
  sifirla()
  Platform.OS = 'ios'
  boy.set(parca, 40)
  boy.set(a.dosya, a.boy)
  beklet()
  const is = indir()
  await tur()
  await Promise.all([durdur(), durdur(), is])
  assert.deepEqual(iz, [parca, 'dur'])
  modelKur(vt)
  Paths.availableDiskSpace = 300e6 + y.boy - 500
  await indir()
  assert.deepEqual(iz.slice(2), ['ios-verisi', parca])
  assert.equal(inis.al().hal, 'hazir')
})

for (const sorun of ['oku', 'ozet', 'tasi', 'dur']) test('İndirme hatasında durur, yeniden denenebilir / ' + sorun, async () => {
  sifirla()
  hata = sorun
  if (sorun === 'dur') beklet()
  const is = indir()
  await tur()
  await durdur()
  await is
  assert.equal(inis.al().hal, 'durdu')
  hata = ''
  await indir()
  assert.equal(inis.al().hal, 'hazir')
})

test('Tam parça açılışta doğrulanır, doğrulamada durdurulabilir', async () => {
  sifirla()
  boy.set(parca, y.boy)
  boy.set(a.dosya, a.boy)
  beklet()
  modelKur(vt)
  await tur()
  assert.equal(inis.al().hal, 'iniyor')
  await durdur()
  devam()
  await tur()
  assert.equal(inis.al().hal, 'durdu')
  modelKur(vt)
  await tur()
  assert.equal(inis.al().hal, 'hazir')
  assert.deepEqual(iz, [])
})

test('Belleği yeten telefona büyük model iner, o inene kadar küçüğü çalışır', async () => {
  sifirla()
  assert.notEqual(b.yazi.dosya, y.dosya)
  boy.set(y.dosya, y.boy)
  boy.set(a.dosya, a.boy)
  guclu.modelKur(vt)
  assert.deepEqual(guclu.inis.al(), { hal: 'yok', inen: 0, toplam: b.yazi.boy })
  assert.equal(guclu.modelYolu('yazi')?.uri, y.dosya)
  hata = 'ozet'
  await guclu.indir()
  assert.equal(guclu.modelYolu('yazi')?.uri, y.dosya)
  hata = ''
  await guclu.indir()
  assert.equal(guclu.inis.al().hal, 'hazir')
  assert.equal(guclu.modelYolu('yazi')?.uri, b.yazi.dosya)
  assert.ok(boy.has(y.dosya))          // o sırada yükleniyor olabilir, açılışta silinir
  boy.set(y.dosya + '.parca', 40)
  guclu.modelKur(vt)
  assert.ok(!boy.has(y.dosya) && !boy.has(y.dosya + '.parca'))
})

test('Durdurma bitmeden sürdür denirse iniş yeniden başlar', async () => {
  sifirla()
  boy.set(a.dosya, a.boy)
  modelKur(vt)
  beklet()
  const is = indir()
  await tur()
  const dur = durdur(), yeni = indir()
  bekle = null
  await Promise.all([is, dur, yeni])
  assert.equal(inis.al().hal, 'hazir')

  sifirla()
  beklet()
  const ilk = indir()
  await tur()
  const bir = durdur(), bos = indir(), iki = durdur()      // son söz durdurma
  await Promise.all([ilk, bir, bos, iki])
  assert.equal(inis.al().hal, 'durdu')
})

test('Whisper bırakılmadan yüklenmez, durdurma hatası dışarı kaçmaz', async () => {
  sifirla()
  boy.set(y.dosya, y.boy)
  await whisper.yukle('')
  beklet()
  const birak = whisper.birak(), yukle = whisper.yukle('')
  await tur()
  assert.equal(yuklenen, 1)
  devam()
  await Promise.all([birak, yukle])
  assert.equal(yuklenen, 2)
  beklet()
  const t = sahte()
  const is = whisper.coz(new Int16Array(512), t.ayar)
  await tur()
  is.dur()
  devam()
  await assert.rejects(is.sonuc, { kod: 'iptal' })
  assert.equal(durdu, 1)
  await whisper.birak()
  t.kapat()
})

test('Büyük model inince süren iş bölünmez, sonraki kayıt onunla yazılır', async () => {
  sifirla()
  boy.set(y.dosya, y.boy)
  const t = sahte()
  beklet()
  const is = whisper.coz(new Int16Array(512), t.ayar)
  await tur()
  assert.equal(yol, y.dosya)
  MODELLER.yazi = b.yazi
  boy.set(b.yazi.dosya, b.yazi.boy)
  await whisper.yukle('')
  assert.equal(yol, y.dosya)
  devam()
  await is.sonuc
  beklet()
  const son = whisper.coz(new Int16Array(512), t.ayar)
  devam()
  await son.sonuc
  assert.equal(yol, b.yazi.dosya)
  MODELLER.yazi = y
  await whisper.birak()
  t.kapat()
})
