Pod::Spec.new do |s|
  s.name           = 'MisolaOnnx'
  s.version        = '1.0.0'
  s.summary        = 'Anlam yönü ve konuşma algılama, telefonda'
  s.description    = 'Misola: multilingual-e5-small ve Silero VAD, resmî ONNX Runtime ile'
  s.author         = 'Misola'
  s.homepage       = 'https://github.com/yulewiz/misola'
  s.license        = 'MIT'
  s.platforms      = { :ios => '16.4' }
  s.swift_version  = '5.9'
  s.source         = { git: '' }
  s.static_framework = true

  s.dependency 'ExpoModulesCore'
  s.dependency 'onnxruntime-objc', '1.30.0'

  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES' }
  s.source_files = '**/*.{h,m,mm,swift}'
end
