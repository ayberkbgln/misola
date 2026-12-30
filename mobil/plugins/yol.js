// Derleyen bilgisayarın klasör yolu (içinde kullanıcı adı da var) C++ kitaplıklarının içine yazılmaz.
const { withProjectBuildGradle } = require('expo/config-plugins')

const EK = `
// misola-yol
subprojects { p ->
  ['com.android.application', 'com.android.library'].each { id ->
    p.plugins.withId(id) {
      def yol = "-ffile-prefix-map=\${System.getProperty('user.home')}=."
      p.android.defaultConfig.externalNativeBuild.cmake {
        cFlags yol
        cppFlags yol
      }
    }
  }
}
`

module.exports = (config) => withProjectBuildGradle(config, (c) => {
  const g = c.modResults.contents, yer = g.indexOf('\napply plugin:')
  if (g.includes('// misola-yol')) return c
  if (yer < 0) throw new Error('build.gradle değişmiş, yol temizliği eklenemedi')
  c.modResults.contents = g.slice(0, yer) + EK + g.slice(yer)      // eklentiler app'i hemen okutuyor, sonraya yazılan ona yetişmez
  return c
})
