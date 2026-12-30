// iPhone'da "not al" kestirmesi ve denetimi. Uygulama hedefine kestirmeyi ekler, yanına denetim ve kilit ekranı düğmesi için küçük bir uzantı hedefi kurar.
// Swift dosyaları kopyalanmaz, proje onlara plugins/kisayol/ altında bakar. Kimlikler sabittir: ikinci prebuild aynı projeyi yazar.
const { createHash } = require('crypto')
const fs = require('fs')
const path = require('path')
const { withDangerousMod, withXcodeProject } = require('expo/config-plugins')
const { DILLER, METIN, SIRI, katalog, sozluk } = require('./kisayol/soz.js')

const HEDEF = 'MisolaDenetim', KAYNAK = '../plugins/kisayol'
const TUR = { swift: 'sourcecode.swift', xcstrings: 'text.json.xcstrings', plist: 'text.plist.xml', appex: '"wrapper.app-extension"' }
const kimlik = (ad) => createHash('sha256').update('misola-kisayol ' + ad).digest('hex').slice(0, 24).toUpperCase()

/** Xcode projesine uzantıyı ekler. `ios`: bundleIdentifier, version, buildNumber. */
function projeyeEkle(p, { bundleIdentifier, version, buildNumber }) {
  const o = p.hash.project.objects, proje = p.getFirstProject().firstProject, ana = p.getTarget('com.apple.product-type.application')
  if (!ana) throw new Error('Xcode projesinde uygulama hedefi yok')
  /** Aynı ada aynı kimlik düşer, ikinci koşuda üstüne yazılır. */
  const koy = (isa, ad, comment, deger) => {
    const value = kimlik(`${isa} ${ad}`)
    o[isa] ??= {}
    o[isa][value] = { isa, ...deger }
    o[isa][value + '_comment'] = comment
    return { value, comment }
  }
  const kat = (L, r, yer = L.length) => {
    if (!L.some((q) => q.value === r.value)) L.splice(yer, 0, r)
  }
  const evre = (isa, ad, files, ek) => koy(isa, ad, ad, { buildActionMask: 2147483647, files, runOnlyForDeploymentPostprocessing: 0, ...ek })
  const dosya = (ad, yol) => koy('PBXFileReference', ad, ad, { lastKnownFileType: TUR[ad.split('.').pop()], name: `"${ad}"`, path: `"${yol}/${ad}"`, sourceTree: '"<group>"' })
  const uye = (d, hedef, evreAdi, ek) => koy('PBXBuildFile', `${d.comment} ${hedef} ${evreAdi}`, `${d.comment} in ${evreAdi}`, { fileRef: d.value, fileRef_comment: d.comment, ...ek })
  const anaEvre = (isa) => o[isa][ana.target.buildPhases.find((q) => o[isa][q.value]).value].files

  const eylem = dosya('Eylem.swift', KAYNAK), kestirme = dosya('Kestirme.swift', KAYNAK), uzanti = dosya('Uzanti.swift', KAYNAK), bilgi = dosya('Info.plist', KAYNAK)
  const metin = dosya('Localizable.xcstrings', HEDEF)
  // Siri sözlerinin yeni biçimi (.xcstrings) iOS 17 istiyor, eskisi her dile ayrı dosyadır
  const siri = koy('PBXVariantGroup', 'siri', 'AppShortcuts.strings', {
    children: DILLER.map((d) => koy('PBXFileReference', `siri ${d}`, d, { lastKnownFileType: 'text.plist.strings', name: d, path: `"${HEDEF}/${d}.lproj/AppShortcuts.strings"`, sourceTree: '"<group>"' })),
    name: 'AppShortcuts.strings',
    sourceTree: '"<group>"',
  })
  for (const d of DILLER) if (!proje.knownRegions.includes(d)) proje.knownRegions.push(d)
  const urun = koy('PBXFileReference', 'urun', `${HEDEF}.appex`, { explicitFileType: TUR.appex, includeInIndex: 0, path: `${HEDEF}.appex`, sourceTree: 'BUILT_PRODUCTS_DIR' })
  kat(o.PBXGroup[proje.mainGroup].children, koy('PBXGroup', 'grup', HEDEF, { children: [eylem, kestirme, uzanti, bilgi, metin, siri], name: HEDEF, sourceTree: '"<group>"' }))
  kat(o.PBXGroup[proje.productRefGroup].children, urun)

  // Uygulama: eylem, kestirme ve sözleri
  for (const d of [eylem, kestirme]) kat(anaEvre('PBXSourcesBuildPhase'), uye(d, 'uygulama', 'Sources'))
  for (const d of [metin, siri]) kat(anaEvre('PBXResourcesBuildPhase'), uye(d, 'uygulama', 'Resources'))

  // Uzantı hedefi
  const ayar = {
    APPLICATION_EXTENSION_API_ONLY: 'YES',
    CLANG_ENABLE_MODULES: 'YES',
    CODE_SIGN_STYLE: 'Automatic',
    CURRENT_PROJECT_VERSION: `"${buildNumber}"`,
    GENERATE_INFOPLIST_FILE: 'NO',
    INFOPLIST_FILE: `"${KAYNAK}/Info.plist"`,
    IPHONEOS_DEPLOYMENT_TARGET: '16.4',
    LD_RUNPATH_SEARCH_PATHS: '"$(inherited) @executable_path/Frameworks @executable_path/../../Frameworks"',
    MARKETING_VERSION: `"${version}"`,
    PRODUCT_BUNDLE_IDENTIFIER: `"${bundleIdentifier}.denetim"`,
    PRODUCT_NAME: HEDEF,
    SKIP_INSTALL: 'YES',
    SWIFT_ACTIVE_COMPILATION_CONDITIONS: '"$(inherited) MISOLA_UZANTI"',
    SWIFT_VERSION: '5.0',
    TARGETED_DEVICE_FAMILY: '1',
  }
  const yapilar = koy('XCConfigurationList', 'yapilar', `Build configuration list for PBXNativeTarget "${HEDEF}"`, {
    buildConfigurations: [
      koy('XCBuildConfiguration', 'Debug', 'Debug', { buildSettings: { ...ayar, SWIFT_OPTIMIZATION_LEVEL: '"-Onone"' }, name: 'Debug' }),
      koy('XCBuildConfiguration', 'Release', 'Release', { buildSettings: ayar, name: 'Release' }),
    ],
    defaultConfigurationIsVisible: 0,
    defaultConfigurationName: 'Release',
  })
  const hedef = koy('PBXNativeTarget', 'hedef', HEDEF, {
    buildConfigurationList: yapilar.value,
    buildConfigurationList_comment: yapilar.comment,
    buildPhases: [
      evre('PBXSourcesBuildPhase', 'Sources', [eylem, uzanti].map((d) => uye(d, 'uzanti', 'Sources'))),
      evre('PBXFrameworksBuildPhase', 'Frameworks', []),
      evre('PBXResourcesBuildPhase', 'Resources', [uye(metin, 'uzanti', 'Resources')]),
    ],
    buildRules: [],
    dependencies: [],
    name: HEDEF,
    productName: HEDEF,
    productReference: urun.value,
    productReference_comment: urun.comment,
    productType: '"com.apple.product-type.app-extension"',
  })
  kat(proje.targets, hedef)
  proje.attributes.TargetAttributes[hedef.value] = { ProvisioningStyle: 'Automatic' }

  // Uygulamanın içine konur. Betik evrelerinden önce durmazsa Xcode "Cycle inside Misola" der.
  const vekil = koy('PBXContainerItemProxy', 'vekil', 'PBXContainerItemProxy', { containerPortal: p.hash.project.rootObject, containerPortal_comment: 'Project object', proxyType: 1, remoteGlobalIDString: hedef.value, remoteInfo: HEDEF })
  kat(ana.target.dependencies, koy('PBXTargetDependency', 'bag', 'PBXTargetDependency', { target: hedef.value, target_comment: HEDEF, targetProxy: vekil.value, targetProxy_comment: vekil.comment }))
  kat(ana.target.buildPhases, evre('PBXCopyFilesBuildPhase', 'Embed Foundation Extensions', [uye(urun, 'uygulama', 'Embed Foundation Extensions', { settings: { ATTRIBUTES: ['RemoveHeadersOnCopy'] } })], { dstPath: '""', dstSubfolderSpec: 13, name: '"Embed Foundation Extensions"' }),
    ana.target.buildPhases.findIndex((q) => o.PBXResourcesBuildPhase[q.value]) + 1)
  return p
}

module.exports = (config) => {
  config = withDangerousMod(config, ['ios', (c) => {
    const d = path.join(c.modRequest.platformProjectRoot, HEDEF)
    fs.mkdirSync(d, { recursive: true })
    fs.writeFileSync(path.join(d, 'Localizable.xcstrings'), katalog(METIN))
    for (const dil of DILLER) {
      fs.mkdirSync(path.join(d, `${dil}.lproj`), { recursive: true })
      fs.writeFileSync(path.join(d, `${dil}.lproj/AppShortcuts.strings`), sozluk(SIRI, dil))
    }
    return c
  }])
  return withXcodeProject(config, (c) => {
    projeyeEkle(c.modResults, { bundleIdentifier: c.ios.bundleIdentifier, version: c.ios.version ?? c.version, buildNumber: c.ios.buildNumber ?? '1' })
    return c
  })
}
module.exports.projeyeEkle = projeyeEkle
