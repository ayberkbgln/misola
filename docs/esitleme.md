# Eşitleme sözleşmesi · 1

Amaç: telefonda kaydedilen not bilgisayarda, bilgisayardaki telefonda görünür. Sunucu yok. Notlar uçtan uca şifreli, taşıyıcı kullanıcının kendi Google Drive'ındaki gizli uygulama alanı (`drive.appdata`). Ses dosyası hiçbir zaman gönderilmez. Windows'taki klasör yolu ikinci seçenek olarak kalır.

## 1. Taşıyıcı: `Yer`
Mantıksal adlar: `kasa.json` · `<cihaz>/<no 8 hane>-<12 hex>.mis` · `es-<16 hex>.json`. Dosyalar değişmez.

Python (`misola/yer.py`):
```python
class Dosya(NamedTuple): kimlik: str; ad: str; boy: int; an: str      # an: oluşturma zamanı, ISO, sıralama için
class Yer:
    def liste(s) -> list[Dosya]: ...            # eksiksiz. Bir sayfa bile alınamazsa OSError
    def oku(s, d: Dosya, en: int) -> bytes: ... # en baytı aşarsa ValueError
    def yaz(s, ad: str, b: bytes) -> Dosya: ... # sağlaması tutmazsa OSError
    def sil(s, d: Dosya) -> None: ...           # yoksa sessiz
class KlasorYeri(Yer)                           # bugünkü `<klasör>/Misola Eşitleme` düzeni bayt bayt aynı kalır
```
TypeScript (`mobil/cekirdek/esit.ts`): `interface Yer { liste():Promise<Dosya[]>; oku(d:Dosya,en:number):Promise<Uint8Array>; yaz(ad:string,b:Uint8Array):Promise<Dosya>; sil(d:Dosya):Promise<void> }`, `Dosya={kimlik:string,ad:string,boy:number,an:string}`.

