# Misola

[English below](#english)

Adını söyle, notunu söyle. Misola söylediğini yazıya çevirir ve uygun konunun altına koyar. Windows'ta, Mac'te ve Android'de çalışır, iPhone uygulaması yolda.

![Misola'nın ana ekranı. Solda bugünün notları, sağda gittikleri konular.](docs/ekran.png)

*Uygulamanın kendi ekranı, notlar örnek.*

"Misola, bahçeye ekle, damlama borusunu al" dersen "Damlama borusunu al" notu Bahçe konusuna gider. Konu söylemezsen Misola bir yer arar. Emin olamazsa notu Gelen Kutusu'nda bırakır, yanlış koyarsa Geri al'a basarsın.

## İndir

| | |
|---|---|
| **Windows** (10 ve 11) | [Misola-Kurulum.exe](https://github.com/yulewiz/misola/releases/latest/download/Misola-Kurulum.exe) |
| **Mac** (macOS 15 ve sonrası, Apple işlemcili) | [Misola-mac.dmg](https://github.com/yulewiz/misola/releases/latest/download/Misola-mac.dmg) |
| **Android** (8.0 ve sonrası, 64 bit) | [Misola-android.apk](https://github.com/yulewiz/misola/releases/latest/download/Misola-android.apk), Google Play'e hazırlanıyor |
| **iPhone** | App Store'a hazırlanıyor |

Kurulum [aşağıda](#kur) anlatılıyor. Dosyaların SHA-256 değerleri [sürüm sayfasında](https://github.com/yulewiz/misola/releases/latest).

## Bilmen gerekenler

- **Mikrofon:** Adını dinleme kapalı gelir. Açana kadar mikrofon ancak sen başlatınca açılır: `Ctrl+Alt+M`'ye (Mac'te `Control+Option+M`) basarak, saatin yanındaki simgenin menüsünden **Not al**'ı seçerek ya da ekranın altındaki şerit görünüyorsa ona tıklayarak. Anlaşılamayan nottaki **Tekrar söyle** ve Ayarlar'daki **Mikrofonu dene** de mikrofonu açar.
- **Sesin:** Kendi cihazında yazıya çevrilir, hiçbir yere gönderilmez. Misola internete bağlanmaz, yalnız telefonda ilk açılışta modellerini indirir.
- **Ses kayıtları:** 30 gün sonra silinir. Toplamı 100 MB'ı geçerse en eskiler 30 günü beklemeden gider. Ayarlar'dan "Yazıya dönünce silinsin" seçebilirsin.
- **Anlaşılamayan sesler:** "Yazıya dönünce silinsin" seçili olsa bile silinmez, 30 gün ve 100 MB sınırı da bunlara uygulanmaz. Yazısı olmadığı için notun kendisi o sestir. Notu silersen ses 30 gün kadar daha durur, çünkü silmeyi geri alabilirsin.
- **Notların:** Belgeler içindeki, Mac'te ana klasöründeki `Misola Notları` klasöründe, her biri ayrı bir `.md` dosyası. Belgeler klasörün bulutla eşitleniyorsa notların da oraya gider.
- **Eşitleme:** Şimdilik yalnız bilgisayarda var, kapalı gelir. Açarsan notlar, seçtiğin bulut klasörüne şifreli yazılır.
- **Dil:** Türkçe, İngilizce, Almanca, İspanyolca ve Fransızca konuşabilirsin. Ekrandaki yazılar bilgisayarda yalnız Türkçe, telefonda beş dilde.
- **Hız ve doğruluk:** Mac sürümü küçük modelle gelir. Windows'ta NVIDIA ekran kartı yoksa ya da kart doluysa yazı belirgin şekilde geç gelir. Kart yoksa, bellek 16 GB'tan ya da işlemci 8 iş parçacığından azsa küçük model kullanılır, o daha çok yanlış yazar.

## Kur

### Windows

1. **[Misola-Kurulum.exe](https://github.com/yulewiz/misola/releases/latest/download/Misola-Kurulum.exe)** dosyasını indir ve aç.
2. **Kur**'a bas. Konuşma modelleri bu sırada iner, bilgisayarına göre 0,6 ile 2,6 GB arası. İnternet yalnız burada gerekir. Bağlantın koparsa kaldığı yerden sürer.
3. Bitince **Aç**'a bas.

Dosya henüz imzalı değil, Windows bu yüzden "Bilgisayarınızı korudu" diye uyarabilir. Dosyanın SHA-256 değeri [sürüm sayfasında](https://github.com/yulewiz/misola/releases/latest) yazıyor, indirdiğinle karşılaştırabilirsin. İçine sinmezse aşağıdaki gibi kaynak koddan çalıştır.

Yalnız senin hesabına kurulur, yönetici izni istemez. Güncellemek için yeni dosyayı eskisinin üstüne kur, modeller yeniden inmez. Kaldırmak için Windows Ayarlar'da Uygulamalar'dan Misola'yı seç, notların silinmez. Ses kayıtlarını da silmeyi seçersen yazıya dönmemiş ses notları da gider.

### Mac

1. **[Misola-mac.dmg](https://github.com/yulewiz/misola/releases/latest/download/Misola-mac.dmg)** dosyasını indir ve aç (567 MB).
2. Misola'yı yanındaki Applications klasörüne sürükle, sonra oradan aç.
3. İlk notunda Mac mikrofon izni sorar, izin ver.

Konuşma modeli dosyanın içinde, başka bir şey inmez. Program imzalı ve Apple'ın denetiminden geçti. Güncellemek için yenisini eskisinin üstüne sürükle. Kaldırmak için Misola'yı çöpe at, notların silinmez.

### Android

1. Telefonunda **[Misola-android.apk](https://github.com/yulewiz/misola/releases/latest/download/Misola-android.apk)** dosyasını indir ve aç (100 MB).
2. Telefon, tarayıcının uygulama yüklemesine izin verip vermediğini bir kez sorar, izin ver.
3. Misola'yı aç ve modelleri indir (309 MB, kablosuz ağ iyi olur). Sonra internet gerekmez.

Telefon sürümü çok yeni, şimdiye kadar yalnız sanal telefonda denendi. Bilmen gerekenler:

- Adını söyleyince açılmaz, mikrofon düğmesine basarsın.
- Küçük modelle çalışır, Windows'taki büyük modelden daha çok kelimeyi yanlış yazar.
- Notların telefonda kalır, bilgisayarına henüz geçmez.
- Uygulamayı silersen notların da silinir. Önce Ayarlar'dan **Bütün notları aktar**'a bas. Bu yalnız yazıları aktarır, yazıya dönmemiş notların sesini aktarmaz.

### Bilgisayarda ilk denemen

1. Ayarlar'da **Mikrofonu dene**'ye bas ve bir cümle söyle. Misola ne duyduğunu yazar, bu deneme nota dönüşmez.
2. `Ctrl+Alt+M`'ye (Mac'te `Control+Option+M`) bas, "Bahçeye ekle, damlama borusunu al" de ve sus. Kayıt kendi biter.
3. Adıyla çağırmak için sağ üstteki **"Misola" kapalı** düğmesine bas, sonra adını söyle.

### Kaynak koddan çalıştır

64 bit Python 3.10 ve yaklaşık 5 GB boş yer gerekir. **Code > Download ZIP** ile kodu indir, zip'ten çıkar, klasörü PowerShell'de aç ve sırayla çalıştır:

```powershell
py -3.10 -m venv ortam
ortam\Scripts\python -m pip install -r requirements.txt
ortam\Scripts\python indir.py
ortam\Scripts\python -m misola
```

`indir.py` modelleri indirir (2,1 GB) ve her dosyanın doğru dosya olduğunu denetler. Yarıda kalırsa yeniden çalıştır.

## Kod nerede?

| Klasör | İçinde |
|---|---|
| `misola` | Uygulama: kayıt, notlar, konu bulma, eşitleme ve ekranlar |
| `ad-duyma` | "Misola" sözünü duyan küçük model |
| `motor` | Sesi yazıya çeviren bölüm |
| `anlam` | Notun konusunu bulan model |
| `mobil` | iPhone ve Android uygulaması, tek kod. Kararlar: [MIMARI.md](mobil/MIMARI.md) |
| `paket` | Windows, Microsoft Store ve Mac paketlerini üreten betikler |
| `docs` | [Eşitlemenin nasıl çalıştığı](docs/esitleme.md) ve [gizlilik](docs/gizlilik.md) |
| `testler` | Testler. Örnek: `ortam\Scripts\python -X utf8 testler\test_defter.py` |

Misola'yı tek başıma yapıyorum, kodunu yapay zekâyla yazıyorum.

Kod, Claude ve GPT ile birlikte yazıldı.

## Sırada ne var?

Windows, Mac ve Android sürümü yayında. Sıradakilerin kodu burada, daha yayınlanmadılar:

- **iPhone:** Android'le aynı kod, `mobil` klasöründe. Sanal telefonda çalışıyor, gerçek telefonda daha denenmedi. App Store'a gönderilmedi.
- **Telefondan bilgisayara:** Telefonda söylediğin not bilgisayarında da görünecek. Notlar şifrelenip kendi Google Drive'ından geçecek. Gerçek bir Google hesabıyla daha denenmedi.
- **Microsoft Store:** Paketi üreten betik hazır, mağazaya daha gönderilmedi.

## Sorun bildir ya da düzelt

Hata görürsen Issues bölümüne yaz. Kendin düzelttiysen pull request aç. Büyük bir değişiklikse önce Issues'ta anlat, boşuna uğraşma.

Issues bölümü herkese açık, o yüzden gerçek notunu yazma. Sorunu önce uydurma bir cümleyle tekrarla, örneğin "Bahçeye ekle, mavi kovayı al". Sonra o cümleyi, ne beklediğini ve ne olduğunu yaz. Uydurma cümleyle olmuyorsa gerçek notunu yazmadan yalnız ne olduğunu anlat. Ses kaydı, eşitleme anahtarı ve notlarının göründüğü ekran görüntüsü ekleme.

## Lisans

Misola'nın kodu açık kaynak, [MIT lisansıyla](LICENSE). Kullanabilir, değiştirebilir, paylaşabilir ve satabilirsin, yeter ki lisans yazısı içinde kalsın.

Modellerin, yazı tiplerinin ve kütüphanelerin kendi lisansları var, listesi [LISANSLAR.md](LISANSLAR.md) dosyasında. Birine dikkat et: Windows kurulumunun ve `indir.py`'nin indirdiği, Mac sürümünün içinde gelen iki openWakeWord ses dosyası ticari kullanıma kapalı.

---

## English

Say its name, then say your note. Misola writes it down and files it under the right topic. It runs on Windows, Mac and Android, and the iPhone app is on its way.

| | |
|---|---|
| **Windows** (10 and 11) | [Misola-Kurulum.exe](https://github.com/yulewiz/misola/releases/latest/download/Misola-Kurulum.exe) |
| **Mac** (macOS 15 or newer, Apple silicon) | [Misola-mac.dmg](https://github.com/yulewiz/misola/releases/latest/download/Misola-mac.dmg) |
| **Android** (8.0 or newer, 64-bit) | [Misola-android.apk](https://github.com/yulewiz/misola/releases/latest/download/Misola-android.apk), on its way to Google Play |
| **iPhone** | on its way to the App Store |

Installing is explained [below](#install). The SHA-256 of each file is on the [release page](https://github.com/yulewiz/misola/releases/latest).

If you say "Misola, add to garden, buy the drip hose", the note "Buy the drip hose" goes under your Garden topic. If you don't name a topic, Misola looks for one. When it isn't sure, the note waits in the inbox, and you can undo a wrong guess.

The screenshot above is the real app with made-up notes. **On computers the interface is only in Turkish for now**, but you can speak Turkish, English, German, Spanish or French. The phone app has its screens in all five. On a computer, pick your language in Settings (*Ayarlar*) under *Konuştuğun dil*.

### Good to know

- **Microphone:** Listening for its name is off by default. Until you turn it on, the microphone opens only when you start it: press `Ctrl+Alt+M` (`Control+Option+M` on a Mac), choose *Not al* from the tray icon's menu, or click the strip at the bottom of the screen when it's showing. *Tekrar söyle* (say it again) on a note it couldn't understand and *Mikrofonu dene* (test the microphone) in Settings open it too.
- **Your voice:** Speech is turned into text on your own device and isn't sent anywhere. Misola doesn't connect to the internet, except on a phone, where it downloads its models the first time you open it.
- **Recordings:** Deleted after 30 days. If they add up to more than 100 MB, the oldest ones go sooner. In Settings you can choose to delete each one as soon as it becomes text (*Yazıya dönünce silinsin*).
- **Speech it couldn't understand:** That recording stays even if you chose to delete right away, and the 30-day and 100 MB limits don't apply to it. There is no text, so the recording is the note. If you delete the note, the recording stays for about 30 more days so you can undo.
- **Your notes:** Each note is a separate `.md` file in `Misola Notları`, inside your Documents folder (your home folder on a Mac). If that folder syncs to a cloud service, your notes go there too.
- **Sync:** Only on computers for now, and off by default. If you turn it on, notes are written encrypted to a cloud folder you choose.
- **Speed and accuracy:** The Mac version comes with the small model. On Windows, without an NVIDIA card, or when the card is busy, the text takes noticeably longer to appear. With no card and less than 16 GB of memory or fewer than 8 CPU threads, Misola uses the small model, which makes more mistakes.

### Install

**Windows**

1. Download **[Misola-Kurulum.exe](https://github.com/yulewiz/misola/releases/latest/download/Misola-Kurulum.exe)** and open it.
2. Click **Kur** (install). It downloads the speech models, between 0.6 and 2.6 GB depending on your computer. That's the only time you need the internet, and it picks up where it left off if your connection drops.
3. When it says *Hazır* (ready), click **Aç** (open).

The file isn't signed yet, so Windows may warn that it "protected your PC". Its SHA-256 is on the [release page](https://github.com/yulewiz/misola/releases/latest) if you want to check your download. If you'd rather not run it, use the source steps below.

It installs only for your account and doesn't ask for admin rights. To update, run the new file over the old version; the models aren't downloaded again. To remove it, open Apps in Windows Settings and choose Misola. Your notes stay. If you also choose to delete the recordings, voice notes that haven't been turned into text go with them.

**Mac**

1. Download **[Misola-mac.dmg](https://github.com/yulewiz/misola/releases/latest/download/Misola-mac.dmg)** (567 MB) and open it.
2. Drag Misola onto the Applications folder next to it, then open it from there.
3. Your Mac asks for the microphone at your first note. Allow it.

The speech model is inside the file, nothing else is downloaded. The app is signed and checked by Apple. To update, drag the new version over the old one. To remove it, move Misola to the Trash. Your notes stay.

**Android**

1. On your phone, download **[Misola-android.apk](https://github.com/yulewiz/misola/releases/latest/download/Misola-android.apk)** (100 MB) and open it.
2. Your phone asks once if your browser may install apps. Allow it.
3. Open Misola and download the models (309 MB, Wi-Fi is a good idea). After that it doesn't need the internet.

The phone version is very new and has only been tried on simulated phones so far. Good to know:

- It doesn't open when you say its name. You press the microphone button.
- It uses the small model, so it gets more words wrong than the large model on Windows.
- Your notes stay on the phone. They don't reach your computer yet.
- If you remove the app, your notes go with it. Export them from Settings first. That saves the text only, not the audio of notes that never became text.

**Then try it on your computer**

1. Open *Ayarlar*, click *Mikrofonu dene* and say something. Misola shows what it heard and doesn't save it.
2. Press `Ctrl+Alt+M` (`Control+Option+M` on a Mac), say a note and stop talking. Recording ends by itself.
3. To call it by name, click *"Misola" kapalı* at the top right, then say "Misola".

### Run from source

You need 64-bit Python 3.10 and about 5 GB of free space. Download the code with **Code > Download ZIP**, unzip it, open the folder in PowerShell and run:

```powershell
py -3.10 -m venv ortam
ortam\Scripts\python -m pip install -r requirements.txt
ortam\Scripts\python indir.py
ortam\Scripts\python -m misola
```

`indir.py` downloads the models (2.1 GB) and checks every file. If it stops halfway, run it again.

I build Misola on my own and write its code with AI.

The code was written together with Claude and GPT.

### What's next

The Windows, Mac and Android versions are out. The code for what's next is here, but it isn't released yet:

- **iPhone:** Same code as Android, in `mobil`. It works on a simulated phone but hasn't been tried on a real one, and it hasn't been submitted to the App Store.
- **Phone to computer:** Notes you say on your phone will show up on your computer too. They'll be encrypted and go through your own Google Drive. This hasn't been tried with a real Google account yet.
- **Microsoft Store:** The script that builds the package is ready, but nothing has been submitted.

### Report a problem or fix it

If something breaks, open an issue. If you fixed it yourself, send a pull request. For a big change, open an issue first so you don't work for nothing.

Issues are public, so don't post a real note. First repeat the problem with a made-up sentence, such as "Add to garden, buy the blue bucket". Then write that sentence, what you expected and what happened. If it only happens with a real note, describe the problem without quoting the note. Don't attach recordings, your sync key or screenshots that show your notes.

### License

Misola's code is open source under the [MIT license](LICENSE). You can use, change, share and sell it as long as you keep the license text.

Models, fonts and libraries keep their own licenses, listed in [LISANSLAR.md](LISANSLAR.md). Watch out for one: the two openWakeWord audio models that the Windows installer and `indir.py` download, and that come inside the Mac version, are not licensed for commercial use.
