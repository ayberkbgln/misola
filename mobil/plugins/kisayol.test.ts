import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'

const al = createRequire(import.meta.url), xcode = al('xcode'), { projeyeEkle } = al('./kisayol.js'), { DILLER, METIN, SIRI, katalog, sozluk } = al('./kisayol/soz.js')
const oku = (ad: string) => readFileSync(join(import.meta.dirname, 'kisayol', ad), 'utf8')
const AYAR = { bundleIdentifier: 'app.misola', version: '1.2.3', buildNumber: '7' }

/** Expo'nun prebuild'de kullandığı boş proje. */
function proje(metin: string) {
  const d = mkdtempSync(join(tmpdir(), 'misola-')), f = join(d, 'project.pbxproj')
  try {
    writeFileSync(f, metin)
    return xcode.project(f).parseSync()
  } finally {
    rmSync(d, { recursive: true })
  }
}
const bos = execFileSync('tar', ['-xzOf', al.resolve('expo/template.tgz'), 'package/ios/HelloWorld.xcodeproj/project.pbxproj'], { encoding: 'utf8' })

test('uzantı ikinci prebuild’de çoğalmaz', () => {
  const bir: string = projeyeEkle(proje(bos), AYAR).writeSync(), iki: string = projeyeEkle(proje(bir), AYAR).writeSync()
  assert.notEqual(bir, proje(bos).writeSync())
  assert.equal(iki, bir)
  assert.ok(projeyeEkle(proje(bir), { ...AYAR, buildNumber: '8' }).writeSync().includes('CURRENT_PROJECT_VERSION = "8"'))      // yeni derleme numarası uzantıya da geçer
})

test('eylem iki hedefte, kestirme yalnız uygulamada, uzantı uygulamanın içinde', () => {
  const p = projeyeEkle(proje(bos), AYAR), o = p.hash.project.objects
  const hedef = (tur: string) => Object.values<any>(o.PBXNativeTarget).find((h) => h.productType === `"com.apple.product-type.${tur}"`)
  const dosyalar = (h: any, isa: string): string[] => h.buildPhases.flatMap((q: any) => o[isa][q.value]?.files ?? []).map((f: any) => f.comment.split(' in ')[0]).sort()
  const u = hedef('application'), z = hedef('app-extension')
  assert.deepEqual(dosyalar(z, 'PBXSourcesBuildPhase'), ['Eylem.swift', 'Uzanti.swift'])
  assert.deepEqual(dosyalar(z, 'PBXResourcesBuildPhase'), ['Localizable.xcstrings'])
  assert.deepEqual(dosyalar(u, 'PBXSourcesBuildPhase').filter((a) => /Eylem|Kestirme|Uzanti/.test(a)), ['Eylem.swift', 'Kestirme.swift'])
  assert.deepEqual(dosyalar(u, 'PBXResourcesBuildPhase').filter((a) => a.includes('strings')), ['AppShortcuts.strings', 'Localizable.xcstrings'])
  assert.deepEqual(Object.values<any>(o.PBXVariantGroup).find((g) => g.name === 'AppShortcuts.strings').children.map((c: any) => c.comment), DILLER)
  const sira = u.buildPhases.map((q: any) => q.comment)
  assert.ok(sira.indexOf('Embed Foundation Extensions') < sira.indexOf('Bundle React Native code and images'))
  for (const { value } of o.XCConfigurationList[z.buildConfigurationList].buildConfigurations) {
    const b = o.XCBuildConfiguration[value].buildSettings
    assert.equal(b.PRODUCT_BUNDLE_IDENTIFIER, '"app.misola.denetim"')
    assert.equal(b.MARKETING_VERSION, '"1.2.3"')
    assert.equal(b.CURRENT_PROJECT_VERSION, '"7"')
  }
})

test('telefonun ekranlarındaki sözler beş dilde tam, Swift’tekilerle aynı', () => {
  for (const [en, d] of Object.entries<Record<string, string>>({ ...METIN, ...SIRI })) {
    assert.deepEqual(Object.keys(d).sort(), ['de', 'es', 'fr', 'tr'], en)
    for (const s of [en, ...Object.values(d)]) {
      assert.ok(s.trim() && !/[—–!]/.test(s), s)
      assert.equal(s.split('${applicationName}').length - 1, en in SIRI ? 1 : 0, s)
    }
  }
  const sozler = (ad: string) => [...oku(ad).replace(/\/\/.*/g, '').matchAll(/"([^"\n]+)"/g)].map((m) => m[1]!.replace('\\(.applicationName)', '${applicationName}')).filter((s) => /[A-Z$]/.test(s))
  assert.deepEqual(new Set(sozler('Kestirme.swift')), new Set([...Object.keys(SIRI), 'Take a note']))
  assert.deepEqual(new Set([...sozler('Eylem.swift'), ...sozler('Uzanti.swift')]), new Set(Object.keys(METIN)))
  const k = JSON.parse(katalog(METIN)).strings['Take a note'].localizations
  assert.deepEqual(DILLER.map((d: string) => k[d].stringUnit.value), ['Take a note', 'Not al', 'Notiz aufnehmen', 'Tomar nota', 'Prendre une note'])
  assert.ok(sozluk(SIRI, 'tr').includes('"${applicationName} take a note" = "${applicationName} not al";\n'))
  assert.ok(sozluk(SIRI, 'en').includes('"${applicationName} listen" = "${applicationName} listen";\n'))
})
