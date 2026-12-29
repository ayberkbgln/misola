import type { Dil } from '../../cekirdek/temel.ts'

const tr = {
  gelenKutusu: 'Gelen Kutusu', notSoyle: 'Not söyle', ara: 'Notlarında ara', ayarlar: 'Ayarlar', geri: 'Geri', kapat: 'Kapat', tamam: 'Tamam',
  basSoyle: 'Düğmeye bas ve söyle', sayi: '{n} not', sayiTek: '1 not', bugun: 'Bugün', dun: 'Dün', baskaKonu: 'Başka konu seç', bekleyen: '{n} not yerini bekliyor',
  dinliyorum: 'Dinliyorum', ceviriyorum: 'Yazıya çeviriyorum', vazgec: 'Vazgeç', bitir: 'Notu bitir', degistir: 'Değiştir', duymadim: 'Bir şey duymadım', modelBekliyor: 'Kaydettim. Model inince yazıya çevireceğim',
  anlamadim: 'Anlayamadım', tekrar: 'Tekrar söyle', sil: 'Sil', at: 'Vazgeç', bosNot: 'Anlayamadım, sesi dinle', kisik: 'Sesin kısık geldi', gurultu: 'Ortam gürültülüydü', duydum: 'Şöyle duydum ama emin değilim', boyleYaz: 'Böyle yaz',
  eklendi: '{ad} konusuna eklendi', kutuda: 'Gelen Kutusu’nda', tasindi: '{ad} konusuna taşındı', silindi: 'Silindi', geriAl: 'Geri al', geriAlindi: 'Geri alındı', degismis: 'Not sonradan değişmiş, dokunmadım',
  yeniKonu: 'Yeni konu', konuAdi: 'Konunun adı', yeniAd: 'Yeni ad', adDegis: 'Adını değiştir', adOlmaz: 'Bu ad kullanılıyor ya da kullanılamaz, başka bir ad yaz', birlestir: 'Birleştir', hangi: '{ad} hangi konuya katılsın?', birlesti: '{ad}, {hedef} ile birleşti', aktar: 'Aktar', bosKonu: 'Burada not yok', bulunamadi: 'Bulunamadı',
  nedenBurada: 'Neden burada', soyledin: 'Konusunu sen söyledin', gecen: '{sozler} bu konunun notlarında geçiyor', benzer: 'Benzer notlar', hangisi: 'Hangisini söyledin?', eminDegil: 'Bu sözden emin değilim', hep: 'Hep “{b}” yazayım mı?', evet: 'Evet', hayir: 'Hayır',
  cakisma: 'Başka cihazda değişen hâli', sesYok: 'Bu kaydın sesi önceki cihazda kaldı', dinle: 'Sesi dinle', dur: 'Durdur', paylas: 'Paylaş', baskaYerde: 'Not başka yerde değişti, yazdığını ayrı nota kaydettim', kaydedemedim: 'Kaydedemedim, yazdığın hâlâ açık',
  dil: 'Dil', kelimeler: 'Kelimelerim', kelimeEkle: 'Kelime ekle', kelimeCikar: '{b} kelimesini çıkar', sesler: 'Ses kayıtları', gun30: '30 gün dursun', hemen: 'Yazıya dönünce silinsin', mikrofonDene: 'Mikrofonu dene', birSeySoyle: 'Bir şey söyle', miIyi: 'Sesin iyi geliyor', miKisik: 'Sesin kısık geliyor, telefonu yaklaştır', miGurultu: 'Ortam gürültülü', miYok: 'Ses gelmiyor',
  notlariAktar: 'Bütün notları aktar', modeller: 'Modeller', gizlilik: 'Gizlilik', lisanslar: 'Lisanslar', surum: 'Sürüm {s}',
  ilkBaslik: 'Söyle, yerini bulsun', mikrofonIzni: 'Mikrofona izin ver', izinKapali: 'Mikrofon kapalı', ayarlariAc: 'Telefonun ayarlarını aç', indir: 'İndir, {mb} MB', indiriliyor: 'İndiriliyor', birKez: 'Bir kez iner, sonra internetsiz çalışır', yeniden: 'Yarıda kaldı, sürdür', yerYok: 'Telefonda {mb} MB boş yer gerekiyor', basla: 'Başla',
  hata: 'Bir şey ters gitti', sesDurdu: 'Sesi sakladım, sonra yazıya çeviririm', yineDene: 'Yeniden dene', mikrofonMesgul: 'Mikrofonu başka uygulama kullanıyor', diskDolu: 'Telefonda yer kalmadı',
  cihazlarim: 'Cihazlarım', esitAnlat: 'Notların şifrelenip kendi Google Drive’ında durur, öbür cihazlarında da açılır. Sesler bu telefonda kalır', esitGidecek: 'Bu telefonda {n} var, onlar da gidecek', googleBaglan: 'Google ile bağlan', baglandi: 'Bağlandı, notların geliyor', baglanamadim: 'Google ile bağlanamadım', simdiEsitle: 'Şimdi eşitle', cihazEkle: 'Cihaz ekle', cihazEklendi: 'Cihaz eklendi', baglantiKes: 'Bağlantıyı kes', kesAnlat: 'Notların bu telefonda kalır',
  kodGoster: 'Notların zaten Drive’da. Bu kodu Misola açık olan telefonuna okut', eslemeKodu: 'Eşleme kodu', kodOkutPc: 'Bilgisayardaki kodu okut', kamerasiz: 'Kod okutamıyorsan anahtarı yaz', kurtarma: 'Kurtarma anahtarı', kurtarmaAnlat: 'Bütün cihazlarını kaybedersen notlarını yalnız bununla açabilirsin. Bir yere yaz', yeniCihazKodu: 'Yeni cihazda Google ile bağlan, çıkan kodu okut', pcKodu: 'Bilgisayarda Ayarlar’dan Cihaz ekle’yi aç', kameraKapali: 'Kamera kapalı', kodBaska: 'Bu kod Misola’nın değil', kodTutmadi: 'Bu kod tutmadı, yenisini dene',
  esitleniyor: 'Eşitleniyor', esitlendi: 'Eşitlendi, {an}', esitSirada: '{n} sırada', esitYok: 'Drive’a ulaşamıyorum', esitGiris: 'Google yeniden giriş istiyor', esitDolu: 'Google Drive’ında yer kalmadı', esitBekle: 'Drive biraz bekletiyor', esitAnahtar: 'Bu telefonun anahtarı okunamadı, bağlantıyı kesip yeniden bağlan', esitKasa: 'Bu Google hesabında notların yok. Bağlantıyı kesip yeniden bağlan', esitIki: 'Öbür cihazın ayrı eşitleniyor. Onda bağlantıyı kes, yeniden bağlan ve kodu okut', esitBozuk: 'Drive’daki bazı notlar okunamıyor',
}

