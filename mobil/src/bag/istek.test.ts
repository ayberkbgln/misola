import assert from 'node:assert/strict'
import { test } from 'node:test'
import { redirectSystemPath } from '../app/+native-intent.ts'
import { dinleAdresi, istek, istekAlindi, iste, karsilik } from './istek.ts'

test('dışarıdan gelen istek duruma göre karşılanır', () => {
  const acik = { hazir: true, basladi: true, yol: '/', dinliyor: false }
  assert.equal(karsilik({ ...acik, hazir: false }), 'bekle')                       // soğuk açılış, veri daha okunuyor
  assert.equal(karsilik({ ...acik, hazir: false, basladi: false }), 'bekle')
  assert.equal(karsilik({ ...acik, basladi: false, yol: '/ilk' }), 'kurulum')
  for (const yol of ['/', '/not', '/ayarlar', '/ara']) assert.equal(karsilik({ ...acik, yol }), 'ac')
  assert.equal(karsilik({ ...acik, yol: '/dinle', dinliyor: true }), 'surdur')     // söz yarıda kesilmez
  assert.equal(karsilik({ ...acik, yol: '/dinle' }), 'yeniden')                    // sonuç ekranı açık kalmış
})

test('istek alınana kadar bekler, alınınca biter', () => {
  let n = 0
  const birak = istek.dinle(() => n++)
  iste()
  iste()
  assert.equal(istek.al(), 2)
  istekAlindi()
  assert.equal(istek.al(), 0)
  assert.equal(n, 3)
  birak()
})

test('misola://dinle adresi isteğe döner, öteki adreslere dokunulmaz', () => {
  for (const y of ['misola://dinle', 'misola:///dinle', 'misola://dinle/', 'misola://dinle?a=1', '/dinle', 'dinle']) assert.ok(dinleAdresi(y), y)
  for (const y of ['misola://', '/', 'misola://dinleti', 'misola://ayarlar', 'https://ornek.com/dinle', 'com.googleusercontent.apps.1:/dinle']) assert.ok(!dinleAdresi(y), y)
  assert.equal(redirectSystemPath({ path: 'misola://dinle', initial: true }), '/')  // soğuk açılışta ana sayfa kurulur, istek sırada
  assert.equal(istek.al(), 1)
  istekAlindi()
  assert.equal(redirectSystemPath({ path: 'misola://dinle', initial: false }), null)
  assert.equal(istek.al(), 1)
  istekAlindi()
  assert.equal(redirectSystemPath({ path: 'misola://ayarlar', initial: false }), 'misola://ayarlar')
  assert.equal(istek.al(), 0)
})
