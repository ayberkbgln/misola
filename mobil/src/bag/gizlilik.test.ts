import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const oku = (y: string) => readFileSync(new URL('../../modules/misola-onnx/' + y, import.meta.url), 'utf8')

test('Android\'de ONNX Runtime kullanım ölçümü gönderemez', () => {
  assert.match(oku('android/src/main/AndroidManifest.xml'), /<provider\s[^>]*"ai\.onnxruntime\.TelemetryInitializer"[^>]*tools:node="remove"/)
  // Kitaplık SessionOptions() ile bile yüklenir, bu yüzden kapatma modül kurulurken yapılır
  assert.match(oku('android/src/main/java/app/misola/onnx/MisolaOnnxModule.kt'), /class MisolaOnnxModule : Module\(\) \{\s+(\/\/.*\s+)?init \{ Os\.setenv\("ORT_DISABLE_TELEMETRY", "1", true\) \}/)
})
