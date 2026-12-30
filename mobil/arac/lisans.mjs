// Uygulamaya giren her parçanın lisansını veri/lisanslar.json içinde toplar. Paketler değişince: npm run lisans
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const KOK = join(dirname(fileURLToPath(import.meta.url)), '..'), oku = (y) => readFileSync(y, 'utf8').replaceAll('\r\n', '\n').trim()
const mit = (kim) => `MIT License

Copyright (c) ${kim}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.`

// npm'de olmayanlar: modeller, yazı tipleri ve yerli kitaplıklar
const L = [
  { ad: 'Whisper small', lisans: 'MIT', metin: mit('2022 OpenAI') },
  { ad: 'whisper.cpp', lisans: 'MIT', metin: mit('2023-2026 The ggml authors') },
  { ad: 'multilingual-e5-small', lisans: 'MIT', metin: mit('Microsoft Corporation') },
  { ad: 'Silero VAD', lisans: 'MIT', metin: mit('2020-present Silero Team') },
  { ad: 'ONNX Runtime', lisans: 'MIT', metin: mit('Microsoft Corporation') },
  { ad: 'Geologica', lisans: 'OFL-1.1', metin: oku(join(KOK, '../yazitipi/Geologica-OFL.txt')) },
  { ad: 'Hanken Grotesk', lisans: 'OFL-1.1', metin: oku(join(KOK, '../yazitipi/HankenGrotesk-OFL.txt')) },
]

const gorulen = new Set(), eksik = []
function gez(ad, nereden) {
  let k = nereden
  while (!existsSync(join(k, 'node_modules', ad, 'package.json'))) {
    if (k === dirname(k)) return
    k = dirname(k)
  }
  const yer = join(k, 'node_modules', ad)
  if (gorulen.has(yer)) return
  gorulen.add(yer)
  const p = JSON.parse(oku(join(yer, 'package.json')))
  const dosya = readdirSync(yer).filter((d) => /^(licen[cs]e|copying|notice)/i.test(d)).sort()
  const lisans = typeof p.license === 'string' ? p.license : p.license?.type ?? p.licenses?.[0]?.type
  if (!lisans && !dosya.length) eksik.push(ad)
  L.push({ ad: `${p.name} ${p.version}`, lisans: lisans ?? '', metin: dosya.map((d) => oku(join(yer, d))).join('\n\n') || `${lisans}\n\n${p.repository?.url ?? p.homepage ?? ''}`.trim() })
  for (const alt of Object.keys(p.dependencies ?? {})) gez(alt, yer)
}
const paket = JSON.parse(oku(join(KOK, 'package.json')))
// Eşitleme kapalıyken pakete girmeyenler (metro.config.js) listede de görünmez
const girmeyen = ['ios', 'android'].every((p) => paket.expo.autolinking[p]?.exclude?.includes('expo-camera')) ? ['expo-camera', '@noble/ciphers', '@noble/hashes'] : []
for (const ad of Object.keys(paket.dependencies)) if (!girmeyen.includes(ad)) gez(ad, KOK)
if (eksik.length) throw new Error('Lisansı bulunamayan paket: ' + eksik.join(', '))
// Mağazaya giden derlemede paketlerin hepsi listede olmalı
if (process.argv.includes('--tam') && !gorulen.size) throw new Error('Önce paketleri kur')

// Aynı parça ve aynı metin bir kez saklanır
const parcalar = [...new Map(L.map((q) => [q.ad, q])).values()], metinler = [...new Set(parcalar.map((q) => q.metin))]
writeFileSync(join(KOK, 'veri/lisanslar.json'), JSON.stringify({ metinler, parcalar: parcalar.sort((a, b) => a.ad.localeCompare(b.ad, 'en')).map((q) => [q.ad, q.lisans, metinler.indexOf(q.metin)]) }) + '\n')
console.log(parcalar.length, 'parça', metinler.length, 'metin')
