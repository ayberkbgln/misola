# Misola gizlilik

[English below](#privacy)

Son değişiklik: 30 Aralık 2026. Windows, Mac, iPhone ve Android için geçerlidir. Bir şey yalnız birinde öyleyse yanında yazar.

**Misola'nın sunucusu yok. Sesin ve notların bize gelmez, kimseye satılmaz, reklamda kullanılmaz.** Misola hesabı yoktur. Misola kullanım bilgisi ya da hata raporu göndermez.

## Mikrofon

- Mikrofon ancak sen başlatınca açılır: bilgisayarda kısayola basınca, menüden, şeride tıklayınca, "Tekrar söyle" ya da "Mikrofonu dene" deyince, telefonda mikrofon düğmesine ya da Ayarlar'daki "Mikrofonu dene"ye basınca.
- Telefon arka plana geçince ya da kilitlenince kayıt biter.
- "“Misola” deyince başla" yalnız bilgisayarda vardır ve kapalı gelir. Açarsan mikrofon sürekli açık kalır. Duyulan ses bilgisayarında, bellekte işlenir. Kayıt ancak Misola adını duyduğunu sanınca başlar ve ondan önceki birkaç saniyeyi de içerebilir. Benzer bir söz de kaydı başlatabilir, o zaman şerit görünür ve notu silebilirsin.
- Kayıt sürerken bilgisayarda şerit, telefonda dinleme ekranı görünür.

## Kamera

Misola şimdi kamerayı kullanmaz ve iznini istemez. Eşitleme telefona geldiğinde yalnız öteki cihazının eşleme kodunu okutmak için açılacak. Görüntü saklanmayacak, gönderilmeyecek.

## Nerede ne durur

| Ne | Nerede | Ne zaman silinir |
|---|---|---|
| Bilgisayardaki notların | Windows'ta Belgeler içindeki, Mac'te ana klasöründeki `Misola Notları` klasörü, düz yazı dosyaları. Bir kopyası arama için programın veri klasöründe | Sen silince dosya hemen gider. Geri alabilmen için yazısı veri klasöründe 30 gün daha durur, sonra o da silinir. Program kaldırılınca notların kalır |
| Telefondaki notların | Uygulamanın kendi alanı. Telefonunun yedeği açıksa yedeğe de girer, sesler girmez | Sildiğin notun yazısı geri alabilmen için 30 gün daha durur. Uygulamayı silince hepsi gider, önce dışa aktar. Dışa aktarma yazıları alır, sesleri almaz |
| Ses kayıtların | Programın veri klasörü | 30 gün sonra ya da toplam 100 MB'ı geçince, günde bir yapılan temizlikte. "Yazıya dönünce silinsin" seçersen yeni kayıtlar yazıya dönünce hemen. Yazıya dönmeyen kayıt, sen notu silene kadar durur, sonra geri alabilmen için 30 gün daha. Son bir saatin kayıtları, işlenirken kapanan programın yarım kalan sesi ve not klasörüne ulaşılamazken duran kayıtlar bir sonraki uygun temizliğe kadar bekler. Telefonda temizlik uygulama açıkken ya da yeniden açılınca yapılır |
| Ayarlar, arama dizini ve teknik günlük. Günlükte hatanın yeri durur, notun durmaz | Programın veri klasörü | Microsoft Store sürümünde program kaldırılınca. Kurulum dosyasıyla kurduysan kaldırırken sorulur |

Microsoft Store sürümünün klasörü `Misola Notları (Store)` adını taşır. Kurulum dosyasıyla gelen Misola'yı da kurarsan ikisinin notları karışmaz.

Belgeler klasörün OneDrive gibi bir hizmetle eşitleniyorsa notların o hizmete de gider. Bunu Misola değil, o hizmet yapar.

**Microsoft Store sürümünü kaldırınca ses kayıtların da silinir.** Yazıya dönmemiş, yalnız sesten oluşan notların varsa önce onları dinle.

## İnternet

- Konuşman cihazında yazıya çevrilir ve konusu orada bulunur.
- Aşağıdaki eşitlemeyi açmazsan Microsoft Store ve Mac sürümü internete hiç bağlanmaz. Kurulum dosyasıyla gelen sürüm, konuşma modellerini kurulum sırasında Hugging Face ve GitHub'dan, NVIDIA kartın varsa kart kitaplığını PyPI'dan indirir. Telefon, konuşma modellerini ilk açılışta senin onayınla Hugging Face'ten indirir. Bu siteler her indirmede olduğu gibi IP adresini görür.
- "Paylaş" dersen seçtiğin notu cihazının paylaş penceresine veririz. Nereye gideceğini sen seçersin. Bunun için yazılan geçici kopya iki gün içinde silinir. Program kapalıysa ya da kopyayı başka bir program açık tutuyorsa, sonraki ilk fırsatta.

## Cihazların arasında eşitleme

Kapalı gelir. Şimdilik yalnız bilgisayarda, bulut klasörüyle yapılır. Google Drive yolu ve telefonda eşitleme daha açılmadı, açılınca aşağıdaki gibi çalışacak. İki yolda da ses kayıtları eşitlenmez:

- **Google Drive.** Google hesabınla sen bağlarsın. Misola yalnız Drive'ındaki kendi gizli klasörünü görebilir, öteki dosyalarını göremez. Adını ve e-posta adresini istemez. Google'ın verdiği giriş izni cihazında korunarak saklanır, bize gelmez.
- **Bulut klasörü** (bilgisayarda). Notlar seçtiğin klasöre yazılır, onu taşıyan hizmeti sen seçersin.

Notlar cihazından çıkmadan şifrelenir. Anahtar yalnız eşlediğin cihazlarda durur, Google'a ya da bize gitmez. Google paketlerin boyunu, saatini ve hangi cihazdan geldiğini gösteren rastgele adı görür, içini göremez. Kurtarma anahtarını kaybedersen ve bağlı cihazın kalmazsa Drive'daki kopyayı biz de açamayız.

Sildiğin not öteki cihazlarından da silinir. Şifreli eski hâli, eski paketler temizlenene kadar Drive'da kalabilir. Hepsini hemen silmek için Google Drive'ın ayarlarında "Uygulamaları yönet" bölümünden Misola'nın gizli uygulama verilerini sil.

Bağlantıyı kesmek yalnız o cihazı ayırır, notların cihazda kalır. Google'daki izni bütün cihazlar için kaldırmak istersen [Google hesabının bağlantılar sayfasından](https://myaccount.google.com/connections) kaldırabilirsin.

Misola'nın Google'dan aldığı bilgiyi kullanımı, Sınırlı Kullanım koşulları dahil [Google API Hizmetleri Kullanıcı Verileri Politikası'na](https://developers.google.com/terms/api-services-user-data-policy) uyar.

## Soru

Sorularını [GitHub'da](https://github.com/yulewiz/misola/issues) yazabilirsin. Orası herkese açık, not içeriğini oraya koyma.

---

# Privacy

Last changed: 30 December 2026. This applies to Windows, Mac, iPhone and Android. If something is true on only one of them, it says so.

**Misola has no server. Your voice and your notes never reach us, and they are not sold or used for ads.** There is no Misola account. Misola sends no usage data and no error reports.

## Microphone

- The microphone opens only when you start it: on a computer with the shortcut, from the menu, by clicking the strip, or with "Tekrar söyle" (say it again) and "Mikrofonu dene" (try the microphone); on a phone with the microphone button or "Test the microphone" in Settings.
- On a phone, recording ends when the app goes to the background or the phone locks.
- Listening for the name "Misola" exists only on computers and is off by default. If you turn it on, the microphone stays open. What it hears is processed in memory on your computer. Recording starts only when Misola thinks it heard its name, and it can include the few seconds before that. A similar word can also start it. The strip then appears and you can delete the note.
- While a recording is running, the strip is visible on a computer and the listening screen on a phone.

## Camera

Misola does not use the camera today and does not ask for it. When sync comes to phones, it will open only to scan the pairing code of your other device. No picture will be kept or sent.

## What is stored where

| What | Where | When it is deleted |
|---|---|---|
| Your notes on a computer | The `Misola Notları` folder, as plain text files: in Documents on Windows, in your home folder on a Mac. The app's data folder holds a copy for search | The file goes as soon as you delete the note. Its text stays in the data folder for 30 more days so you can undo, then it is deleted too. Your notes stay after uninstalling |
| Your notes on a phone | The app's own storage. If phone backup is on, notes are in it, recordings are not | The text of a deleted note stays 30 more days so you can undo. Everything goes when you delete the app, so export first. An export holds the text, not the recordings |
| Your recordings | The app's data folder | After 30 days, or once they pass 100 MB in total, in a cleanup that runs once a day. If you choose so in Settings, new recordings are deleted as soon as they are turned into text. A recording that could not be turned into text stays until you delete the note, and 30 more days so you can undo. Recordings from the last hour, unfinished audio left by a crash, and recordings kept while the notes folder cannot be reached wait for the next cleanup that can handle them. On a phone the cleanup runs when the app is open or opened again |
| Settings, search index and a technical log. The log holds where an error happened, not your notes | The app's data folder | On uninstall in the Microsoft Store version. The installer version asks you |

The folder of the Microsoft Store version is named `Misola Notları (Store)`. If you also have the installer version, the notes of the two do not get mixed up.

If your Documents folder is synced by a service such as OneDrive, your notes also go to that service. The service does this, not Misola.

**Uninstalling the Microsoft Store version also deletes your recordings.** If you have notes that exist only as sound, listen to them first.

## Internet

- Your speech is turned into text and sorted into topics on your device.
- If you do not turn on sync (below), the Microsoft Store and Mac versions never connect to the internet. The installer version downloads the speech models from Hugging Face and GitHub during setup, and a graphics card library from PyPI if you have an NVIDIA card. The phone app downloads the speech models from Hugging Face on first start, after you agree. Like with any download, these sites see your IP address.
- If you use "Paylaş" (share), the note goes to your device's share window. You choose where it goes. The temporary copy made for this is deleted within two days. If Misola was closed, or another program is holding the copy open, it is deleted at the next chance.

## Sync between your devices

Off by default. For now it works only on computers, through a cloud folder. Google Drive and sync on phones are not available yet. When they are, they will work as described below. Neither way syncs recordings:

- **Google Drive.** You connect it with your Google account. Misola can only see its own hidden folder in your Drive, not your other files. It does not ask for your name or email address. The sign-in permission Google gives is stored protected on your device and never reaches us.
- **A cloud folder** (on computers). Notes are written to the folder you pick, and you choose the service that carries it.

Notes are encrypted before they leave your device. The key stays on the devices you paired. It goes neither to Google nor to us. Google can see the size and time of the packets and a random name for the device they came from, not what is inside. If you lose the recovery key and have no connected device left, we cannot open the copy in Drive either.

A note you delete is also deleted on your other devices. Its old encrypted form can stay in Drive until old packets are cleaned up. To delete everything at once, open Google Drive settings, "Manage apps", and delete Misola's hidden app data.

Disconnecting separates only that device, and its notes stay on it. To remove the Google permission for all devices, use [your Google Account's connections page](https://myaccount.google.com/connections).

Misola's use of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.

## Questions

You can ask on [GitHub](https://github.com/yulewiz/misola/issues). It is public, so please do not post the content of your notes.
