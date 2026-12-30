# Misola telefon mimarisi

Claude ve GPT birlikte kararlaştırdı, 29 Aralık 2026. iOS ve Android için tek kod: Expo SDK 58, TypeScript.

## Kararlar

| Konu | Karar | Neden |
|---|---|---|
| Çatı | Expo SDK 58, React Native 0.88, expo-router, Skia, Reanimated | Tek kod, iki telefon |
| Konuşma | whisper.rn 0.8.0-rc.4 sabit sürüm, bir bağlayıcının arkasında | Kelime başına güven veriyor, "Anlayamadım" buna dayanıyor |
| Konuşma modeli | Belleği 6 GB ve üstü iPhone'da `large-v3-turbo-q5_0` (574 MB), ötekilerde ve Android'de `small-q5_1` (190 MB). Beş adaylı çözme (`beamSize: 5`) ile. Büyüğü inene kadar önceden inmiş küçüğü çalışır, küçüğü sonraki açılışta silinir | Büyük model 100 kelimede 15 yerine 10 yanlış yapıyor ama Android'de iş işlemciye kalıyor, orada küçüğün iki katından uzun sürüyor. Gerçek telefonda ve insan sesiyle ölçülmedi |
| Modele verilen ipucu | Her çözümde hazır konu adları, kullanıcının kelimeleri, en sonda `Misola. Misola, bi not al.` (beş dilde karşılığı). Baştaki boşluk şart | Aşağıda, "Konuşma ölçümü" |
| Konuşma algılama | Windows'takiyle aynı Silero v6 dosyası, kendi ONNX modülümüzde | 32 ms'de bir gerçek olasılık verir, bitiş kararı iki yerde aynı olur |
| Anlam modeli | Windows'taki `multilingual-e5-small`, kendi ONNX modülümüzde | Hazır paket bu React Native sürümünde iPhone'da çalışmıyor |
| Kullanım ölçümü | Kapalı. ONNX Runtime 1.30 kendi başına Microsoft'a sürüm, cihaz bilgisi ve telefonun kimliğini gönderiyor. Android'de gönderen parça manifestten çıkarılır, `ORT_DISABLE_TELEMETRY=1` kitaplık yüklenmeden verilir. `setTelemetry(false)` yetmez, ilk olay yine gider | Misola kullanım bilgisi göndermez. Kitaplık yükseltilince ağ yeniden dinlenir, derlenen APK'nın manifestinde `TelemetryInitializer` aranır. Benzeticide 30 Aralık'ta ölçüldü: 1.0.0 açılınca `mobile.events.data.microsoft.com` adresine gidiyor, bu sürüm hiçbir adrese gitmiyor |
| Çekirdek | `cekirdek/`: bağımlılıksız TypeScript, dış dünya arayüzlerle | Node'da, telefon olmadan sınanır |
| Asıl kaynak | Telefonda SQLite. Markdown dışa aktarırken üretilir, ZIP içinde | Telefonda dolaşılan bir klasör yok |
| Eşitleme | Kullanıcının kendi Google Drive'ının gizli uygulama klasörü üzerinden, uçtan uca şifreli. Bilgisayarla aynı paket, aynı birleştirme kuralı. Uygulama öndeyken çalışır: not yazılınca 1,5 sn sonra, öne gelince, 60 sn'de bir | Sunucu yok, ücret yok, telefonda klasör seçtirmeye gerek kalmıyor |
| Eşleme | Karekod: yeni cihaz kodu gösterir, kasadaki okutur ya da tersi. Kurtarma anahtarı elle de yazılır | Anahtar Google'a hiç gitmez |
| Kayıt sonu | 1,6 sn sessizlik, hiç konuşulmazsa 6 sn, en uzun 5 dk; arama, kilit ve arka planda biter | |
| Tek dokunuş | iPhone: kestirme, Eylem Düğmesi, Denetim Merkezi, kilit ekranı. Android: hızlı ayar kutucuğu, ana ekran düğmesi, simgeye uzun basınca "Not al". Android'in üçü `misola:///dinle` açar | Adıyla çağırmanın yerini tutan en kısa yol |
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
- `modules/misola-kisayol/ios/`, `index.ts` ve `plugins/kisayol/` (Claude): iPhone'da kestirme, denetim ve kilit ekranı düğmesi. Ayrıntı: [docs/iphone-kisayol.md](../docs/iphone-kisayol.md).
- `modules/misola-kisayol/android/` (GPT, Claude): Android'in üç tek dokunuşluk girişi. JavaScript tarafı yok, yalnız adresi açar. `MisolaKisayol` adında bir Expo modülü tanımlamaz: `index.ts` onu yalnız iPhone'da bulmalı.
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

