// Telefonun kendi ekranlarında görünen sözler: Kestirmeler, Spotlight, Siri, Denetim Merkezi, kilit ekranı.
// Anahtar İngilizcesidir, Swift kodunda da öyle geçer. Uygulamanın içindeki sözler src/dil'de.
const DILLER = ['en', 'tr', 'de', 'es', 'fr']

const METIN = {
  'Take a note': { tr: 'Not al', de: 'Notiz aufnehmen', es: 'Tomar nota', fr: 'Prendre une note' },
  'Opens Misola and starts listening.': {
    tr: 'Misola’yı açar ve dinlemeye başlar.',
    de: 'Öffnet Misola und hört sofort zu.',
    es: 'Abre Misola y empieza a escuchar.',
    fr: 'Ouvre Misola et commence à écouter.',
  },
}

// Siri'ye söylenenler. ${applicationName} her sözde bir kez geçmek zorunda.
const SIRI = {
  'Take a note with ${applicationName}': { tr: '${applicationName} ile not al', de: 'Notiz mit ${applicationName} aufnehmen', es: 'Toma nota con ${applicationName}', fr: 'Prends une note avec ${applicationName}' },
  '${applicationName} take a note': { tr: '${applicationName} not al', de: '${applicationName} Notiz aufnehmen', es: '${applicationName} toma nota', fr: '${applicationName} prends une note' },
  'Make a note with ${applicationName}': { tr: '${applicationName} ile not tut', de: 'Mach eine Notiz mit ${applicationName}', es: 'Haz una nota con ${applicationName}', fr: 'Fais une note avec ${applicationName}' },
  '${applicationName} listen': { tr: '${applicationName} dinle', de: '${applicationName} hör zu', es: '${applicationName} escucha', fr: '${applicationName} écoute' },
  '${applicationName}': { tr: '${applicationName}', de: '${applicationName}', es: '${applicationName}', fr: '${applicationName}' },
}

/** Xcode'un sözlük dosyası (.xcstrings). */
const katalog = (L) => JSON.stringify({
  sourceLanguage: 'en',
  strings: Object.fromEntries(Object.entries(L).map(([en, d]) => [en, {
    extractionState: 'manual',
    localizations: Object.fromEntries(Object.entries({ en, ...d }).map(([k, value]) => [k, { stringUnit: { state: 'translated', value } }])),
  }])),
  version: '1.0',
}, null, 2) + '\n'

/** Tek dilin eski biçimli sözlük dosyası (.strings). */
const sozluk = (L, dil) => Object.entries(L).map(([en, d]) => `${JSON.stringify(en)} = ${JSON.stringify(d[dil] ?? en)};\n`).join('')

module.exports = { DILLER, METIN, SIRI, katalog, sozluk }
