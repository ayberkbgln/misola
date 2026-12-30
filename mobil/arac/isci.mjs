/** Çizim iş parçacığında çalışan fonksiyonları (worklet) denetler. `node arac/isci.mjs`
 *  React derleyicisi hiçbir şey kullanmayan iç fonksiyonu `_temp` diye dışarı taşır. Worklet onu çağırınca uygulama kapanır.
 *  Testler kaynağı okuduğu için bunu görmez, burada derlenmiş hâline bakılır. */
import { readFileSync, readdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

process.env.NODE_ENV = process.env.BABEL_ENV = 'production'
const KOK = join(dirname(fileURLToPath(import.meta.url)), '..'), babel = createRequire(join(KOK, 'package.json'))('@babel/core')
const caller = { name: 'metro', bundler: 'metro', platform: 'android', isDev: false, supportsReactCompiler: true, projectRoot: KOK, engine: 'hermes' }
const cevir = (filename, kod) => babel.transformSync(kod, { filename, caller, babelrc: false, configFile: false, presets: [[join(KOK, 'node_modules/babel-preset-expo'), { 'react-compiler': {} }]] }).code
const bak = (filename, kod) => [...cevir(filename, kod).matchAll(/let\s*\[([^\]]*)\]\s*=\s*this\.__closure/g)].map((m) => m[1].split(',').filter((ad) => /^\s*_temp\d*\s*$/.test(ad)).length)

const ORNEK = `import { useDerivedValue } from 'react-native-reanimated'
export function Ornek({ n }) { const r = useDerivedValue(() => Array.from({ length: n }, () => 0)); return <A r={r} /> }`
if (!bak(join(KOK, 'src/ornek.tsx'), ORNEK).some(Boolean)) throw new Error('denetim bozuk örneği yakalayamadı')

let isci = 0, kotu = 0
for (const ad of readdirSync(join(KOK, 'src'), { recursive: true })) {
  if (!/\.tsx?$/.test(ad) || /\.test\./.test(ad)) continue
  const yol = join(KOK, 'src', ad), L = bak(yol, readFileSync(yol, 'utf8')), k = L.filter(Boolean).length
  isci += L.length
  kotu += k
  if (k) console.error(`${ad}: ${k} worklet içinde dışarı taşınmış fonksiyon var, döngüyle yaz`)
}
console.log(`${isci} worklet, ${kotu} sorunlu`)
process.exit(kotu ? 1 : 0)
