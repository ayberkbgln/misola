Pod::Spec.new do |s|
  s.name           = 'MisolaKisayol'
  s.version        = '1.0.0'
  s.summary        = 'Uygulama dışından gelen "not al" isteği'
  s.description    = 'Misola: kestirme, denetim ve Eylem Düğmesi isteğini JavaScript hazır olana kadar tutar'
  s.author         = 'Misola'
  s.homepage       = 'https://github.com/yulewiz/misola'
  s.license        = 'MIT'
  s.platforms      = { :ios => '16.4' }
  s.swift_version  = '5.9'
  s.source         = { git: '' }
  s.static_framework = true

  s.dependency 'ExpoModulesCore'

  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES' }
  s.source_files = '**/*.swift'
end
