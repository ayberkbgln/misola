import { NativeModule, requireNativeModule } from 'expo'

type Olaylar = { kesinti: (o: { neden: 'arama' | 'kesinti' }) => void }

declare class MisolaOnnx extends NativeModule<Olaylar> {
  anlamYukle(yol: string): Promise<void>
  anlamYon(kimlikler: number[]): Promise<number[]>
  anlamBirak(): Promise<void>
  vadYukle(yol: string): Promise<void>
  /** hat: 0 canlı kayıt, 1 yarım kalanın incelenmesi. İkisi aynı anda yürür. */
  vadSifirla(hat: number): void
  /** 512 örnek, 16 kHz. Dönen: konuşma olasılığı. */
  vadVer(hat: number, p: Int16Array): number
  /** Telefonun belleği, bayt. Yalnız iPhone'da var. */
  bellek(): number
  /** Duraklayan uygulama arkaya mı gitti, yoksa hemen geri mi geldi? Yalnız Android'de var. */
  arkada(): Promise<boolean>
  /** iPhone'da klasörü iCloud yedeğinin dışında tutar. */
  yedekDisi(adres: string): void
}

export default requireNativeModule<MisolaOnnx>('MisolaOnnx')
