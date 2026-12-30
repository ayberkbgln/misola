// iPhone'da ONNX Runtime, arac/onnx.mjs'in özetini denetleyip kurduğu yerel klasörden gelir.
const { withPodfile } = require('expo/config-plugins')

const SATIR = ['onnxruntime-c', 'onnxruntime-objc'].map((ad) => `  pod '${ad}', :path => '../kitap/${ad}'\n`).join('')

module.exports = (config) => withPodfile(config, (c) => {
  if (c.modResults.contents.includes(SATIR)) return c
  const yeni = c.modResults.contents.replace("  use_expo_modules!\n", (s) => s + SATIR)
  if (yeni === c.modResults.contents) throw new Error('Podfile değişmiş, ONNX satırı eklenemedi')
  c.modResults.contents = yeni
  return c
})