Hatalar iki dilde aynı anlamda: `Giris` (yeniden giriş gerek), `Dolu` (Drive'da yer yok), `Bekle(sn)` (kota ya da 5xx), geri kalanı `OSError` / `Error` (bağlantı yok).

Drive: `files.list?spaces=appDataFolder&pageSize=1000&fields=nextPageToken,files(id,name,size,md5Checksum,createdTime)`, yükleme `upload/drive/v3/files?uploadType=multipart` (gövde ≤ 5 MB), `parents:["appDataFolder"]`, dönen `md5Checksum` yereldekiyle karşılaştırılır. `files/<id>?alt=media`, `DELETE files/<id>`. 401: belirteç bir kez zorla yenilenir, yine 401 ise `Giris`. 403: `rateLimitExceeded|userRateLimitExceeded` → `Bekle`; `storageQuotaExceeded` → `Dolu`; ötekiler `Giris`. 429/5xx → `Retry-After` ya da 2, 4, 8… en çok 300 sn, rastgele payla. Her istek 20 sn'de biter. Yönlendirme izlenmez, yalnız `https://www.googleapis.com` ve `https://oauth2.googleapis.com`.

## 2. Paket: MIS1 aynen
`esit.py`deki zarf, HKDF, ek veri, JSON ve zlib değişmez. Yayındaki 1.0.0 ile uyum korunur. Drive'da parti sınırı 1 MiB açık veri ya da 200 not; tek not 4 MiB'a kadar tek başına gider. Açarken `eof` ve fazla veri de denetlenir.
Bir not iki kez gönderilirse zararı yok (`birles` tekrar uygulanabilir). Bu yüzden ayrı bir "gönderim günlüğü" tutulmaz: ad `esit` tablosuna yüklemeden önce yazılır, not `sira`dan ancak başarıdan sonra ve `(id,no)` eşitse çıkar.

## 3. Kasa
- Açarken `liste()`. Kasa yoksa: `kasa.json` yaz, yeniden listele, `(an, kimlik)` sırasında önümüzde başka kasa varsa kendininkini sil ve "kasa var" de. Kasa varsa eşleştirme gerekir. **Yerel bağlantı ancak kasa dosyası yerindeyken kurulur.**
- Bağlanılan kasa kimliği yerelde sabittir. Turda yalnız o kasaya bakılır. O kasa yoksa durum `kasa` olur, gönderim durur, kendiliğinden yeni kasa açılmaz.
- Birden çok kasa varsa ve bizimki `(an, kimlik)` sırasında ilk değilse durum `iki` olur (bilgi), eşitleme sürer.
- `katil(yer, ham)`: listedeki kasaları sırayla dener, `dene` değeri açılana bağlanır, hiçbiri açılmazsa `AnahtarYanlis`.
- Anahtar dosyası, dizin ve ayar ayrı yerlerde: `bilgi('kasa')` anahtardaki kasadan farklıysa bağlama işlemi açılışta tamamlanır.

## 4. Eşleştirme: karekod
Altı haneli karşılaştırma yok, X25519 yok. Ekrandan kameraya geçen kod zaten Drive'dan ayrı ve güvenli bir yol.
- **A · gösteren kasada, okuyan yeni.** Kod: `MISOLA:A:<kurtarma anahtarının 32 harfi, tiresiz>`. Okuyan `katil` yapar.
- **B · gösteren yeni, okuyan kasada.** Gösteren `sid` (8 bayt) ve `k` (32 bayt) üretir. Kod: `MISOLA:B:<base32(sid||k), 64 harf, dolgusuz>`. Okuyan `es-<sid hex>.json` yazar: `{"surum":1,"kasa":"<24 hex>","n":"<24 hex>","b":"<hex>"}`, `b = ChaCha20Poly1305(k, n, ham16, ek=utf8("misola eslesme|"+kasa))`. Gösteren ekran açıkken 2 sn'de bir listeler, dosyayı açar, `ham` ile `katil` yapar, dosyayı siler. 5 dakikada biter, yeni kod üretilir. Açılmayan dosya yok sayılır.
- Turda bir saatten eski `es-` dosyaları silinir.
- Kamera yoksa 32 harfli anahtar elle yazılır (bugünkü yol).
Python: `kod_a(ham)`, `KodB()` → `.yazi`, `.dene(yer)->ham|None`; `kod_oku(yazi)->('A',ham)|('B',sid,k)`; `cevapla(yer, kasa, ham, sid, k)`. TypeScript aynı adlar: `kodA`, `kodB`, `kodOku`, `cevapla`.
Karekod çizimi: `misola/karekod.py: matris(yazi)->list[list[bool]]`, `mobil/cekirdek/karekod.ts: matris(yazi):boolean[][]`. Alfanümerik kip, düzey M, sürüm 1-10, sekiz maskeden cezası en düşük olan. İki dil aynı matrisi üretir.

## 5. Tur
Tek tur çalışır, sürerken gelen istek bir tur daha demektir. **Ağ beklerken ne defter kilidi ne arayüzün beklediği bir kilit tutulur.** Kapatma ve hesap değiştirme her zaman hemen döner; süren tur bunu nesil sayısından anlar ve hiçbir şey yazmadan çıkar. Sıra: kasa → al → ver → topla. `_topla` kalır; eskiler klasörde 1, Drive'da 7 gün sonra ve tam kopya yeniden okunup açılınca silinir. Eksik liste ya da okunamayan paket varken silme olmaz.
Durumlar: `kapali yok giris dolu bekle anahtar kasa iki bozuk tamam`. Python bugünkü `kapalı` yazımını korur.
Ne zaman: yerel değişiklikten 1,5 sn sonra, uygulama öne gelince, elle; Drive'da boştayken `bekle` sn'de bir (uygulama belirler, 60 ya da 300). Telefonda arka plan görevi yok.

## 6. Aynı sonuç
`misola/defter.py: birles` ile `mobil/cekirdek/defter.ts: birles` 500 örneğin hepsinde aynı sonucu verir ve sonuç paketlerin geliş sırasına bağlı değildir. Biri değişirse öteki de değişir, örnekler `mobil/arac/referans.py birles` ile yeniden üretilir (`mobil/cekirdek/testler/referans/birles.json`).
- Yan yana yazılmış her yazı kendi sürümünü taşır (`dal` kaydında `L`), bilinen her silme de hangi yazıya kadar olduğunu (`K`). Silinmiş bir yazı silmeyi gören biri geri alınca yaşar; silmeyi görmeden değiştirilen yazı yaşamaya devam eder. Not tek satırla anlatılabiliyorsa `dal` kaydı yoktur.
- Not tek satırla anlatılamıyorsa `L` ve `K` paketle de gider (`dal: {L: [{metin, mv, mz, mc, yv}], K: [[yazı sürümü, yer sürümü]]}`), böylece alan cihaz aynı kararı verir. `ys: 1`: yazı yaşıyor ama yerin son sözü silmekti. İkisi de isteğe bağlıdır. Kasa değişince `dal` kayıtları atılır, eski kasada silinen yazılar yeni kasaya gitmez.
- Silmeyi görmeden daha sonra başka konuya taşınan not yaşar: emin olunamayan yerde not kaybolmasın.
- Yazısı gönderilmeyen silinmiş notta birden çok ayrı silme varsa yalnız `K` gider (`L` boş): tek silme sayılırsa birinin geri alınması boşa giderdi.
- Aynı yere yedekten dönen cihaz eski kimliğiyle yazmış olabilir. Aynı sayıyı taşıyan iki farklı yazıdan buradaki silinmişse öteki ayrı not olarak kalır.
- Yarışı kaybeden yazı, notun konusunda bir kopya olur. Kopya paketin ilk gelişinde açılır. Kopya silindikten sonra aynı söz yeniden yazılıp yine kaybederse yeni bir kopya açılır.
- Silinen notun yazısı 30 gün sonra "Silindi" olur, `tv` silinen yazının sürümünü taşır. Not başka kasadayken silindiyse (`esit_sade`) yazısı bu kasaya hiç gitmez. Yaşayan bir notun yazısı hiçbir sırada "Silindi" olamaz.
- Silinmiş notta yazı ve konu cihazdan cihaza farklı durabilir (biri temizlemiş, öteki temizlememiş). Ekranda ikisi de yoktur. Kopyanın konusu da çok nadir farklı kalabilir.

## 7. Bağlanırken
- **Anahtar önce cihaza, kasa sonra buluta yazılır.** Program arada kapanırsa anahtarı kimsede olmayan kasa kalmaz: denenen her anahtar aday listesinde durur, bir sonraki bağlanma önce onları dener.
- Eşleşme, anahtarın cihaza yazıldığı an başarılmıştır. Yanıt dosyasını silmek ondan sonradır, silinemezse sonucu değiştirmez.
- Aynı anda birkaç yol denenirse (kod gösterme, elle yazma, klasör) ilk bağlanan kazanır, geç kalan hiçbir şeyi değiştirmez.
- Saklı anahtarla kendiliğinden yalnız sırada ilk olan kasaya dönülür.
- Başka bir Google hesabına girilirse notlar oraya sessizce taşınmaz: durum `kasa`, kullanıcı bağlantıyı kesip yeniden bağlar.

## 8. Kasa değişince
- Eski kasadayken silinmiş notlar yeni kasaya gönderilmez (`esit_haric`). Yeni kasanın zaten bildiği silinmiş notlar yalnız "silindi" diye gider, yazıları gitmez (`esit_sade`).
- Dışlanan bir not sonradan bu kasadan gelirse dışlanmaktan çıkar, `esit_sade`ye geçer ve silindiği bildirilir. Başka kasadayken yazılan yazı bu kasada geri gelmez.
