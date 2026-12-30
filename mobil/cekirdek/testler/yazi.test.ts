import test from 'node:test'
import assert from 'node:assert/strict'
import { kalip, duzelt, ad_at, bas_harf, kelime_farki, anlasildi, degerlendir, ipucu, yanki, yankisiz } from '../yazi.ts'
import type { Duzeltme, YaziAyari, Bolum, Cozum } from '../yazi.ts'
import type { Dil } from '../temel.ts'
import { ornekler } from './ortakA.ts'

const liste = ornekler<{t: string, dil: Dil, duzeltme: Duzeltme[]},unknown>('yazi')
test('yazı ' + liste.length, () => {
  for (const { ad, girdi: {t,dil,duzeltme}, beklenen } of liste)
    assert.deepEqual({ kalip: kalip(t), duzelt: duzelt(t,dil,duzeltme),
      basHarf: bas_harf(t,dil), adAt: ad_at(t,dil) }, beklenen, ad)
})

const fark = ornekler<{eski: string, yeni: string}, {ciftler: Duzeltme[]}>('kelime_farki')
test('kelime farkı ' + fark.length, () => {
  for (const { ad, girdi: {eski,yeni}, beklenen } of fark)
    assert.deepEqual(kelime_farki(eski,yeni), beklenen.ciftler, ad)
})

test('güven ve eksik ölçümler', () => {
  const ayar: YaziAyari = { dil: 'tr', sozluk: [], duzeltme: [],
    guven: { minLog: -.8, maxSessizlik: .6, sessizLog: -.6, minToken: .5, minAnlasilanPay: .5 } }
  const b: Bolum = { metin: 'süt al', basMs: 0, sonMs: 600, avgLogprob: -.2, noSpeechProb: .1,
    tokenler: [{metin: ' sü', p: .9, plog: null}, {metin: 't', p: .2, plog: null},
      {metin: ' al', p: null, plog: -.1}] }
  const dene = (...bolumler: Bolum[]) => degerlendir({ metin: b.metin, dil: 'tr', bolumler }, ayar)
  assert.deepEqual(dene(b), { tahmin: 'Süt al', anladi: true, kusku: [['süt','']], oran: 1 })
  assert.equal(anlasildi([[1,true],[1,false]]), false)
  assert.equal(dene(b, {...b, basMs: 600, sonMs: 1000, avgLogprob: null}).oran,.6)
  for (const degis of [{noSpeechProb: null}, {noSpeechProb: .7, avgLogprob: -.7},
    {avgLogprob: NaN}, {tokenler: [{metin: 'süt', p: .1, plog: null}]}, {tokenler: []}, {tokenler: [{metin: 'süt', p: null, plog: null}]}])
    assert.equal(dene({...b,...degis}).anladi,false)
})

test('ipucu ve boş seste yankısı', () => {
  const yaz = (metin: string, dil: Dil) => degerlendir({ metin, dil, bolumler: [{ metin, basMs: 0, sonMs: 900, avgLogprob: -.1, noSpeechProb: 0,
    tokenler: [{ metin, p: .9, plog: null }] }] }, { dil, sozluk: [], duzeltme: [], guven: { minLog: -1, maxSessizlik: .6, sessizLog: -1, minToken: .5, minAnlasilanPay: .5 } })
  for (const dil of ['tr','en','de','es','fr'] as const) {
    const h = ipucu(dil,[])
    const son = h.slice(h.indexOf('Misola'))
    assert.match(h,/^ \p{L}.*, .+\. Misola\. Misola, [^.]+\.$/u)
    assert.equal(ipucu(dil,['Kantela','Defne']),h.replace('. Misola.',', Kantela, Defne. Misola.'))
    assert.ok(yanki('Kantela. ' + son, dil, ['Kantela']))
    assert.equal(yanki('Kantela', dil, ['Kantela']), false)
    for (const t of [son, h, son.slice(8), son.slice(8) + ' ' + son.slice(8), h + h, 'Misola. Misola. Misola.', 'Misola']) assert.deepEqual([yaz(t,dil).tahmin, yaz(t,dil).anladi],['',false],t)
  }
  for (const t of ['', 'Bi not al', 'Not al Misola', 'Misola al', 'Fikirler', 'Ev, araba', 'Misola naber', 'Misola bunu not al', 'Misola, bi not al süt bitmiş', 'Misola\'yı deniyorum'])
    assert.equal(yanki(t,'tr',[]),false,t)
  assert.equal(yaz('Misola, toma.','es').tahmin,'')
  assert.deepEqual([yaz('naber','tr').tahmin, yaz('naber','tr').anladi],['Naber',true])
  assert.equal(yaz('Misola\'yı deniyorum','tr').tahmin,'Misola\'yı deniyorum')
})
test('Yankı yalnız kendi parçasını götürür', () => {
  const kur = (...m: string[]): Cozum => ({ dil: 'tr', metin: m.join(' '), bolumler: m.map((metin) => ({ metin, basMs: 0, sonMs: 900, avgLogprob: -.1, noSpeechProb: 0, tokenler: [] })) })
  const e = 'Misola. Misola, bi not al.'
  for (const [c, son] of [[kur('Süt al.', e), 'Süt al.'], [kur(e, 'Süt al.', 'Ekmek de.'), 'Süt al. Ekmek de.'], [kur(e, e), ''], [kur('Süt al.'), 'Süt al.']] as const)
    assert.equal(yankisiz(c, []).metin, son)
  assert.equal(yankisiz(kur('Süt al.', e), []).bolumler.length, 1)
})