### Konuşma ölçümü, 30 Aralık 2026

whisper.rn'in kendi motoru, `small-q5_1`, beş aday, Mac'in ekran kartı. 160 kayıt, 750 kelime: iki yapay Türkçe ses (düz yazı, günlük konuşma, ipucu seçilirken bakılmamış cümleler) ve dört dilde sekizer cümle. Yapay ses gerçek insanın yerini tutmaz, yalnız iki hâli karşılaştırır.

| İpucu | Yanlış kelime | Adın kaçtığı kayıt | Türkçe günlük | Türkçe düz yazı |
|---|---|---|---|---|
| Yok (1.0.0) | 149 | 34'te 15 | 172'de 57 | 270'te 37 |
| `Misola. Misola, bi not al.` | 129 | 34'te 6 | 45 | 44 |
| Aynısı, başında boşlukla | 114 | 34'te 2 | 38 | 43 |
| Aynısı, önünde hazır konu adları **(seçilen)** | 110 | 34'te 1 | 32 | 39 |
| ` Selam Misola, bi şey söyleyeceğim.` | 127 | 34'te 2 | 50 | 39 |

- Konu adlarının kazancı küçük (114'ten 110'a), görülmemiş cümlelerde 21'den 26'ya kötüleşti. Adı hiç kaçırmamaya daha yakın olduğu için seçildi, gerçek sesle yeniden bakılır.
- Bilgisayarın motoru (CTranslate2) aynı ipucuyla başka sonuç veriyor, telefon kararı onunla verilmez. Ölçüm whisper.rn'in kaynağından derlenen küçük bir programla yapıldı.
- "geliyom, bişey" gibi yazılmış ipucu (bilgisayarın motorunda) günlük konuşmada iyi, ama söylenen "geliyorum"u da "geliyom" yapıyor.
- Aynı 160 kayıt, aynı ipucu, iki model:

| Model | Yanlış kelime | Adın kaçtığı | Türkçe günlük (172) | Türkçe düz yazı (270) | Görülmemiş (134) | Dört dil (174) | En çok bellek |
|---|---|---|---|---|---|---|---|
| `small-q5_1` | 110 | 34'te 1 | 32 | 39 | 26 | 13 | 510 MB |
| `large-v3-turbo-q5_0` | 78 | 34'te 0 | 35 | 19 | 20 | 4 | 880 MB |

- Büyük model günlük konuşmada geride: "valla"yı "vallahi", "bi"yi "bir" yapmaya daha yatkın. Kayıt başına 3-4 sn (M1'in ekran kartı, küçüğü 1-1,5 sn). Yalnız işlemciyle, yüklü makinede yan yana: küçüğü 19 sn, büyüğü 44 sn.
- `audioCtx: 'auto'` büyük modelde kullanılmaz: süreyi üçte bir kısaltıyor ama yazıyı bozuyor, aynı cümleyi defalarca yazıyor.
- Küçük model yapay seste "Naber"i "Nabeş" yazıyor. İpucuna "Naber Misola?" eklemek 20 kayıttan 4'ünü daha düzeltti ama alınmadı: `yanki`, gerçekten söylenmiş "Misola naber"i ipucunun tekrarı sanıp atabilir.
- Boş seste model ipucunu geri yazabiliyor. `yazi.ts` içindeki `yanki` yalnız ipucunun kendisini ya da tekrarını atar.
