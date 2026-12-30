const path = require('path')
const { getDefaultConfig } = require('expo/metro-config')

const ayar = getDefaultConfig(__dirname)
ayar.resolver.assetExts.push('bin', 'onnx')

// Google kimliği verilmeden derlenen uygulamada eşitleme yoktur. Şifreleme ve kamera kodu da pakete girmez.
const KAPALI = { 'src/bag/esit.ts': 'src/bag/esitKapali.ts', 'src/parca/Kamera.tsx': 'src/parca/KameraKapali.tsx' }
const acik = { ios: !!process.env.MISOLA_GOOGLE_IOS?.trim(), android: !!process.env.MISOLA_GOOGLE_ANDROID?.trim() }
const asil = ayar.resolver.resolveRequest
ayar.resolver.resolveRequest = (b, ad, platform) => {
  const s = (asil ?? b.resolveRequest)(b, ad, platform)
  if (acik[platform] || s.type !== 'sourceFile') return s
  const yerine = KAPALI[path.relative(__dirname, s.filePath).replaceAll('\\', '/')]
  return yerine ? { ...s, filePath: path.join(__dirname, yerine) } : s
}
module.exports = ayar
