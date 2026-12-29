const { getDefaultConfig } = require('expo/metro-config')

const ayar = getDefaultConfig(__dirname)
ayar.resolver.assetExts.push('bin', 'onnx')
module.exports = ayar
