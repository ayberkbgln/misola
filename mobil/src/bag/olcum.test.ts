import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'

/** Yorumlar dışında kaynağın kendisi. */
const oku = (yol: string) => readFileSync(yol, 'utf8').replace(/\/\/.*/g, '')

test('iPhone’da ONNX Runtime ortamı hep ölçüm kapatıldıktan sonra kurulur', () => {
  const kok = join(import.meta.dirname, '../../modules'), kaynak = readdirSync(kok, { recursive: true, encoding: 'utf8' }).filter((f) => /\/ios\/.*\.(swift|m|mm)$/.test(f.replaceAll('\\', '/')))
  assert.ok(kaynak.length >= 2)
  let ortam = 0
  for (const f of kaynak) {
    const s = oku(join(kok, f))
    for (const m of s.matchAll(/\bORTEnv\s*\(|\bORTEnv\.init|\[ORTEnv alloc\]/g)) {
      ortam++
      assert.match(s.slice(0, m.index), /MisolaOlcumuKapat\(\)\s+(return )?(try )?$/, `${f}: ortamdan hemen önce ölçüm kapatılmalı`)
    }
    for (const m of s.matchAll(/->CreateEnv\w*\(/g)) assert.match(s.slice(0, m.index), /setenv\("ORT_DISABLE_TELEMETRY", "1", 1\)/, `${f}: önce ORT_DISABLE_TELEMETRY`)
  }
  assert.equal(ortam, 1)
  assert.match(oku(join(kok, 'misola-onnx/ios/Olcum.m')), /->DisableTelemetryEvents\(/)
})