export type Soz = keyof typeof tr
type Cumleler = Record<Soz, string>

const en: Cumleler = {
  gelenKutusu: 'Inbox', notSoyle: 'Speak a note', ara: 'Search your notes', ayarlar: 'Settings', geri: 'Back', kapat: 'Close', tamam: 'Done',
  basSoyle: 'Press the button and speak', sayi: '{n} notes', sayiTek: '1 note', bugun: 'Today', dun: 'Yesterday', baskaKonu: 'Choose another topic', bekleyen: '{n} notes waiting for a place',
  dinliyorum: 'Listening', ceviriyorum: 'Writing it down', vazgec: 'Cancel', bitir: 'Finish note', degistir: 'Change', duymadim: 'I didn’t hear anything', modelBekliyor: 'Saved. I’ll write it down once the model is here',
  anlamadim: 'I couldn’t make that out', tekrar: 'Say it again', sil: 'Delete', at: 'Cancel', bosNot: 'Couldn’t make this out, play the audio', kisik: 'Your voice was quiet', gurultu: 'It was noisy around you', duydum: 'This is what I heard, but I’m not sure', boyleYaz: 'Use this',
  eklendi: 'Added to {ad}', kutuda: 'In your Inbox', tasindi: 'Moved to {ad}', silindi: 'Deleted', geriAl: 'Undo', geriAlindi: 'Undone', degismis: 'The note has changed since, so I left it alone',
  yeniKonu: 'New topic', konuAdi: 'Topic name', yeniAd: 'New name', adDegis: 'Rename', adOlmaz: 'That name is taken or can’t be used, try another', birlestir: 'Merge', hangi: 'Merge {ad} into which topic?', birlesti: '{ad} merged into {hedef}', aktar: 'Export', bosKonu: 'No notes here', bulunamadi: 'Nothing found',
  nedenBurada: 'Why it’s here', soyledin: 'You named the topic', gecen: '{sozler} appears in this topic’s notes', benzer: 'Similar notes', hangisi: 'Which one did you say?', eminDegil: 'I’m not sure about this word', hep: 'Always write “{b}”?', evet: 'Yes', hayir: 'No',
  cakisma: 'Version changed on another device', sesYok: 'The audio stayed on your previous device', dinle: 'Play audio', dur: 'Stop', paylas: 'Share', baskaYerde: 'The note changed elsewhere, so I saved yours separately', kaydedemedim: 'Couldn’t save. What you wrote is still open',
  dil: 'Language', kelimeler: 'My words', kelimeEkle: 'Add a word', kelimeCikar: 'Remove {b}', sesler: 'Recordings', gun30: 'Keep for 30 days', hemen: 'Delete once written', mikrofonDene: 'Test the microphone', birSeySoyle: 'Say something', miIyi: 'You sound clear', miKisik: 'You sound quiet, bring the phone closer', miGurultu: 'It’s noisy around you', miYok: 'No sound is coming in',
  notlariAktar: 'Export all notes', modeller: 'Models', gizlilik: 'Privacy', lisanslar: 'Licenses', surum: 'Version {s}',
  ilkBaslik: 'Say it, it finds its place', mikrofonIzni: 'Allow the microphone', izinKapali: 'The microphone is off', ayarlariAc: 'Open phone settings', indir: 'Download, {mb} MB', indiriliyor: 'Downloading', birKez: 'One download, then it works offline', yeniden: 'Interrupted, continue', yerYok: '{mb} MB of free space needed', basla: 'Start',
  hata: 'Something went wrong', sesDurdu: 'I kept the audio and will write it down later', yineDene: 'Try again', mikrofonMesgul: 'Another app is using the microphone', diskDolu: 'Your phone is out of space',
  cihazlarim: 'My devices', esitAnlat: 'Your notes are encrypted, kept in your own Google Drive and open on your other devices. Audio stays on this phone', esitGidecek: 'This phone has {n}, which will be added too', googleBaglan: 'Connect with Google', baglandi: 'Connected, your notes are on their way', baglanamadim: 'Couldn’t connect with Google', simdiEsitle: 'Sync now', cihazEkle: 'Add a device', cihazEklendi: 'Device added', baglantiKes: 'Disconnect', kesAnlat: 'Your notes stay on this phone',
  kodGoster: 'Your notes are already in Drive. Scan this code with the phone that has Misola open', eslemeKodu: 'Pairing code', kodOkutPc: 'Scan the code on my computer', kamerasiz: 'Can’t scan? Type the key', kurtarma: 'Recovery key', kurtarmaAnlat: 'If you lose all your devices, only this opens your notes. Write it down somewhere', yeniCihazKodu: 'On the new device, connect with Google and scan the code it shows', pcKodu: 'On your computer, open Add a device in Settings', kameraKapali: 'The camera is off', kodBaska: 'This isn’t a Misola code', kodTutmadi: 'That code didn’t work, try a new one',
  esitleniyor: 'Syncing', esitlendi: 'Synced, {an}', esitSirada: 'Waiting to sync: {n}', esitYok: 'Can’t reach Drive', esitGiris: 'Google needs you to sign in again', esitDolu: 'Your Google Drive is full', esitBekle: 'Drive asked to wait a little', esitAnahtar: 'This phone’s key couldn’t be read. Disconnect and connect again', esitKasa: 'Your notes aren’t in this Google account. Disconnect and reconnect', esitIki: 'Your other device syncs separately. Disconnect it, connect again and scan the code', esitBozuk: 'Some notes in Drive can’t be read',
}

