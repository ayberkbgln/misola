# iPhone'da hızlı başlatma

Kestirme, Denetim Merkezi, kilit ekranı ve Eylem Düğmesi aynı işi yapar: Misola öne gelir, dinleme ekranı açılır, dinleme başlar.

## Nasıl çalışır

1. `NotAl` eylemi (App Intent) uygulamayı öne getirir ve isteği `MisolaKisayol` modülüne bırakır. Uygulama kapalıysa istek JavaScript'ten önce gelir, modülde bekler.
2. Kilit ekranındaki yuvarlak düğme `misola://dinle` adresini açar. `+native-intent.ts` onu da aynı isteğe çevirir.
3. `src/bag/istek.ts` isteği tutar, `karsilik` ne yapılacağını söyler:

| Durum | Ne olur |
|---|---|
| Veri daha okunuyor | Bekler |
| Kurulum bitmemiş | Kurulum ekranı kalır, eksik olan orada yazılı |
| Başka sayfa açık | Dinleme ekranı üstüne açılır. Açık kart ve paylaşım penceresi kapanır, yarım yazı durur |
| Dinliyor | Sürer, söz kesilmez |
| Sonuç ekranı açık kalmış | Yeni not başlar |

Mikrofon kapalıysa ya da model inmemişse dinleme ekranı bunu ve düğmesini gösterir.

## Dosyalar

| Yer | İçinde |
|---|---|
| `mobil/plugins/kisayol.js` | Xcode projesine uzantı hedefini, kaynakları ve sözleri ekler |
| `mobil/plugins/kisayol/Eylem.swift` | `NotAl`. İki hedefin de üyesi, yoksa denetim uygulamayı açamaz |
| `mobil/plugins/kisayol/Kestirme.swift` | Kestirmeler, Spotlight, Siri. Yalnız uygulama hedefinde |
| `mobil/plugins/kisayol/Uzanti.swift` | Denetim (iOS 18+) ve kilit ekranı düğmesi |
| `mobil/plugins/kisayol/soz.js` | Bu ekranların beş dildeki sözleri |
| `mobil/modules/misola-kisayol/` | İsteği tutan modül ve Apple'ın Kestirmeler düğmesi. Yalnız iPhone |
| `mobil/src/bag/istek.ts`, `hizli.ts` | İstek, kural, yerel tarafla bağ |
| `mobil/src/app/hizli.tsx`, `src/parca/HizliCizim.tsx` | Hızlı başlat sayfası ve çizimleri |

Hazır paket (`@bacons/apple-targets`) kullanılmadı: tek küçük uzantı için kendi eklentimiz yetiyor, kimlikler sabit olduğu için ikinci prebuild aynı projeyi yazıyor.

## Birleştirirken

- `ios/` yeniden üretilmeli: `npx expo prebuild --platform ios`, sonra `pod install`. Yeni npm paketi yok.
- Uzantının kimliği `app.misola.denetim`. Arşivde ikinci bir profil ister, `-allowProvisioningUpdates` kendisi açar.
- Sürüm ve derleme numarası yalnız `package.json` ve `app.config.js` (`ios.buildNumber`) üzerinden değişmeli. Uygulamayla uzantının numarası ayrı olursa App Store paketi geri çevirir.
- Android'in yerel koduna dokunulmadı, ama `+native-intent.ts`, `istek.ts`, `_layout.tsx` ve `dinle.tsx` ortak: Android'in kısayolu `misola:///dinle` açınca istek orada da bu kuraldan geçer. Android'de denenmedi.
- `modules/misola-kisayol/` Android'in kutucuğuyla ortak klasör olacak. `expo-module.config.json`: `"platforms": ["apple", "android"]`, `"apple"` bölümü kalır. Android tarafı `MisolaKisayol` adında bir Expo modülü tanımlamamalı: `HIZLI` o modülün varlığına bakar, Android'de iPhone sayfası açılırdı.
- `dinle.tsx`: Android tarafının `Linking.addEventListener('url', …)` bloğu ile buradaki `istek` etkisi aynı işi yapar. Yalnız `istek` kalmalı, ikisi birlikte aynı basışta dinlemeyi iki kez başlatabilir.
- `mikrofon.ts`: yeni kayıt, önceki mikrofonun kapanmasını bekler. "Mikrofonu dene" sürerken not istenirse deneme biter.
- Uygulamanın adı `InfoPlist.strings` içinde de yazılı. Apple'ın düğmesi adı yalnız oradan okuyor.
- `NotAl`a Siri AI'ın `@AppIntent(.tool)` işareti eklenmemeli: Apple'ın belgesine göre bir tane bile eklenince kestirme sözleri Siri'de çalışmaz.
- Siri sözleri `.xcstrings` değil dil dil `.strings`: yeni biçim en az iOS 17 istiyor, uygulama 16.4'ten başlıyor.

