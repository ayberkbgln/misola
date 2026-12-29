import { CameraView, useCameraPermissions } from 'expo-camera'
import { useEffect, useRef, useState } from 'react'
import { AppState, Linking, Modal, StyleSheet, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useSoz } from '../bag/kanca.ts'
import { ZEMIN, saydam } from '../cizim/renk.ts'
import { CIZIM, Dugme, Simge, Yazi } from './temel.tsx'

/** Eşleme kodunu okur. Misola'nın olmayan kodlar geçilir, okunan kod bir kez verilir. */
export function Kamera({ yazi, kapat, okundu }: { yazi: string; kapat: () => void; okundu: (kod: string) => void }) {
  const { t } = useSoz(), ic = useSafeAreaInsets(), [izin, iste, bak] = useCameraPermissions(), [yanlis, koy] = useState(false), bitti = useRef(false)
  useEffect(() => {
    bitti.current = false
    return () => { bitti.current = true }
  }, [])
  useEffect(() => {
    if (izin && !izin.granted && izin.canAskAgain) void iste()
  }, [izin?.granted, izin?.canAskAgain])
  useEffect(() => {
    const d = AppState.addEventListener('change', (h) => h === 'active' && void bak())      // ayarlardan izin verip dönmüş olabilir
    return () => d.remove()
  }, [bak])
  return (
    <Modal visible animationType="fade" onRequestClose={kapat} statusBarTranslucent navigationBarTranslucent>
      <View accessibilityViewIsModal style={{ flex: 1, backgroundColor: ZEMIN }}>
        {izin?.granted ? (
          <CameraView
            style={StyleSheet.absoluteFill}
            facing="back"
            barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
            onBarcodeScanned={({ data }) => {
              if (bitti.current) return
              if (!/^MISOLA:[AB]:/.test(data)) return koy(true)
              bitti.current = true
              okundu(data)
            }}
          />
        ) : null}
        <View style={{ paddingTop: ic.top + 4, paddingHorizontal: 12 }}><Simge d={CIZIM.kapat} ad={t('kapat')} bas={kapat} zemin={saydam(ZEMIN, .7)} /></View>
        <View pointerEvents="none" style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
          {izin?.granted ? <View style={{ width: '66%', aspectRatio: 1, borderRadius: 26, borderWidth: 2, borderColor: '#A9F0D3' }} /> : null}
        </View>
        <View style={{ padding: 24, paddingBottom: ic.bottom + 24, gap: 16, alignItems: 'center', backgroundColor: saydam(ZEMIN, .86) }}>
          <Yazi px={18} accessibilityLiveRegion="polite" style={{ textAlign: 'center' }}>{izin && !izin.granted ? t('kameraKapali') : yanlis ? t('kodBaska') : yazi}</Yazi>
          {izin && !izin.granted && !izin.canAskAgain ? <Dugme yazi={t('ayarlariAc')} cerceve="#7CE0B8" renk="#A9F0D3" bas={() => void Linking.openSettings()} /> : null}
        </View>
      </View>
    </Modal>
  )
}