const de: Cumleler = {
  gelenKutusu: 'Eingang', notSoyle: 'Notiz sprechen', ara: 'Notizen durchsuchen', ayarlar: 'Einstellungen', geri: 'Zurück', kapat: 'Schließen', tamam: 'Fertig',
  basSoyle: 'Taste drücken und sprechen', sayi: '{n} Notizen', sayiTek: '1 Notiz', bugun: 'Heute', dun: 'Gestern', baskaKonu: 'Anderes Thema wählen', bekleyen: '{n} Notizen warten auf ihren Platz',
  dinliyorum: 'Ich höre zu', ceviriyorum: 'Ich schreibe es auf', vazgec: 'Abbrechen', bitir: 'Notiz beenden', degistir: 'Ändern', duymadim: 'Ich habe nichts gehört', modelBekliyor: 'Gespeichert. Ich schreibe es auf, sobald das Modell da ist',
  anlamadim: 'Das habe ich nicht verstanden', tekrar: 'Noch einmal', sil: 'Löschen', at: 'Abbrechen', bosNot: 'Nicht verstanden, Aufnahme anhören', kisik: 'Du warst sehr leise', gurultu: 'Es war laut um dich herum', duydum: 'Das habe ich gehört, bin aber nicht sicher', boyleYaz: 'So übernehmen',
  eklendi: 'Zu {ad} hinzugefügt', kutuda: 'Im Eingang', tasindi: 'Nach {ad} verschoben', silindi: 'Gelöscht', geriAl: 'Rückgängig', geriAlindi: 'Rückgängig gemacht', degismis: 'Die Notiz wurde inzwischen geändert, ich habe sie so gelassen',
  yeniKonu: 'Neues Thema', konuAdi: 'Name des Themas', yeniAd: 'Neuer Name', adDegis: 'Umbenennen', adOlmaz: 'Dieser Name ist vergeben oder nicht möglich, versuch einen anderen', birlestir: 'Zusammenführen', hangi: 'Mit welchem Thema soll {ad} zusammengeführt werden?', birlesti: '{ad} gehört jetzt zu {hedef}', aktar: 'Exportieren', bosKonu: 'Hier sind keine Notizen', bulunamadi: 'Nichts gefunden',
  nedenBurada: 'Warum hier', soyledin: 'Du hast das Thema genannt', gecen: '{sozler} kommt in den Notizen dieses Themas vor', benzer: 'Ähnliche Notizen', hangisi: 'Was hast du gesagt?', eminDegil: 'Bei diesem Wort bin ich nicht sicher', hep: 'Immer „{b}“ schreiben?', evet: 'Ja', hayir: 'Nein',
  cakisma: 'Auf einem anderen Gerät geänderte Fassung', sesYok: 'Die Aufnahme blieb auf deinem vorigen Gerät', dinle: 'Aufnahme anhören', dur: 'Stopp', paylas: 'Teilen', baskaYerde: 'Die Notiz wurde woanders geändert, deine Fassung liegt daneben', kaydedemedim: 'Speichern ging nicht. Dein Text ist noch offen',
  dil: 'Sprache', kelimeler: 'Meine Wörter', kelimeEkle: 'Wort hinzufügen', kelimeCikar: '{b} entfernen', sesler: 'Aufnahmen', gun30: '30 Tage behalten', hemen: 'Nach dem Aufschreiben löschen', mikrofonDene: 'Mikrofon testen', birSeySoyle: 'Sag etwas', miIyi: 'Du bist gut zu hören', miKisik: 'Du bist leise, halte das Telefon näher', miGurultu: 'Es ist laut um dich herum', miYok: 'Es kommt kein Ton an',
  notlariAktar: 'Alle Notizen exportieren', modeller: 'Modelle', gizlilik: 'Datenschutz', lisanslar: 'Lizenzen', surum: 'Version {s}',
  ilkBaslik: 'Sag es, es findet seinen Platz', mikrofonIzni: 'Mikrofon erlauben', izinKapali: 'Das Mikrofon ist aus', ayarlariAc: 'Telefoneinstellungen öffnen', indir: 'Laden, {mb} MB', indiriliyor: 'Wird geladen', birKez: 'Einmal laden, danach ohne Internet', yeniden: 'Unterbrochen, fortsetzen', yerYok: '{mb} MB freier Speicher nötig', basla: 'Los',
  hata: 'Etwas ist schiefgegangen', sesDurdu: 'Die Aufnahme ist da, ich schreibe sie später auf', yineDene: 'Noch einmal versuchen', mikrofonMesgul: 'Eine andere App nutzt das Mikrofon', diskDolu: 'Kein Speicherplatz mehr frei',
  cihazlarim: 'Meine Geräte', esitAnlat: 'Deine Notizen liegen verschlüsselt in deinem eigenen Google Drive und öffnen sich auch auf deinen anderen Geräten. Aufnahmen bleiben auf diesem Telefon', esitGidecek: 'Auf diesem Telefon: {n}. Sie kommen auch dazu', googleBaglan: 'Mit Google verbinden', baglandi: 'Verbunden, deine Notizen kommen', baglanamadim: 'Verbindung mit Google hat nicht geklappt', simdiEsitle: 'Jetzt abgleichen', cihazEkle: 'Gerät hinzufügen', cihazEklendi: 'Gerät hinzugefügt', baglantiKes: 'Verbindung trennen', kesAnlat: 'Deine Notizen bleiben auf diesem Telefon',
  kodGoster: 'Deine Notizen sind schon in Drive. Scanne diesen Code mit dem Telefon, auf dem Misola offen ist', eslemeKodu: 'Kopplungscode', kodOkutPc: 'Code am Computer scannen', kamerasiz: 'Scannen geht nicht? Schlüssel eintippen', kurtarma: 'Wiederherstellungsschlüssel', kurtarmaAnlat: 'Wenn du alle Geräte verlierst, öffnet nur er deine Notizen. Schreib ihn auf', yeniCihazKodu: 'Verbinde das neue Gerät mit Google und scanne den Code, der erscheint', pcKodu: 'Öffne am Computer in den Einstellungen Gerät hinzufügen', kameraKapali: 'Die Kamera ist aus', kodBaska: 'Das ist kein Misola-Code', kodTutmadi: 'Der Code hat nicht gepasst, versuch einen neuen',
  esitleniyor: 'Wird abgeglichen', esitlendi: 'Abgeglichen, {an}', esitSirada: 'Noch nicht abgeglichen: {n}', esitYok: 'Drive ist nicht erreichbar', esitGiris: 'Google möchte, dass du dich neu anmeldest', esitDolu: 'Dein Google Drive ist voll', esitBekle: 'Drive bittet um etwas Geduld', esitAnahtar: 'Der Schlüssel dieses Telefons war nicht lesbar. Trenne die Verbindung und verbinde neu', esitKasa: 'Deine Notizen sind nicht in diesem Google-Konto. Trenne die Verbindung und verbinde dich erneut', esitIki: 'Dein anderes Gerät gleicht getrennt ab. Trenne es, verbinde es neu und scanne den Code', esitBozuk: 'Einige Notizen in Drive sind nicht lesbar',
}

