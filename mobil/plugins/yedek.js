// Android'in kendi yedeğine yalnız notlar girer: sesler, modeller ve geçici işler telefonda kalır.
const fs = require('fs')
const path = require('path')
const { withAndroidManifest, withDangerousMod } = require('expo/config-plugins')

const NOT = '<include domain="file" path="notlar/" />'

module.exports = (config) => {
  config = withDangerousMod(config, ['android', (c) => {
    const d = path.join(c.modRequest.platformProjectRoot, 'app/src/main/res/xml')
    fs.mkdirSync(d, { recursive: true })
    fs.writeFileSync(path.join(d, 'misola_yedek_eski.xml'), `<?xml version="1.0" encoding="utf-8"?>\n<full-backup-content>${NOT}</full-backup-content>\n`)
    fs.writeFileSync(path.join(d, 'misola_yedek.xml'), `<?xml version="1.0" encoding="utf-8"?>\n<data-extraction-rules><cloud-backup>${NOT}</cloud-backup><device-transfer>${NOT}</device-transfer></data-extraction-rules>\n`)
    return c
  }])
  return withAndroidManifest(config, (c) => {
    const a = c.modResults.manifest.application[0].$
    a['android:allowBackup'] = 'true'
    a['android:fullBackupContent'] = '@xml/misola_yedek_eski'
    a['android:dataExtractionRules'] = '@xml/misola_yedek'
    return c
  })
}
