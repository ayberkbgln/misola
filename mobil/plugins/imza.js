// Yayın imzası depoya girmez: MISOLA_ANDROID_KEY, storeFile, storePassword ve keyAlias yazan ayar dosyasının yoludur.
// Verilmezse paket yalnız denemek için, hata ayıklama anahtarıyla imzalanır ve Play kabul etmez.
const { withAppBuildGradle } = require('expo/config-plugins')

const AYAR = `
        yayin {
            def ayar = System.getenv('MISOLA_ANDROID_KEY')
            if (ayar) {
                def p = new Properties()
                new File(ayar).withInputStream { p.load(it) }
                storeFile new File(p.getProperty('storeFile').replaceFirst('^(~|\\\\$HOME)', java.util.regex.Matcher.quoteReplacement(System.getProperty('user.home'))))
                storePassword p.getProperty('storePassword')
                keyAlias p.getProperty('keyAlias')
                keyPassword p.getProperty('keyPassword') ?: p.getProperty('storePassword')
            }
        }`

module.exports = (config) => withAppBuildGradle(config, (c) => {
  const g = c.modResults.contents
  if (g.includes('signingConfigs.yayin')) return c
  // Yalnız buildTypes içindeki release bloğunun kendi satırı değişir, blok sekiz boşluklu ayraçla biter.
  const yayin = /\n    buildTypes \{\n(?:(?!\n    \}).)*?\n        release \{\n((?:(?!\n        \}).)*)/s.exec(g)?.[1], satir = /^ +signingConfig signingConfigs\.debug$/gm
  if (g.split('\n    signingConfigs {\n').length !== 2 || yayin?.match(satir)?.length !== 1) throw new Error('build.gradle değişmiş, yayın imzası eklenemedi')
  c.modResults.contents = g.replace(yayin, () => yayin.replace(satir, (s) => s.replace('signingConfigs.debug', "System.getenv('MISOLA_ANDROID_KEY') ? signingConfigs.yayin : signingConfigs.debug")))
    .replace('\n    signingConfigs {', (s) => s + AYAR)
  return c
})