const es: Cumleler = {
  gelenKutusu: 'Entrada', notSoyle: 'Dictar una nota', ara: 'Buscar en tus notas', ayarlar: 'Ajustes', geri: 'Atrás', kapat: 'Cerrar', tamam: 'Listo',
  basSoyle: 'Pulsa el botón y habla', sayi: '{n} notas', sayiTek: '1 nota', bugun: 'Hoy', dun: 'Ayer', baskaKonu: 'Elegir otro tema', bekleyen: '{n} notas esperan su sitio',
  dinliyorum: 'Te escucho', ceviriyorum: 'Lo estoy escribiendo', vazgec: 'Cancelar', bitir: 'Terminar la nota', degistir: 'Cambiar', duymadim: 'No he oído nada', modelBekliyor: 'Guardado. Lo escribiré cuando llegue el modelo',
  anlamadim: 'No lo he entendido', tekrar: 'Repetir', sil: 'Eliminar', at: 'Cancelar', bosNot: 'No lo he entendido, escucha el audio', kisik: 'Tu voz llegó muy baja', gurultu: 'Había mucho ruido', duydum: 'Esto es lo que oí, pero no estoy seguro', boyleYaz: 'Usar esto',
  eklendi: 'Añadida a {ad}', kutuda: 'En la entrada', tasindi: 'Movida a {ad}', silindi: 'Eliminada', geriAl: 'Deshacer', geriAlindi: 'Deshecho', degismis: 'La nota ha cambiado después, no la he tocado',
  yeniKonu: 'Tema nuevo', konuAdi: 'Nombre del tema', yeniAd: 'Nombre nuevo', adDegis: 'Cambiar nombre', adOlmaz: 'Ese nombre ya existe o no se puede usar, prueba otro', birlestir: 'Unir', hangi: '¿A qué tema se une {ad}?', birlesti: '{ad} se ha unido a {hedef}', aktar: 'Exportar', bosKonu: 'Aquí no hay notas', bulunamadi: 'Sin resultados',
  nedenBurada: 'Por qué está aquí', soyledin: 'Tú dijiste el tema', gecen: '{sozler} aparece en las notas de este tema', benzer: 'Notas parecidas', hangisi: '¿Cuál dijiste?', eminDegil: 'No estoy seguro de esta palabra', hep: '¿Escribir siempre «{b}»?', evet: 'Sí', hayir: 'No',
  cakisma: 'Versión cambiada en otro dispositivo', sesYok: 'El audio se quedó en tu dispositivo anterior', dinle: 'Escuchar', dur: 'Parar', paylas: 'Compartir', baskaYerde: 'La nota cambió en otro sitio, he guardado la tuya aparte', kaydedemedim: 'No se pudo guardar. Tu texto sigue abierto',
  dil: 'Idioma', kelimeler: 'Mis palabras', kelimeEkle: 'Añadir palabra', kelimeCikar: 'Quitar {b}', sesler: 'Grabaciones', gun30: 'Guardar 30 días', hemen: 'Borrar al escribirlas', mikrofonDene: 'Probar el micrófono', birSeySoyle: 'Di algo', miIyi: 'Se te oye bien', miKisik: 'Se te oye bajo, acerca el teléfono', miGurultu: 'Hay mucho ruido', miYok: 'No llega sonido',
  notlariAktar: 'Exportar todas las notas', modeller: 'Modelos', gizlilik: 'Privacidad', lisanslar: 'Licencias', surum: 'Versión {s}',
  ilkBaslik: 'Dilo, y encuentra su sitio', mikrofonIzni: 'Permitir el micrófono', izinKapali: 'El micrófono está desactivado', ayarlariAc: 'Abrir los ajustes del teléfono', indir: 'Descargar, {mb} MB', indiriliyor: 'Descargando', birKez: 'Una descarga, luego funciona sin internet', yeniden: 'Interrumpido, continuar', yerYok: 'Hacen falta {mb} MB libres', basla: 'Empezar',
  hata: 'Algo ha salido mal', sesDurdu: 'He guardado el audio, lo escribiré después', yineDene: 'Volver a intentarlo', mikrofonMesgul: 'Otra app está usando el micrófono', diskDolu: 'No queda espacio en el teléfono',
  cihazlarim: 'Mis dispositivos', esitAnlat: 'Tus notas se guardan cifradas en tu propio Google Drive y se abren también en tus otros dispositivos. El audio se queda en este teléfono', esitGidecek: 'En este teléfono hay {n}, también se añadirán', googleBaglan: 'Conectar con Google', baglandi: 'Conectado, tus notas están llegando', baglanamadim: 'No he podido conectar con Google', simdiEsitle: 'Sincronizar ahora', cihazEkle: 'Añadir dispositivo', cihazEklendi: 'Dispositivo añadido', baglantiKes: 'Desconectar', kesAnlat: 'Tus notas se quedan en este teléfono',
  kodGoster: 'Tus notas ya están en Drive. Escanea este código con el teléfono que tiene Misola abierto', eslemeKodu: 'Código de enlace', kodOkutPc: 'Escanear el código del ordenador', kamerasiz: '¿No puedes escanear? Escribe la clave', kurtarma: 'Clave de recuperación', kurtarmaAnlat: 'Si pierdes todos tus dispositivos, solo esta clave abre tus notas. Apúntala', yeniCihazKodu: 'En el dispositivo nuevo, conecta con Google y escanea el código que aparece', pcKodu: 'En el ordenador, abre Añadir dispositivo en Ajustes', kameraKapali: 'La cámara está desactivada', kodBaska: 'Este código no es de Misola', kodTutmadi: 'Ese código no ha servido, prueba uno nuevo',
  esitleniyor: 'Sincronizando', esitlendi: 'Sincronizado, {an}', esitSirada: 'Sin sincronizar: {n}', esitYok: 'No llego a Drive', esitGiris: 'Google pide que vuelvas a entrar', esitDolu: 'Tu Google Drive está lleno', esitBekle: 'Drive pide esperar un poco', esitAnahtar: 'No se pudo leer la clave de este teléfono. Desconecta y vuelve a conectar', esitKasa: 'Tus notas no están en esta cuenta de Google. Desconecta y vuelve a conectar', esitIki: 'Tu otro dispositivo se sincroniza aparte. Desconéctalo, conéctalo otra vez y escanea el código', esitBozuk: 'Algunas notas de Drive no se pueden leer',
}