## Denendi, denenmedi

Simülatörde, iOS 27.0, Release derlemesi, 30 Aralık 2026:

- Kestirmeler'de "Not al" kendiliğinden duruyor ve uygulama kapalıyken de dinleme ekranını açıyor.
- Denetim Merkezi'ne eklendi, basınca açtı. Kilit ekranının alt düğmesine ve Ayarlar'da Eylem Düğmesi'ne atandı.
- Kilit ekranındaki yuvarlak düğme uygulama kapalıyken açtı.
- Kart açıkken, yazı yazarken, paylaşım penceresi açıkken, dinlerken, sonuç ekranındayken, kurulum bitmemişken ve mikrofon kapalıyken yukarıdaki kural gözle görüldü.
- Dinlerken gelen istek kaydı bölmedi: aynı ses dosyası büyümeye devam etti. Sonuç ekranındayken gelen istek tek yeni kayıt açtı.
- İstek tekrarlanmıyor: kestirmeyle ve `misola://dinle` ile kapalıyken açıldı, not yazıldı, uygulama öldürüldü, simgeden ikişer kez açıldı, 40'ar saniyede dinleme başlamadı. İstek yalnız bellekte durur.
- Kayıttan yazıya bütün yol geçti. Simülatöre gerçek ses gelmediği için söz, süren kaydın dosyasına yapay sesle eklendi.

Yalnız telefonda görülebilir:

- Eylem Düğmesi'ne ve kilitliyken alt düğmeye gerçekten basmak, Face ID ile açılış.
- Vokal Kestirmeleri. Simülatörde bu ayar yok. Hazır kestirme o listede çıkmayabilir, bu yüzden sayfa önce kestirmeyi elle ekletiyor.
- Siri'nin sözleri, Türkçesi dahil.
- iOS 27.3'te Kestirmeler'in "Uygulamalar" bölümünün boş geldiğini yazan geliştiriciler var (developer.apple.com/forums/thread/862717, Apple yanıtlamamış). Öyleyse "Misola kestirmeleri" düğmesi yalnız Kestirmeler'i açar. Sayfa bu yüzden Eylem Düğmesi için denetim yolunu anlatır. Denetimlerin 27.3'te etkilenip etkilenmediğini bilmiyoruz.
- Uygulama kapalıyken basıştan dinlemeye kadar geçen süre. Simülatör yük altındaydı, süresi bir şey söylemez.

## ONNX Runtime'ın ölçümü (ayrı commit)

ONNX Runtime 1.30, iPhone'da ilk ortam kurulunca `mobile.events.data.microsoft.com` adresine kullanım ölçümü gönderiyor. Kaynağına göre içinde aygıt kimliği (`identifierForVendor`), işlemci, sistem sürümü ve modelin adı ile özeti var. Ses ya da not yok.

- `modules/misola-onnx/ios/Olcum.m` bunu kapatır: ortamdan önce `ORT_DISABLE_TELEMETRY=1`, ardından kitaplığın kendi `DisableTelemetryEvents` çağrısı. Kaynağa göre değişken kuruluysa gönderen parça hiç oluşmaz.
- Simülatörde aynı yöntemle (bağlantılar ve CFNetwork kaydı): önce 100 saniyede 2 istek, sonra 100 saniyede 0. Soğuk açılıştan notun yazıya dönmesine kadar 200 saniyede de 0.
- `src/bag/olcum.test.ts`, ortamı kuran her yerin bundan sonra geldiğini denetler.
- **Android'de de gerekiyor, burada yapılmadı.** Aynı sürüm (1.30.0) kullanılıyor, `libonnxruntime.so` içinde aynı adres ve aynı değişken adı duruyor, pakette uygulamayla birlikte açılan `TelemetryInitializer` da var. `MisolaOnnxModule.kt` ortamı kurmadan önce `Os.setenv("ORT_DISABLE_TELEMETRY", "1", true)` gerekir, sonra ağda bakılmalı.
- 1.0.0 (1) bu ölçümü açık taşıyor.
