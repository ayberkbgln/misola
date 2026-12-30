import { Stack, usePathname, useRouter } from 'expo-router'
import * as Acilis from 'expo-splash-screen'
import { StatusBar } from 'expo-status-bar'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Keyboard, View } from 'react-native'
import { KUTU } from '../../cekirdek/defter.ts'
import { ayar } from '../bag/ayar.ts'
import { bildir, izlenen } from '../bag/bildir.ts'
import { hizliKur } from '../bag/hizli.ts'
import { istek, istekAlindi, karsilik } from '../bag/istek.ts'
import { useDepo, useSoz } from '../bag/kanca.ts'
import { ZEMIN } from '../cizim/renk.ts'
import { cumle, yerine } from '../dil/index.ts'
import { ac, kayitDinle, uygulama } from '../kur.ts'
import { Bildir } from '../parca/Bildir.tsx'
import { Dugme, Isaret, Yazi } from '../parca/temel.tsx'

void Acilis.preventAutoHideAsync()

/** Dinleme ekranından çıkıldıktan sonra yazıya dönen notlar. */
const arkada = () => kayitDinle((o) => {
  if (o.tur !== 'bitti' || o.id === izlenen.id) return
  const { dil } = ayar.al(), konu = uygulama.al().m!.not(o.id)?.konu
  if (konu) bildir(!o.anladi ? cumle(dil, 'anlamadim') : konu === KUTU ? cumle(dil, 'kutuda') : yerine(dil, 'eklendi', konu), o.geriNo)
})

/** Dışarıdan gelen "not al". Dinleme ekranı açıksa isteği o alır. */
function Istek() {
  const son = useRef(0), n = useDepo(istek), { basladi } = useDepo(ayar), yol = usePathname(), git = useRouter()
  useEffect(() => {
    if (!n) return
    const k = karsilik({ hazir: true, basladi, yol, dinliyor: false })
    if (k === 'yeniden') return
    if (k === 'ac' && Date.now() - son.current > 800) {      // hızlı çift basışta ikinci ekran açılmaz
      son.current = Date.now()
      Keyboard.dismiss()
      git.push('/dinle')
    }
    istekAlindi()      // kurulum bitmediyse eksik olan zaten ekranda
  }, [n, basladi, yol, git])
  return null
}

export default function Kok() {
  const { m } = useDepo(uygulama), { basladi } = useDepo(ayar), { t } = useSoz(), [acilamadi, koy] = useState(false)
  const dene = useCallback(() => {
    koy(false)
    ac().catch(() => koy(true)).finally(() => Acilis.hideAsync())
  }, [])
  useEffect(dene, [dene])
  useEffect(arkada, [])
  useEffect(hizliKur, [])

  if (!m) {
    return (
      <View style={{ flex: 1, backgroundColor: ZEMIN, alignItems: 'center', justifyContent: 'center', gap: 20 }}>
        <Isaret en={68} />
        {acilamadi ? <Yazi px={18}>{t('hata')}</Yazi> : null}
        {acilamadi ? <Dugme yazi={t('yineDene')} cerceve="#7CE0B8" renk="#A9F0D3" bas={dene} /> : null}
      </View>
    )
  }
  return (
    <View style={{ flex: 1, backgroundColor: ZEMIN }}>
      <StatusBar style="light" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: ZEMIN } }}>
        <Stack.Protected guard={basladi} redirectTo="ilk">
          <Stack.Screen name="index" />
          <Stack.Screen name="konu" />
          <Stack.Screen name="not" />
          <Stack.Screen name="ara" options={{ animation: 'fade' }} />
          <Stack.Screen name="ayarlar" />
          <Stack.Screen name="hizli" />
          <Stack.Screen name="cihazlar" />
          <Stack.Screen name="lisanslar" />
          <Stack.Screen name="dinle" options={{ animation: 'fade', gestureEnabled: false }} />
        </Stack.Protected>
        <Stack.Protected guard={!basladi} redirectTo="index">
          <Stack.Screen name="ilk" options={{ animation: 'fade' }} />
        </Stack.Protected>
      </Stack>
      <Istek />
      <Bildir />
    </View>
  )
}