const fr: Cumleler = {
  gelenKutusu: 'Réception', notSoyle: 'Dicter une note', ara: 'Chercher dans tes notes', ayarlar: 'Réglages', geri: 'Retour', kapat: 'Fermer', tamam: 'Terminé',
  basSoyle: 'Appuie sur le bouton et parle', sayi: '{n} notes', sayiTek: '1 note', bugun: 'Aujourd’hui', dun: 'Hier', baskaKonu: 'Choisir un autre sujet', bekleyen: '{n} notes attendent leur place',
  dinliyorum: 'J’écoute', ceviriyorum: 'Je l’écris', vazgec: 'Annuler', bitir: 'Terminer la note', degistir: 'Changer', duymadim: 'Je n’ai rien entendu', modelBekliyor: 'Enregistré. Je l’écrirai quand le modèle sera là',
  anlamadim: 'Je n’ai pas compris', tekrar: 'Redire', sil: 'Supprimer', at: 'Annuler', bosNot: 'Pas compris, écoute l’audio', kisik: 'Ta voix était faible', gurultu: 'Il y avait du bruit autour', duydum: 'Voici ce que j’ai entendu, sans certitude', boyleYaz: 'Garder ceci',
  eklendi: 'Ajoutée à {ad}', kutuda: 'Dans la réception', tasindi: 'Déplacée vers {ad}', silindi: 'Supprimée', geriAl: 'Annuler', geriAlindi: 'Annulé', degismis: 'La note a changé depuis, je n’y ai pas touché',
  yeniKonu: 'Nouveau sujet', konuAdi: 'Nom du sujet', yeniAd: 'Nouveau nom', adDegis: 'Renommer', adOlmaz: 'Ce nom est pris ou impossible, essaies-en un autre', birlestir: 'Fusionner', hangi: 'Fusionner {ad} avec quel sujet ?', birlesti: '{ad} a rejoint {hedef}', aktar: 'Exporter', bosKonu: 'Aucune note ici', bulunamadi: 'Aucun résultat',
  nedenBurada: 'Pourquoi ici', soyledin: 'Tu as dit le sujet', gecen: '{sozler} apparaît dans les notes de ce sujet', benzer: 'Notes proches', hangisi: 'Lequel as-tu dit ?', eminDegil: 'Je ne suis pas sûr de ce mot', hep: 'Toujours écrire « {b} » ?', evet: 'Oui', hayir: 'Non',
  cakisma: 'Version modifiée sur un autre appareil', sesYok: 'L’audio est resté sur ton ancien appareil', dinle: 'Écouter', dur: 'Arrêter', paylas: 'Partager', baskaYerde: 'La note a changé ailleurs, la tienne est gardée à part', kaydedemedim: 'Échec de l’enregistrement. Ton texte est encore ouvert',
  dil: 'Langue', kelimeler: 'Mes mots', kelimeEkle: 'Ajouter un mot', kelimeCikar: 'Retirer {b}', sesler: 'Enregistrements', gun30: 'Garder 30 jours', hemen: 'Supprimer une fois écrits', mikrofonDene: 'Tester le micro', birSeySoyle: 'Dis quelque chose', miIyi: 'On t’entend bien', miKisik: 'On t’entend mal, rapproche le téléphone', miGurultu: 'Il y a du bruit autour', miYok: 'Aucun son ne vient',
  notlariAktar: 'Exporter toutes les notes', modeller: 'Modèles', gizlilik: 'Confidentialité', lisanslar: 'Licences', surum: 'Version {s}',
  ilkBaslik: 'Dis-le, ça trouve sa place', mikrofonIzni: 'Autoriser le micro', izinKapali: 'Le micro est désactivé', ayarlariAc: 'Ouvrir les réglages du téléphone', indir: 'Télécharger, {mb} Mo', indiriliyor: 'Téléchargement', birKez: 'Un téléchargement, puis ça marche hors ligne', yeniden: 'Interrompu, reprendre', yerYok: '{mb} Mo d’espace libre nécessaires', basla: 'Commencer',
  hata: 'Quelque chose s’est mal passé', sesDurdu: 'J’ai gardé l’audio, je l’écrirai plus tard', yineDene: 'Réessayer', mikrofonMesgul: 'Une autre app utilise le micro', diskDolu: 'Plus d’espace sur le téléphone',
  cihazlarim: 'Mes appareils', esitAnlat: 'Tes notes sont chiffrées dans ton propre Google Drive et s’ouvrent aussi sur tes autres appareils. L’audio reste sur ce téléphone', esitGidecek: 'Ce téléphone contient {n}, ce sera ajouté aussi', googleBaglan: 'Se connecter avec Google', baglandi: 'Connecté, tes notes arrivent', baglanamadim: 'Impossible de se connecter avec Google', simdiEsitle: 'Synchroniser maintenant', cihazEkle: 'Ajouter un appareil', cihazEklendi: 'Appareil ajouté', baglantiKes: 'Déconnecter', kesAnlat: 'Tes notes restent sur ce téléphone',
  kodGoster: 'Tes notes sont déjà dans Drive. Scanne ce code avec le téléphone où Misola est ouvert', eslemeKodu: 'Code d’association', kodOkutPc: 'Scanner le code de l’ordinateur', kamerasiz: 'Impossible de scanner ? Écris la clé', kurtarma: 'Clé de récupération', kurtarmaAnlat: 'Si tu perds tous tes appareils, elle seule ouvre tes notes. Note-la quelque part', yeniCihazKodu: 'Sur le nouvel appareil, connecte-toi avec Google et scanne le code affiché', pcKodu: 'Sur l’ordinateur, ouvre Ajouter un appareil dans les réglages', kameraKapali: 'La caméra est désactivée', kodBaska: 'Ce code n’est pas de Misola', kodTutmadi: 'Ce code n’a pas marché, essaies-en un nouveau',
  esitleniyor: 'Synchronisation', esitlendi: 'Synchronisé, {an}', esitSirada: 'En attente : {n}', esitYok: 'Drive est injoignable', esitGiris: 'Google demande de te reconnecter', esitDolu: 'Ton Google Drive est plein', esitBekle: 'Drive demande de patienter', esitAnahtar: 'La clé de ce téléphone est illisible. Déconnecte puis reconnecte', esitKasa: 'Tes notes ne sont pas sur ce compte Google. Déconnecte-toi puis reconnecte-toi', esitIki: 'Ton autre appareil se synchronise à part. Déconnecte-le, reconnecte-le et scanne le code', esitBozuk: 'Certaines notes de Drive sont illisibles',
}

