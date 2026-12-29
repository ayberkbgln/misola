import type { Vad } from '../../cekirdek/ses.ts'
import Yerli from '../../modules/misola-onnx'
import { gomulu, yolu } from './dosya.ts'

let yuklu: Promise<void> | null = null

export const vadYukle = () => (yuklu ??= gomulu(require('../../veri/silero_vad_v6.onnx')).then((f) => Yerli.vadYukle(yolu(f))).catch((e) => {
  yuklu = null
  throw e
}))

function kur(hat: number): Vad {
  return {
    async sifirla() {
      await vadYukle()
      Yerli.vadSifirla(hat)
    },
    ver: async (p) => Yerli.vadVer(hat, p),
    birak: async () => {},           // 1 MB, uygulama boyunca durur
  }
}

export const vad = kur(0), taramaVad = kur(1)
