const MIKROFON = {
  tr: 'Misola, söylediğin notu yazıya çevirmek için mikrofonu kullanır. Ses telefondan çıkmaz.',
  en: 'Misola uses the microphone to turn what you say into a note. Audio never leaves your phone.',
  de: 'Misola nutzt das Mikrofon, um Gesagtes in eine Notiz zu verwandeln. Der Ton verlässt dein Telefon nie.',
  es: 'Misola usa el micrófono para convertir lo que dices en una nota. El audio nunca sale de tu teléfono.',
  fr: 'Misola utilise le micro pour transformer tes paroles en note. L’audio ne quitte jamais ton téléphone.',
}

const KAMERA = {
  tr: 'Misola, öbür cihazındaki eşleme kodunu okumak için kamerayı kullanır. Görüntü saklanmaz.',
  en: 'Misola uses the camera to scan the pairing code on your other device. No picture is kept.',
  de: 'Misola nutzt die Kamera, um den Kopplungscode auf deinem anderen Gerät zu scannen. Es wird kein Bild gespeichert.',
  es: 'Misola usa la cámara para escanear el código de enlace de tu otro dispositivo. No se guarda ninguna imagen.',
  fr: 'Misola utilise la caméra pour scanner le code d’association de ton autre appareil. Aucune image n’est gardée.',
}

const kimlik = (ad) => (process.env[ad] ?? '').trim()
const GOOGLE = { ios: kimlik('MISOLA_GOOGLE_IOS'), android: kimlik('MISOLA_GOOGLE_ANDROID') }
// Kamera yalnız eşitlemenin karekodu için. Eşitleme kapalıyken izni istenmez, kitaplığı da pakete girmez.
const { autolinking } = require('./package.json').expo
for (const p of ['ios', 'android'])
  if (!!GOOGLE[p] === !!autolinking[p]?.exclude?.includes('expo-camera'))
    throw new Error(`package.json: expo.autolinking.${p}.exclude, eşitleme ${GOOGLE[p] ? 'açıkken expo-camera içermemeli' : 'kapalıyken expo-camera içermeli'}`)

module.exports = {
  name: 'Misola',
  slug: 'misola',
  version: require('./package.json').version,
  // İkincisi Google girişinin iPhone'da uygulamaya döndüğü adres.
  scheme: ['misola', ...(GOOGLE.ios ? ['com.googleusercontent.apps.' + GOOGLE.ios.replace('.apps.googleusercontent.com', '')] : [])],
  orientation: 'portrait',
  userInterfaceStyle: 'dark',
  backgroundColor: '#08090D',
  icon: './varlik/simge.png',
  // Ad dil dosyalarında da yazılı: Apple'ın Kestirmeler düğmesi onu yalnız oradan okur, yoksa "Misola kestirmeleri" yerine "kestirmeleri" yazar.
  locales: Object.fromEntries(Object.entries(MIKROFON).map(([d, y]) => [d, { ios: { CFBundleDisplayName: 'Misola', NSMicrophoneUsageDescription: y, ...(GOOGLE.ios && { NSCameraUsageDescription: KAMERA[d] }) } }])),
  ios: {
    bundleIdentifier: 'app.misola',
    buildNumber: '2',
    supportsTablet: false,
    // Eşitleme yokken yalnız iOS'un kendi şifrelemesi kullanılır. Eşitleme açılınca bu yanıt yeniden düşünülür.
    infoPlist: { CFBundleDevelopmentRegion: 'en', ...(!GOOGLE.ios && { ITSAppUsesNonExemptEncryption: false }) },
    privacyManifests: {
      NSPrivacyTracking: false,
      NSPrivacyCollectedDataTypes: [],
      NSPrivacyAccessedAPITypes: [
        { NSPrivacyAccessedAPIType: 'NSPrivacyAccessedAPICategoryFileTimestamp', NSPrivacyAccessedAPITypeReasons: ['C617.1'] },
        { NSPrivacyAccessedAPIType: 'NSPrivacyAccessedAPICategoryDiskSpace', NSPrivacyAccessedAPITypeReasons: ['E174.1'] },
      ],
    },
  },
  android: {
    package: 'app.misola',
    versionCode: 2,
    adaptiveIcon: { foregroundImage: './varlik/simge-on.png', monochromeImage: './varlik/simge-tek.png', backgroundColor: '#08090D' },
    permissions: [...(GOOGLE.android ? ['android.permission.CAMERA'] : []), 'android.permission.RECORD_AUDIO', 'android.permission.INTERNET'],
    blockedPermissions: [
      ...(GOOGLE.android ? [] : ['android.permission.CAMERA']),
      'android.permission.READ_EXTERNAL_STORAGE',
      'android.permission.WRITE_EXTERNAL_STORAGE',
      'android.permission.SYSTEM_ALERT_WINDOW',
      'android.permission.FOREGROUND_SERVICE',
      'android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK',
      'android.permission.USE_BIOMETRIC',
      'android.permission.USE_FINGERPRINT',
    ],
  },
  plugins: [
    'expo-router',
    'expo-asset',
    'expo-localization',
    'expo-web-browser',
    ['expo-audio', { microphonePermission: MIKROFON.en, enableBackgroundPlayback: false, enableBackgroundRecording: false }],
    ...(GOOGLE.ios || GOOGLE.android ? [['expo-camera', { cameraPermission: GOOGLE.ios ? KAMERA.en : false, microphonePermission: MIKROFON.en, recordAudioAndroid: false }]] : []),
    ['expo-secure-store', { configureAndroidBackup: false, faceIDPermission: false }],
    ['expo-sqlite', { enableFTS: true }],
    ['expo-font', { fonts: ['./yazitipi/Geologica-Light.ttf', './yazitipi/HankenGrotesk-Regular.ttf', './yazitipi/HankenGrotesk-Medium.ttf', './yazitipi/HankenGrotesk-SemiBold.ttf'] }],
    ['expo-splash-screen', { backgroundColor: '#08090D', image: './varlik/acilis.png', imageWidth: 120 }],
    ['expo-build-properties', { android: { minSdkVersion: 26 } }],
    './plugins/yedek.js',
    './plugins/onnx.js',
    './plugins/imza.js',
    './plugins/yol.js',
    './plugins/kisayol.js',
  ],
  // Google Cloud'daki istemci kimlikleri. Boşken eşitleme ekranı hiç görünmez.
  extra: { google: GOOGLE },
  experiments: { typedRoutes: true, reactCompiler: true },
}
