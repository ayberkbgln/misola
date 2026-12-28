# Misola

[English below](#english)

Adını söyle, notunu söyle. Misola söylediğini yazıya çevirir ve uygun konunun altına koyar. Windows 10 ve 11 için bir deneme sürümü.

![Misola'nın ana ekranı. Solda bugünün notları, sağda gittikleri konular.](docs/ekran.png)

*Uygulamanın kendi ekranı, notlar örnek.*

"Misola, bahçeye ekle, damlama borusunu al" dersen "Damlama borusunu al" notu Bahçe konusuna gider. Konu söylemezsen Misola bir yer arar. Emin olamazsa notu Gelen Kutusu'nda bırakır, yanlış koyarsa Geri al'a basarsın.

## Bilmen gerekenler

- **Mikrofon:** Adını dinleme kapalı gelir. Açana kadar mikrofon ancak sen başlatınca açılır: `Ctrl+Alt+M`'ye basarak, saatin yanındaki simgenin menüsünden **Not al**'ı seçerek ya da ekranın altındaki şerit görünüyorsa ona tıklayarak. Anlaşılamayan nottaki **Tekrar söyle** ve Ayarlar'daki **Mikrofonu dene** de mikrofonu açar.
- **Sesin:** Bilgisayarında yazıya çevrilir, Misola internete bağlanmaz.
- **Ses kayıtları:** 30 gün sonra silinir. Toplamı 100 MB'ı geçerse en eskiler 30 günü beklemeden gider. Ayarlar'dan "Yazıya dönünce silinsin" seçebilirsin.
- **Anlaşılamayan sesler:** "Yazıya dönünce silinsin" seçili olsa bile silinmez, 30 gün ve 100 MB sınırı da bunlara uygulanmaz. Yazısı olmadığı için notun kendisi o sestir. Notu silersen ses 30 gün kadar daha durur, çünkü silmeyi geri alabilirsin.
- **Notların:** Belgeler içindeki `Misola Notları` klasöründe, her biri ayrı bir `.md` dosyası. Belgeler klasörün bulutla eşitleniyorsa notların da oraya gider.
- **Eşitleme:** Kapalı gelir. Açarsan notlar, seçtiğin bulut klasörüne şifreli yazılır.
- **Dil:** Türkçe, İngilizce, Almanca, İspanyolca ve Fransızca konuşabilirsin. Ekrandaki yazılar yalnız Türkçe.
- **Hız:** NVIDIA ekran kartı yoksa ya da kart doluysa yazı belirgin şekilde geç gelir.

## Dene

Hazır kurulum dosyası henüz burada değil, şimdilik kaynak koddan çalışıyor. 64 bit Python 3.10 ve yaklaşık 5 GB boş yer gerekir. **Code > Download ZIP** ile kodu indir, zip'ten çıkar, klasörü PowerShell'de aç ve sırayla çalıştır:

```powershell
py -3.10 -m venv ortam
ortam\Scripts\python -m pip install -r requirements.txt
ortam\Scripts\python indir.py
ortam\Scripts\python -m misola
```

`indir.py` modelleri indirir (2,1 GB) ve her dosyanın doğru dosya olduğunu denetler. Yarıda kalırsa yeniden çalıştır. İnternet yalnız bu kurulum için gerekir.

İlk denemen:

1. Ayarlar'da **Mikrofonu dene**'ye bas ve bir cümle söyle. Misola ne duyduğunu yazar, bu deneme nota dönüşmez.
2. `Ctrl+Alt+M`'ye bas, "Bahçeye ekle, damlama borusunu al" de ve sus. Kayıt kendi biter.
3. Adıyla çağırmak için sağ üstteki **"Misola" kapalı** düğmesine bas, sonra adını söyle.

## Kod nerede?

| Klasör | İçinde |
|---|---|
| `misola` | Uygulama: kayıt, notlar, konu bulma, eşitleme ve ekranlar |
| `ad-duyma` | "Misola" sözünü duyan küçük model |
| `motor` | Sesi yazıya çeviren bölüm |
| `anlam` | Notun konusunu bulan model |
| `paket` | Kurulum dosyasını üreten betik. Bu depodaki hâliyle henüz denenmedi |
| `testler` | Testler. Örnek: `ortam\Scripts\python -X utf8 testler\test_defter.py` |

Misola'yı tek başıma yapıyorum, kodunu yapay zekâyla yazıyorum.

## Sırada ne var?

Tam sürüm değil, eksikleri var. Telefon ve Mac sürümleri de gelecek, şimdilik yalnız Windows'ta çalışıyor.

## Sorun bildir ya da düzelt

Hata görürsen Issues bölümüne yaz. Kendin düzelttiysen pull request aç. Büyük bir değişiklikse önce Issues'ta anlat, boşuna uğraşma.

Issues bölümü herkese açık, o yüzden gerçek notunu yazma. Sorunu önce uydurma bir cümleyle tekrarla, örneğin "Bahçeye ekle, mavi kovayı al". Sonra o cümleyi, ne beklediğini ve ne olduğunu yaz. Uydurma cümleyle olmuyorsa gerçek notunu yazmadan yalnız ne olduğunu anlat. Ses kaydı, eşitleme anahtarı ve notlarının göründüğü ekran görüntüsü ekleme.

## Lisans

Misola'nın kodu açık kaynak, [MIT lisansıyla](LICENSE). Kullanabilir, değiştirebilir, paylaşabilir ve satabilirsin, yeter ki lisans yazısı içinde kalsın.

Modellerin, yazı tiplerinin ve kütüphanelerin kendi lisansları var, listesi [LISANSLAR.md](LISANSLAR.md) dosyasında. Birine dikkat et: `indir.py`'nin indirdiği iki openWakeWord ses dosyası ticari kullanıma kapalı.

---

## English

Say its name, then say your note. Misola writes it down and files it under the right topic. This is a trial version for Windows 10 and 11.

If you say "Misola, add to garden, buy the drip hose", the note "Buy the drip hose" goes under your Garden topic. If you don't name a topic, Misola looks for one. When it isn't sure, the note waits in the inbox, and you can undo a wrong guess.

The screenshot above is the real app with made-up notes. **The interface is only in Turkish for now**, but you can speak Turkish, English, German, Spanish or French. Pick your language in Settings (*Ayarlar*) under *Konuştuğun dil*.

### Good to know

- **Microphone:** Listening for its name is off by default. Until you turn it on, the microphone opens only when you start it: press `Ctrl+Alt+M`, choose *Not al* from the tray icon's menu, or click the strip at the bottom of the screen when it's showing. *Tekrar söyle* (say it again) on a note it couldn't understand and *Mikrofonu dene* (test the microphone) in Settings open it too.
- **Your voice:** Speech is turned into text on your computer, and Misola doesn't connect to the internet.
- **Recordings:** Deleted after 30 days. If they add up to more than 100 MB, the oldest ones go sooner. In Settings you can choose to delete each one as soon as it becomes text (*Yazıya dönünce silinsin*).
- **Speech it couldn't understand:** That recording stays even if you chose to delete right away, and the 30-day and 100 MB limits don't apply to it. There is no text, so the recording is the note. If you delete the note, the recording stays for about 30 more days so you can undo.
- **Your notes:** Each note is a separate `.md` file in `Misola Notları`, inside your Documents folder. If that folder syncs to a cloud service, your notes go there too.
- **Sync:** Off by default. If you turn it on, notes are written encrypted to a cloud folder you choose.
- **Speed:** Without an NVIDIA card, or when the card is busy, the text takes noticeably longer to appear.

### Try it

There's no installer here yet, so you run it from source. You need 64-bit Python 3.10 and about 5 GB of free space. Download the code with **Code > Download ZIP**, unzip it, open the folder in PowerShell and run:

```powershell
py -3.10 -m venv ortam
ortam\Scripts\python -m pip install -r requirements.txt
ortam\Scripts\python indir.py
ortam\Scripts\python -m misola
```

`indir.py` downloads the models (2.1 GB) and checks every file. If it stops halfway, run it again. You only need the internet for this setup.

Then try it:

1. Open *Ayarlar*, click *Mikrofonu dene* and say something. Misola shows what it heard and doesn't save it.
2. Press `Ctrl+Alt+M`, say a note and stop talking. Recording ends by itself.
3. To call it by name, click *"Misola" kapalı* at the top right, then say "Misola".

I build Misola on my own and write its code with AI.

### What's next

This isn't the full version and things are missing. Phone and Mac versions are coming. For now it only runs on Windows.

### Report a problem or fix it

If something breaks, open an issue. If you fixed it yourself, send a pull request. For a big change, open an issue first so you don't work for nothing.

Issues are public, so don't post a real note. First repeat the problem with a made-up sentence, such as "Add to garden, buy the blue bucket". Then write that sentence, what you expected and what happened. If it only happens with a real note, describe the problem without quoting the note. Don't attach recordings, your sync key or screenshots that show your notes.

### License

Misola's code is open source under the [MIT license](LICENSE). You can use, change, share and sell it as long as you keep the license text.

Models, fonts and libraries keep their own licenses, listed in [LISANSLAR.md](LISANSLAR.md). Watch out for one: the two openWakeWord audio models that `indir.py` downloads are not licensed for commercial use.
