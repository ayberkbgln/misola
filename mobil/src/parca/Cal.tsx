import { setAudioModeAsync, useAudioPlayer, useAudioPlayerStatus } from 'expo-audio'
import { useIsFocused } from 'expo-router'
import { useEffect } from 'react'
import { View } from 'react-native'
import type { Not } from '../../cekirdek/defter.ts'
import { useSoz } from '../bag/kanca.ts'
import { bildirSoz } from '../bag/bildir.ts'
import { SOLUK, saydam } from '../cizim/renk.ts'
import { sureAdi } from '../dil/index.ts'
import { uygulama } from '../kur.ts'
import { CIZIM, Dalga, Simge, Yazi } from './temel.tsx'

/** Notun sesi. Dosya eskiyip silindiyse yalnız dalgası kalır. */
export function Cal({ not, en, renk }: { not: Not; en: number; renk: string }) {
  const { t, dil } = useSoz(), c = useAudioPlayer(null, { updateInterval: 100 }), s = useAudioPlayerStatus(c)
  const boy = s.duration || not.sure || 0, onde = useIsFocused()
  useEffect(() => {
    if (!onde) c.pause()      // üstüne başka not açılınca ses arkada sürmesin
  }, [onde, c])
  async function bas() {
    if (s.playing) return c.pause()
    const { kayit } = uygulama.al().m!, yol = kayit.durum().asama === 'dinliyor' ? null : await kayit.sesYolu(not.id)
    if (!yol) return bildirSoz('hata')
    await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true })      // kayıt, sesi mikrofona ayarlamış olabilir
    if (!s.isLoaded) c.replace({ uri: yol })
    else if (s.didJustFinish || s.currentTime >= boy - .05) await c.seekTo(0)
    c.play()
  }
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
      {not.ses ? <Simge d={s.playing ? CIZIM.dur : CIZIM.cal} dolu renk={renk} zemin={saydam(renk, .12)} ad={t(s.playing ? 'dur' : 'dinle')} bas={() => void bas().catch(() => bildirSoz('hata'))} /> : null}
      <Dalga dalga={not.dalga} en={en - (not.ses ? 60 : 0) - 58} renk={renk} oran={s.playing || s.currentTime ? s.currentTime / (boy || 1) : 1} />
      {boy ? <Yazi px={15} renk={SOLUK} style={{ width: 44, textAlign: 'right', fontVariant: ['tabular-nums'] }}>{sureAdi(dil, s.playing ? s.currentTime : boy)}</Yazi> : null}
    </View>
  )
}