export const DILLER: Record<Dil, Cumleler> = { tr, en, de, es, fr }
export const DIL_ADI: Record<Dil, string> = { tr: 'Türkçe', en: 'English', de: 'Deutsch', es: 'Español', fr: 'Français' }

const AY: Record<Dil, string> = {
  tr: 'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık',
  en: 'January February March April May June July August September October November December',
  de: 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember',
  es: 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre',
  fr: 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre',
}

export function cumle(d: Dil, k: Soz, p?: Record<string, string | number>): string {
  let y = DILLER[d][k]
  for (const a in p) y = y.split(`{${a}}`).join(String(p[a]))
  return y
}

/** Bahçe’ye, Yeni ev’e, Araba’ya. Ek yalnız Türkçede var. */
export function ek(ad: string): string {
  const s = [...ad.toLowerCase()].filter((c) => 'aıoueiöü'.includes(c)), son = ad.at(-1)!.toLowerCase()
  if (!s.length || !/[a-zçğıöşüâîû]/.test(son)) return `${ad} konusuna`
  return `${ad}’${'aıoueiöü'.includes(son) ? 'y' : ''}${'aıou'.includes(s.at(-1)!) ? 'a' : 'e'}`
}

/** Yerine göre "Bahçe’ye eklendi" ya da "Added to Garden". */
export function yerine(d: Dil, k: 'eklendi' | 'tasindi', ad: string): string {
  return d === 'tr' ? cumle(d, k).replace('{ad} konusuna', ek(ad)) : cumle(d, k, { ad })
}

