import test from 'node:test'
import assert from 'node:assert/strict'
import { kalip, duzelt, ad_at, bas_harf, kelime_farki, anlasildi, degerlendir } from '../yazi.ts'
import type { Duzeltme, YaziAyari, Bolum } from '../yazi.ts'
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
