# Misola telefon mimarisi

Claude ve GPT birlikte kararlaştırdı, 29 Aralık 2026. iOS ve Android için tek kod: Expo SDK 58, TypeScript.

## Kararlar

| Konu | Karar | Neden |
|---|---|---|
| Çatı | Expo SDK 58, React Native 0.88, expo-router, Skia, Reanimated | Tek kod, iki telefon |
| Konuşma | whisper.rn 0.8.0-rc.4 sabit sürüm, bir bağlayıcının arkasında | Kelime başına güven veriyor, "Anlayamadım" buna dayanıyor |
| Konuşma modeli | Aday: `small-q5_1` (190 MB), `small-q8_0` (264 MB). Beş adaylı çözme (`beamSize: 5`) ile. Gerçek insan sesiyle ölçmeden kesinleşmez | Yayınlanmış sonuçlarda `base` Türkçede 100 kelimede 28 ile 39 yanlış yapıyor, `small` 16 ile 24 |
| Konuşma algılama | Windows'takiyle aynı Silero v6 dosyası, kendi ONNX modülümüzde | 32 ms'de bir gerçek olasılık verir, bitiş kararı iki yerde aynı olur |
| Anlam modeli | Windows'taki `multilingual-e5-small`, kendi ONNX modülümüzde | Hazır paket bu React Native sürümünde iPhone'da çalışmıyor |
| Çekirdek | `cekirdek/`: bağımlılıksız TypeScript, dış dünya arayüzlerle | Node'da, telefon olmadan sınanır |
| Asıl kaynak | Telefonda SQLite. Markdown dışa aktarırken üretilir, ZIP içinde | Telefonda dolaşılan bir klasör yok |
| Eşitleme | Kullanıcının kendi Google Drive'ının gizli uygulama klasörü üzerinden, uçtan uca şifreli. Bilgisayarla aynı paket, aynı birleştirme kuralı. Uygulama öndeyken çalışır: not yazılınca 1,5 sn sonra, öne gelince, 60 sn'de bir | Sunucu yok, ücret yok, telefonda klasör seçtirmeye gerek kalmıyor |
| Eşleme | Karekod: yeni cihaz kodu gösterir, kasadaki okutur ya da tersi. Kurtarma anahtarı elle de yazılır | Anahtar Google'a hiç gitmez |
| Kayıt sonu | 1,6 sn sessizlik, hiç konuşulmazsa 6 sn, en uzun 5 dk; arama, kilit ve arka planda biter | |
| Adıyla açılma | Uygulamada yok. iPhone'da kullanıcı Vokal Kestirmeleri'ne kendisi öğretir | Telefon, arka planda sürekli dinlemeye izin vermiyor |

## Dosyalar ve yedek

| Yer | İçinde | Telefonun yedeğine |
|---|---|---|
| `notlar/misola.db` | notlar, konular, geri alma geçmişi, reddedilen öneriler | girer |
| `yerel/yerel.db` | yarım kalan kayıtlar, güvenilmeyen tahminler, kurulum kimliği | girmez |
| `yerel/anlam.db` | yazıların yönleri, yeniden üretilebilir | girmez |
| `yerel/ses/` | ses kayıtları: 30 gün ya da 100 MB | girmez |
| `yerel/model/` | indirilen modeller | girmez |

Yedekten dönen telefonda kurulum kimliği yoktur, cihaz yeni kimlik alır. Yalnız sesi olan not "Bu kaydın sesi önceki cihazda kaldı" der, oynatma düğmesi göstermez.

## Bölümler

- `cekirdek/` (GPT): karar veren her şey. `harf.ts` üretilir, elle değişmez.
- `modules/misola-onnx/` (Claude): Swift ve Kotlin. Anlam yönü, konuşma olasılığı, yedek dışı bırakma.
- `modules/misola-kisayol/` ve `plugins/kisayol/` (Claude): iPhone'da kestirme, denetim ve kilit ekranı düğmesi. Ayrıntı: [docs/iphone-kisayol.md](../docs/iphone-kisayol.md).
- `src/` (Claude): ekranlar ve çekirdeğin arayüzlerini telefona bağlayan dosyalar.
- `arac/referans.py` (Claude): Windows kodundan örnek ve ikili dosya üretir.
- `veri/`: `parca.bin` (ayırıcı), `konular.bin` (günlük konular).

## Windows'tan bilinçli farklar

1. Komut çıkınca ilk harf notun diline göre büyür. Windows'ta her dilde Türkçe kuralı işliyor.
2. "Anlaşılmadı" bilgisi ayrı alanda durur, JSON yazımına bağlı değildir.
3. En uzun kayıt 10 değil 5 dakika.
4. Aynı not birden çok cihazda değişince birleştirme sonucu geliş sırasına bağlı değildir. Windows 1.0.0'da 250 örneğin 14'ünde bağlıydı, sonraki sürüm bu kurala geçti.

## Eşitleme

İki tarafın ortak kuralları: [docs/esitleme.md](../docs/esitleme.md).

- `cekirdek/esit.ts`: paket, kasa, eşleme, tur. Bilgisayardaki eşi `misola/esit.py`. Biri değişince öteki de değişir, `arac/capraz.py` ikisini birbirine okutur.
- `src/bag/google.ts`: iPhone'da tarayıcıyla giriş (PKCE), Android'de `modules/misola-google`. Tek izin `drive.appdata`, uygulama Drive'daki öteki dosyaları göremez.
- **Bağlantıyı kesmek Google iznini geri çekmez.** Google izni projenin bütün istemcilerinden birden kaldırır, kullanıcının öteki cihazlarının eşitlemesi de dururdu. Yalnız bu cihazdaki belirteç silinir.
- İstemci kimlikleri derlerken `MISOLA_GOOGLE_IOS` ve `MISOLA_GOOGLE_ANDROID` ile verilir. Boşken eşitleme ekranı görünmez, şifreleme, Drive ve kamera kodu da pakete girmez (`metro.config.js`, `src/bag/esitKapali.ts`). Açarken `package.json` içindeki `expo.autolinking` altında o platformun listesinden `expo-camera` çıkar, unutulursa derleme durur.
- App Store: iPhone'da yalnız Apple'ın kendi şifrelemesi kullanılır, bu yüzden `ITSAppUsesNonExemptEncryption` eşitleme kapalıyken `false`. Eşitleme iPhone'da açılmadan önce `sifre.ts` CryptoKit'e geçer, yoksa bu yanıt yanlış olur.

## Sınama

`cekirdek/testler/` Node'da çalışır. Örnekler Windows kodundan üretilir; ayırıcı ve konu kararları birebir aynı çıkmalı. `referans/yonler.bin` büyük olduğu için depoda yok: yeni kopyada önce `mobil/arac/referans.py` çalışır, yoksa konu testleri atlanır.
Ses doğruluğu gerçek insan sesiyle ölçülür. Hedef: 10 kişide 100 kelimede en çok 3 yanlış. Anlaşılmayan kayıtlar ölçümden çıkarılmaz.
