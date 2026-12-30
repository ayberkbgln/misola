import { depo } from './depo.ts'
import type * as Acik from './esit.ts'

/** Google kimliği verilmeden derlenen uygulamada esit.ts'in yerine geçer (metro.config.js). Şifreleme, Drive ve giriş kodu pakete girmez. */
const yok = async (): Promise<Acik.Sonuc> => 'kapali', bos = { hal: 'kapali', acik: 0, son: 0, bekleyen: 0, bozuk: 0, bekle: 0, hazir: 0, mesgul: 0, eslestir: 0 } as const

export const esitDurum: typeof Acik.esitDurum = depo<Acik.Durum>(bos)
export const esitlemeKur: typeof Acik.esitlemeKur = () => {}
export const esitleme: typeof Acik.esitleme = {
  durum: esitDurum.al, dinle: esitDurum.dinle, simdi: async () => {}, kodGoster: () => ({ yazi: '', bitis: 0, kapat() {} }),
  anahtar: () => null, cihazlar: () => [], ac: yok, vazgec() {}, kapat() {}, kodOkundu: yok, anahtarYaz: yok,
}
