/** iPhone derlemesinin ONNX Runtime kitaplığını `kitap/` altına kurar. `pod install` öncesinde bir kez: `node arac/onnx.mjs [hazır .nupkg]`
 *  CocoaPods'un indirdiği download.onnxruntime.ai yanlış sertifika gösteriyor (microsoft/onnxruntime#34408), denetimi kapatmak yerine
 *  aynı sürüm Microsoft'un NuGet paketinden, Objective-C yüzü de aynı sürümün kaynağından alınır. Özetler tutmazsa hiçbir şey kurulmaz. */
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const SURUM = '1.30.0', KAYNAK = 'f2c39fe2f838cf35ce7da92824f5a5e3ee6e88a7'
const NUGET = `https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/${SURUM}/microsoft.ml.onnxruntime.${SURUM}.nupkg`
const NUGET_OZET = 'xTgo+P2WWI1BrKQb91+G8YR1s/SFH07xZuc42kdgS2I6GLGOAKnMVhFqCk7nmce6L6ajho8wAcqixYAiwfE79g=='
const OBJC_OZET = 'd6fb15a3ba81a301416e4f7e860ba2c5865723356afc702569824603c12c80d5'
const ACIK = ['ort_enums', 'ort_value', 'ort_env', 'ort_coreml_execution_provider', 'ort_xnnpack_execution_provider', 'ort_custom_op_registration', 'ort_session', 'onnxruntime'].map((a) => `include/${a}.h`)
const IC = ['cxx_api.h', 'cxx_utils.h', 'cxx_utils.mm', 'error_utils.h', 'error_utils.mm', 'assert_arc_enabled.mm', 'ort_enums.mm', 'ort_enums_internal.h', 'ort_value.mm', 'ort_value_internal.h', 'ort_env.mm',
  'ort_env_internal.h', 'ort_session.mm', 'ort_session_internal.h', 'ort_coreml_execution_provider.mm', 'ort_xnnpack_execution_provider.mm']

const KOK = join(dirname(fileURLToPath(import.meta.url)), '..'), HEDEF = join(KOK, 'kitap')
const al = async (url) => {
  const r = await fetch(url)
  if (!r.ok) throw new Error(`${url}: ${r.status}`)
  return Buffer.from(await r.arrayBuffer())
}
const denetle = (ad, bulunan, beklenen) => {
  if (bulunan !== beklenen) throw new Error(`${ad} beklenen dosya değil: ${bulunan}`)
}

mkdirSync(HEDEF, { recursive: true })
if (lstatSync(HEDEF).isSymbolicLink()) throw new Error('kitap/ bir bağ, asıl klasör olmalı')
const gecici = mkdtempSync(join(HEDEF, 'yeni-')), c = join(gecici, 'onnxruntime-c'), o = join(gecici, 'onnxruntime-objc')
try {
  const paket = process.argv[2] ? readFileSync(process.argv[2]) : await al(NUGET)
  denetle('NuGet paketi', createHash('sha512').update(paket).digest('base64'), NUGET_OZET)
  mkdirSync(join(c, 'Headers'), { recursive: true })
  writeFileSync(join(gecici, 'p.zip'), paket)
  execFileSync('unzip', ['-q', join(gecici, 'p.zip'), 'runtimes/ios/native/onnxruntime.xcframework.zip', 'LICENSE', '-d', gecici])
  execFileSync('unzip', ['-q', join(gecici, 'runtimes/ios/native/onnxruntime.xcframework.zip'), '-d', c])
  cpSync(join(c, 'onnxruntime.xcframework/ios-arm64/onnxruntime.framework/Headers'), join(c, 'Headers'), { recursive: true })

  const adlar = [...ACIK, ...IC].sort(), L = await Promise.all(adlar.map((a) => al(`https://raw.githubusercontent.com/microsoft/onnxruntime/${KAYNAK}/objectivec/${a}`))), ozet = createHash('sha256')
  mkdirSync(join(o, 'objectivec/include'), { recursive: true })
  adlar.forEach((a, i) => {
    ozet.update(a + '\0').update(L[i])
    writeFileSync(join(o, 'objectivec', a), L[i])
  })
  denetle('Objective-C kaynağı', ozet.digest('hex'), OBJC_OZET)

  // CocoaPods'taki 1.30.0 tanımlarıyla aynı, yalnız kaynağı yerel
  const ortak = { version: SURUM, authors: 'Microsoft', homepage: 'https://github.com/microsoft/onnxruntime', license: { type: 'MIT', file: 'LICENSE' }, source: { http: 'file:///dev/null' }, platforms: { ios: '15.1' }, static_framework: true, preserve_paths: ['LICENSE'] }
  const gizli = '-fvisibility=hidden -fvisibility-inlines-hidden'
  for (const [d, t] of [
    [c, { name: 'onnxruntime-c', summary: 'ONNX Runtime C/C++', ...ortak, vendored_frameworks: 'onnxruntime.xcframework', source_files: 'Headers/*.h', weak_frameworks: ['CoreML'], frameworks: ['CoreFoundation', 'Foundation', 'Network', 'Security', 'SystemConfiguration', 'UIKit'], libraries: 'c++', pod_target_xcconfig: { OTHER_CPLUSPLUSFLAGS: gizli } }],
    [o, { name: 'onnxruntime-objc', summary: 'ONNX Runtime Objective-C', ...ortak, dependencies: { 'onnxruntime-c': [SURUM] }, requires_arc: true, compiler_flags: ['-std=c++17', '-fobjc-arc-exceptions'], source_files: 'objectivec/**/*.{h,mm}', public_header_files: 'objectivec/include/*.h', pod_target_xcconfig: { HEADER_SEARCH_PATHS: '"${PODS_TARGET_SRCROOT}/objectivec"', OTHER_CPLUSPLUSFLAGS: gizli } }],
  ]) {
    cpSync(join(gecici, 'LICENSE'), join(d, 'LICENSE'))
    writeFileSync(join(d, t.name + '.podspec.json'), JSON.stringify(t, null, 2) + '\n')
  }
  // İkisi de hazır olunca yer değiştirir, ikincisi olmazsa eskiler geri gelir
  const eskiler = []
  try {
    for (const d of [c, o]) {
      const yer = join(HEDEF, basename(d)), eski = join(gecici, 'eski-' + basename(d)), vardi = existsSync(yer)
      if (vardi) renameSync(yer, eski)
      eskiler.push([yer, vardi && eski])
      renameSync(d, yer)
    }
  } catch (e) {
    for (const [yer, eski] of eskiler) {
      rmSync(yer, { recursive: true, force: true })
      if (eski) renameSync(eski, yer)
    }
    throw e
  }
  console.log('kitap/ hazır:', readdirSync(HEDEF).filter((a) => a.startsWith('onnx')).join(', '))
} finally {
  rmSync(gecici, { recursive: true, force: true })
}
