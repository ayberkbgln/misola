import { initWhisper, type WhisperContext } from 'whisper.rn'
import type { Whisper } from '../../cekirdek/yazi.ts'
import { MisolaHata } from '../../cekirdek/temel.ts'
import { ipucu } from '../../cekirdek/yazi.ts'
import { modelYolu } from './model.ts'
import { cozumden } from './cozum.ts'

const BEKLE = 3 * 60_000             // kullanılmayınca bellekten iner
const ADAY = 5                       // 24 cümlede 28 yerine 21 yanlış kelime, süresi aynı
let ag: Promise<WhisperContext> | null = null, inis: ReturnType<typeof setTimeout> | undefined, suren = 0, yuklu = ''

let birakiliyor: Promise<void> | null = null

/** `ben`: çağıranın kendi süren işi. Bu arada daha büyük model indiyse ve başka iş yoksa ona geçer. */
async function yukle(ben: number): Promise<WhisperContext> {
  if (birakiliyor) await birakiliyor
  if (ag && suren === ben && (modelYolu('yazi')?.uri ?? yuklu) !== yuklu) await bosalt()
  clearTimeout(inis)
  return (ag ??= (async () => {
    const f = modelYolu('yazi')
    if (!f) throw new MisolaHata('model', 'Konuşma modeli inmedi')
    yuklu = f.uri
    return initWhisper({ filePath: f.uri })
  })().catch((e) => {
    ag = null
    throw e instanceof MisolaHata ? e : new MisolaHata('model', String(e))
  }))
}

function bosalt(): Promise<void> {
  return (birakiliyor ??= ag!.catch(() => null).then(c => c?.release()).finally(() => {
    ag = birakiliyor = null
  }))
}

export const whisper: Whisper = {
  async yukle() {
    await yukle(0)
    clearTimeout(inis)
    if (!suren) inis = setTimeout(() => void whisper.birak(), BEKLE)
  },

  coz(pcm, ayar) {
    let iptal = false, dur: (() => Promise<void>) | null = null
    suren++
    const sonuc = (async () => {
      try {
        const c = await yukle(1)
        if (iptal) throw new MisolaHata('iptal', 'Vazgeçildi')
        const is = c.transcribeData(pcm, { language: ayar.dil, prompt: ipucu(ayar.dil, ayar.sozluk), includeTokens: true, suppressNst: true, beamSize: ADAY })
        dur = is.stop
        const r = await is.promise
        if (iptal || r.isAborted) throw new MisolaHata('iptal', 'Vazgeçildi')
        return cozumden(r, ayar.dil)
      } finally {
        clearTimeout(inis)
        if (!--suren) inis = setTimeout(() => void whisper.birak(), BEKLE)
      }
    })()
    return {
      sonuc,
      async dur() {
        iptal = true
        try { await dur?.() } catch { /* İş zaten bitmiş olabilir. */ }
      },
    }
  },

  async birak() {
    clearTimeout(inis)
    if (birakiliyor) return birakiliyor
    if (!suren && ag) return bosalt()
  },
}