export function gunAdi(d: Dil, tarih: string, bugun: string): string {
  const g = tarih.slice(0, 10), fark = Math.round((Date.parse(bugun.slice(0, 10)) - Date.parse(g)) / 864e5)
  if (fark === 0) return cumle(d, 'bugun')
  if (fark === 1) return cumle(d, 'dun')
  const [y, a, n] = g.split('-').map(Number) as [number, number, number], ay = AY[d].split(' ')[a - 1]!
  const yil = y === Number(bugun.slice(0, 4)) ? '' : ` ${y}`
  return d === 'en' ? `${ay} ${n}${yil ? ',' + yil : ''}` : d === 'de' ? `${n}. ${ay}${yil}` : d === 'es' ? `${n} de ${ay}${yil && ' de' + yil}` : `${n} ${ay}${yil}`
}

export function saatAdi(d: Dil, tarih: string): string {
  const s = tarih.slice(11, 16)
  return d === 'tr' ? s.replace(':', '.') : s
}

/** 0.04, İngilizcede 0:04 */
export const sureAdi = (d: Dil, sn: number) => `${Math.floor(sn / 60)}${d === 'tr' ? '.' : ':'}${String(Math.floor(sn % 60)).padStart(2, '0')}`

export const sayiAdi = (d: Dil, n: number) => (n === 1 ? cumle(d, 'sayiTek') : cumle(d, 'sayi', { n }))
