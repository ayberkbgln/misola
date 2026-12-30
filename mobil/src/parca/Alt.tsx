import { useEffect, useState, type ReactNode } from 'react'
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, TextInput, View, useWindowDimensions } from 'react-native'
import Animated, { SlideInDown } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { KUTU } from '../../cekirdek/defter.ts'
import { CIZGI, KART, SOLUK, YAZI, ZEMIN } from '../cizim/renk.ts'
import { istek } from '../bag/istek.ts'
import { useSoz, useVeri } from '../bag/kanca.ts'
import { Dugme, Yazi } from './temel.tsx'

/** iPhone, kapanan kartın üstüne yeni pencere açmaz. */
export const kapaninca = (f: () => void) => void setTimeout(f, 350)

/** Alttan açılan kart. */
export function Alt({ acik, kapat, baslik, children }: { acik: boolean; kapat: () => void; baslik?: string; children: ReactNode }) {
  const { height: boy } = useWindowDimensions(), ic = useSafeAreaInsets(), { t } = useSoz()
  useEffect(() => (acik ? istek.dinle(() => {
    if (istek.al()) kapat()      // açık kart dinleme ekranını örterdi
  }) : undefined), [acik, kapat])
  return (
    <Modal visible={acik} transparent animationType="fade" onRequestClose={kapat} statusBarTranslucent navigationBarTranslucent>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={{ flex: 1, justifyContent: 'flex-end' }}>
        <Pressable onPress={kapat} accessibilityRole="button" accessibilityLabel={t('kapat')} style={[StyleSheet.absoluteFill, { backgroundColor: 'rgba(4,5,8,.66)' }]} />
        <Animated.View entering={SlideInDown.duration(240)} accessibilityViewIsModal style={{ maxHeight: boy * .72, backgroundColor: KART, borderTopLeftRadius: 26, borderTopRightRadius: 26, paddingTop: 22, paddingHorizontal: 24, paddingBottom: ic.bottom + 16 }}>
          {baslik ? <Yazi px={18} kalin={500} accessibilityRole="header" style={{ marginBottom: 12 }}>{baslik}</Yazi> : null}
          {children}
        </Animated.View>
      </KeyboardAvoidingView>
    </Modal>
  )
}

/** Tek satırlık yazı alanı ve onay düğmesi. */
export function Yazilan({ ipucu, ilk = '', dugme, ver, odak, zemin = ZEMIN }: { ipucu: string; ilk?: string; dugme: string; ver: (y: string) => void | false; odak?: boolean; zemin?: string }) {
  const [y, koy] = useState(ilk), tamam = () => {
    if (!y.trim()) return
    if (ver(y.trim()) !== false) koy('')      // kabul edilmeyen yazı yerinde kalır
  }
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 52, borderRadius: 16, backgroundColor: zemin, paddingLeft: 16, paddingRight: 4 }}>
      <TextInput
        value={y}
        onChangeText={koy}
        onSubmitEditing={tamam}
        placeholder={ipucu}
        placeholderTextColor={SOLUK}
        accessibilityLabel={ipucu}
        autoFocus={odak}
        returnKeyType="done"
        maxLength={60}
        maxFontSizeMultiplier={1.4}
        style={{ flex: 1, color: YAZI, fontFamily: 'HankenGrotesk-Regular', fontSize: 17, paddingVertical: 12 }}
      />
      <Dugme yazi={dugme} bas={tamam} kapali={!y.trim()} />
    </View>
  )
}

export function Satir({ yazi, sag, bas, renk, secili, son }: { yazi: string; sag?: string; bas: () => void; renk?: string; secili?: boolean; son?: boolean }) {
  return (
    <Pressable onPress={bas} accessibilityRole="button" accessibilityState={{ selected: !!secili }} style={({ pressed }) => ({ minHeight: 54, paddingVertical: 8, flexDirection: 'row', alignItems: 'center', gap: 14, borderBottomWidth: son ? 0 : 1, borderColor: CIZGI, opacity: pressed ? .6 : 1 })}>
      {renk ? <View style={{ width: 10, height: 10, borderRadius: 5, backgroundColor: renk }} /> : null}
      <Yazi px={18} style={{ flex: 1 }}>{yazi}</Yazi>
      {sag ? <Yazi px={16} renk={SOLUK} style={{ fontVariant: ['tabular-nums'] }}>{sag}</Yazi> : null}
    </Pressable>
  )
}

/** Konular. `yeni` verilirse üstte yenisini açma alanı da durur. */
export function KonuListesi({ sec, haric, yeni }: { sec: (ad: string) => void; haric?: string; yeni?: boolean }) {
  const { t, konuAdi } = useSoz(), L = useVeri((m) => m.konular()).filter((k) => k.ad !== haric && (yeni || k.ad !== KUTU))
  return (
    <>
      {yeni ? <Yazilan ipucu={t('yeniKonu')} dugme={t('tamam')} ver={sec} /> : null}
      <ScrollView keyboardShouldPersistTaps="handled" style={{ marginTop: 6 }}>
        {L.map((k, i) => <Satir key={k.ad} yazi={konuAdi(k.ad)} sag={String(k.sayi)} renk={k.renk} bas={() => sec(k.ad)} son={i === L.length - 1} />)}
      </ScrollView>
    </>
  )
}

export function KonuSec({ acik, kapat, sec, haric }: { acik: boolean; kapat: () => void; sec: (ad: string) => void; haric?: string }) {
  const { t } = useSoz()
  return (
    <Alt acik={acik} kapat={kapat} baslik={t('baskaKonu')}>
      <KonuListesi yeni haric={haric} sec={(ad) => {
        kapat()
        sec(ad)
      }} />
    </Alt>
  )
}
