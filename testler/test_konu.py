import threading, time, unittest, uuid
import numpy as np
from ortak import GECICI
from misola.anlam import BOY, KLASOR, Anlam, oz
from misola.defter import Defter
from misola.hazir import SAY
from misola.konu import Yer, acik_soz, ozellik

K = ['Bahçe', 'Yeni ev', 'Kısa film', 'Ev', 'Garden', 'Araba']
class T(unittest.TestCase):
    def test_acik(s):
        for t, b in {
            'Bahçeye ekle, damlama borusunu 16’lık alayım': ('Bahçe', 'damlama borusunu 16’lık alayım'), 'Bahçe: fideleri al': ('Bahçe', 'fideleri al'), 'bunu yeni eve yaz: salonun boyası kırık beyaz': ('Yeni ev', 'salonun boyası kırık beyaz'),
            'Salonun boyası kırık beyaz olsun, bunu Yeni ev’e ekle.': ('Yeni ev', 'Salonun boyası kırık beyaz olsun'), 'Filmin son sahnesi yağmurda geçsin. Bunu kısa filme not et': ('Kısa film', 'Filmin son sahnesi yağmurda geçsin'),
            'Add to garden: buy tomato seeds': ('Garden', 'buy tomato seeds'), 'Buy tomato seeds, add this to garden.': ('Garden', 'Buy tomato seeds'), 'Araba, lastiğe baktır': ('Araba', 'lastiğe baktır'),
            'Bahçeyi ekle, Damlama hortumu al': ('Bahçe', 'Damlama hortumu al'), 'Arabayı ekle. Sileceği değiştir': ('Araba', 'Sileceği değiştir'), 'Yeni evi ekle: perde ölçüsü 240': ('Yeni ev', 'perde ölçüsü 240'), 'Bahçeyi ekle, havuzu çıkar, bunu eve yaz': ('Ev', 'Bahçeyi ekle, havuzu çıkar')}.items(): s.assertEqual(acik_soz(t, K), b, t)
        for t in ('Bahçeye gidince fideleri ekle', 'Eve ekmek al', 'Araba lastiğine baktır', 'Yeni eve taşınınca yazacağım çok şey var', 'Ev, araba, kredi derken yoruldum', 'Bahçe',
                  'Ev yazın çok sıcak oluyor', 'Ev yaz gelmeden boyansın', 'Eve yaz gelmeden klima al', 'Ev eklentisi için ustayı ara', 'Araba yaz lastiğine geçsin', 'Arabaya koy şemsiyeyi, ıslanmasın', 'Araba, bahçe, kredi derken yoruldum', 'Araba, yeni ev, kredi derken yoruldum',
                  'Şemsiye ıslak, onu arabaya koy', 'Add garden hose to the list', 'Save garden waste for compost', 'Put garden gloves away', 'Bahçeye eklenecek fideleri say', 'Bahçe eklemeyi unutma', 'Add to gardening budget',
                  'Bahçeyi ekle listeye', 'Bahçeyi ekledim, sıra evde', 'Bahçeyi sula, sonra arabayı yıka', 'Evi ekle'): s.assertIsNone(acik_soz(t, K), t)
        for t, b in {'Eve ekle: ampul al': ('Ev', 'ampul al'), 'Arabaya yaz: yağ değişecek': ('Araba', 'yağ değişecek'), 'Bahçe konusuna yaz fideleri al': ('Bahçe', 'fideleri al'), 'Bahçe listesine koy hortum ve çapa': ('Bahçe', 'hortum ve çapa'), 'Yeni ev notlarına ekle, perde ölçüsü 240': ('Yeni ev', 'perde ölçüsü 240'),
                     'Arabaya ekler misin, sileceği değiştir': ('Araba', 'sileceği değiştir'), 'Lastiği değiştir, bunu arabaya yaz': ('Araba', 'Lastiği değiştir'), 'Bahçeye kaydet damlama hortumu 20 metre': ('Bahçe', 'damlama hortumu 20 metre'), 'Garden hinzufügen: Tomaten kaufen': ('Garden', 'Tomaten kaufen')}.items(): s.assertEqual(acik_soz(t, K), b, t)
    def test_akis(s):
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); Y = Yer(d)
        s.assertIsNone(Y.bul('Damlama borusunu temizle')['konu']); d.konu_ac('Bahçe'); d.konu_ac('Yeni ev')
        s.assertEqual(Y.bul('Bahçe: süt al')['konu'], 'Bahçe')
        for m in ('Damlama borusunu kontrol et', 'Damlama hortumunu uzat', 'Domates fidelerini dik'): d.ekle(m, 'Bahçe')
        for m in ('Salonun boyasını seç', 'Salon perdesini ölç', 'Mutfak dolabını sor'): d.ekle(m, 'Yeni ev')
        r = Y.bul('Damlama borusunu 16’lık alayım'); s.assertEqual((r['konu'], r['neden']['sozler']), ('Bahçe', ['damlama', 'borusunu'])); s.assertEqual({q: Y.bul('Yarın hava nasıl olacak')[q] for q in ('konu', 'oner')}, dict(konu=None, oner=[])); s.assertEqual(Y.bul('Perdeyi yıka')['oner'], ['Yeni ev'])      # kanıt yoksa öneri de yok
        i = d.ekle('Salon boyası için damlama değil fırça', 'Yeni ev'); s.assertGreaterEqual(len(Y.yakin(i)), 1); s.assertNotIn(i, Y.yakin(i))
        d.tasi(d.ekle('Kapı kolunu değiştir'), 'Yeni ev'); s.assertEqual(Y.bul('Kapı koluna bak')['konu'], 'Yeni ev'); d.kapat()
    def test_model(s):
        """Modelin kendisi: aynı anlam, başka dilde ve başka kelimelerle de yakın çıkmalı. Konu bulmadaki başarıyı sinav_konu.py ölçer."""
        A = Anlam(GECICI)
        if not A.var: s.skipTest('model yok')
        v = A.yon(['how much protein should a female eat', 'the average requirement of protein for women is 46 grams per day', 'the film needs a rain scene', 'movie shot in bad weather', 'Yağmurlu bir film sahnesi']); s.assertTrue(np.allclose((v * v).sum(1), 1, atol=1e-5)); q = v @ v.T
        s.assertGreater(q[0, 1], q[0, 2:].max() + .05); s.assertGreater(q[2, 3], q[2, :2].max() + .05); s.assertGreater(q[2, 4], q[2, :2].max() + .05)
    def test_anlam(s):
        """Ortak kelime olmayınca öneri anlamdan gelir, yerleştirme yapılmaz. Yönler sahte ve sabit, sonuç modele bağlı değil."""
        yon = {'domates': 0, 'fide': 0, 'sebze': 0, 'bahçe': 0, 'lastik': 1, 'motor': 1, 'fren': 1, 'araba': 1, 'sahne': 2, 'oyuncu': 2, 'kamera': 2, 'film': 2}; say = []
        def sahte(L):
            say.extend(L); v = np.full((len(L), BOY), .3, np.float32)
            for i, m in enumerate(L):
                for w, k in yon.items():
                    if w in m.lower(): v[i, k] += 9
            return v / np.linalg.norm(v, axis=1, keepdims=True)
        def anlam(): A = Anlam(y / 'v'); A.var, A.yon = True, sahte; return A
        def bekle(f):
            t = time.monotonic()
            while not f() and time.monotonic() - t < 10: time.sleep(.01)
            s.assertTrue(f())
        def hazir(H):                                                                          # sahte günlük konular: ilk üç yön
            H.sira, H.orta, H.b, H.K, H.W = ['bahce', 'araba', 'kultur', 'yok'], np.full(BOY, .02), np.array([0, 0, 0, 1.]), np.zeros((SAY, 4)), np.zeros((BOY, 4)); H.W[[0, 1, 2], [0, 1, 2]] = 6; H.ad = {}
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = anlam(); Y = Yer(d, A); hazir(Y.hazir); Y.acma = lambda: Y.hazir.sira      # hiçbiri günlük konu sayılmaz, hepsi kullanıcının
        for k, L in {'Bahçe': ('Domatesleri dik', 'Fideleri böl'), 'Araba': ('Lastikleri değiştir', 'Motor yağına bak'), 'Kısa film': ('Son sahne yağmurda', 'Oyuncularla prova')}.items(): [d.ekle(m, k) for m in L]
        sil = d.ekle('Sonra silinecek', 'Araba'); A.basla(Y.yazilar); d.dinleyen.append(lambda o: A.uyan.set()); bekle(lambda: len(A.y) == 10)
        for m, k in {'Sebzelere su ver': 'Bahçe', 'Fren sesi var': 'Araba', 'Kamera kirala': 'Kısa film'}.items(): r = Y.bul(m); s.assertEqual((r['konu'], r['oner'][:1]), (None, [k]), m)
        d.ekle('Domates suyunu ayarla', 'Bahçe'); bekle(lambda: len(A.y) == 11); s.assertEqual(Y.bul('Domatesleri sula')['konu'], 'Bahçe'); r = Y.bul('Domatesleri sularken lastik fren motor'); s.assertEqual(r['konu'], None)      # kelime ile anlam uyuşmuyor
        s.assertNotIn('Bahçe', Y.oner('Sebzelere su ver', haric=['Bahçe'])); d.sil(sil); A.dur(); say.clear()
        B = anlam(); B.basla(Y.yazilar); bekle(lambda: len(B.y) == 10); B.dur(); s.assertEqual(say, [])                        # yönler diskten gelir, silinenin yönü atılır
        (y / 'v' / 'anlam.db').write_bytes(b'bozuk dosya' * 99); C = anlam(); C.basla(Y.yazilar); bekle(lambda: len(C.y) == 10); C.dur(); d.kapat()
    def test_ekran_beklemez(s):
        """Model yüklenirken ekranın sorusu beklemeden, kelimelerle cevaplanır."""
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = Anlam(y / 'v'); A.var = True; A.yon = lambda L: (time.sleep(1), np.ones((len(L), BOY), np.float32))[1]; Y = Yer(d, A); d.ekle('Damlama borusunu al', 'Bahçe')
        ip = threading.Thread(target=Y.bul, args=('uzun iş',)); ip.start(); time.sleep(.2); t = time.monotonic(); r = Y.bul('Damlama borusu', bekle=False); s.assertLess(time.monotonic() - t, .2); s.assertEqual(r['konu'], 'Bahçe'); ip.join(); d.kapat()
    def test_model_yoksa(s):
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = Anlam(y / 'v', y / 'yok'); Y = Yer(d, A); A.basla(Y.yazilar)
        for m in ('Damlama borusunu kontrol et', 'Damlama hortumunu uzat'): d.ekle(m, 'Bahçe')
        s.assertEqual(Y.bul('Damlama borusunu al')['konu'], 'Bahçe'); A.dur(); (y / 'yok').mkdir(); [(y / 'yok' / a).write_bytes(b'x') for a in ('model_int8.onnx', 'tokenizer.json')]; A = Anlam(y / 'v', y / 'yok')
        import io, contextlib
        with contextlib.redirect_stderr(io.StringIO()): s.assertEqual(Yer(d, A).bul('Damlama borusunu al')['konu'], 'Bahçe')
        s.assertFalse(A.var); d.kapat()
    def test_her_yerde_gecen_isler(s):
        s.assertEqual(ozellik('Arabanın camını değiştireceğim'), ['arab', 'cami']); s.assertEqual(ozellik('elma alıcam sütü almayı unutma bakmalıyım'), ['elma', 'sutu'])
        for w in ('yapı', 'olta', 'bitki', 'sorun', 'yazar', 'bulut', 'gelir', 'altın', 'kaldırım', 'sulayacağım', 'budayacağım', 'atkı', 'görümce', 'elma', 'Almanya', 'bakım', 'yazılım', 'koyun', 'gelin'): s.assertEqual(len(ozellik(w)), 1, w)
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); Y = Yer(d)
        for m in ('Arabanın camını değiştireceğim', 'Arabanın egzozunu değiştireceğim', 'Arabaya ayna alacağım', 'Arabaya yağ alacağım'): d.ekle(m, 'Araba')
        s.assertEqual(Y.bul('Evin kapısını değiştireceğim')['konu'], None); s.assertEqual(Y.bul('Marketten çay alacağım')['konu'], None); r = Y.bul('Arabanın yağını değiştireceğim'); s.assertEqual((r['konu'], r['oner']), (None, ['Araba'])); s.assertEqual(Y.bul('Arabanın camını sil')['konu'], 'Araba'); d.kapat()      # anlam modeli yokken tek ortak kelime yetmez
    def test_hazir_konular(s):
        """Hiç konu yokken bile günlük notlara konu önerilir; konu açılınca bekleyenler ve sonrakiler oraya gider."""
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = Anlam(y / 'v'); Y = Yer(d, A)
        if not A.var: d.kapat(); s.skipTest('model yok')
        Y.acma = lambda: Y.hazir.sira                                                                                     # hepsi kapalı: yalnız önerir
        for m, k in {'Marketten çay alacağım': 'Alışveriş', 'Arabanın camını değiştireceğim': 'Araba', 'Dişçiye randevu al': 'Sağlık', 'Kedinin maması bitti': 'Evcil hayvan'}.items(): r = Y.bul(m); s.assertEqual((r['konu'], r['oner'][0]), (None, k), m)
        s.assertEqual(Y.bul('Yarın hava güzel olacak gibi')['oner'], []); s.assertEqual(d.konular(), [])
        i = [d.ekle(m) for m in ('Arabanın camını değiştireceğim', 'Arabaya yeni silecek alacağım', 'Marketten çay alacağım')]; A.y = {oz(m): v for m, v in zip(Y.yazilar(), A.yon(Y.yazilar()))}
        d.tasi(i[0], 'Araba'); A.surum += 1; s.assertEqual(Y.bekleyen('Araba'), [i[1]]); r = Y.bul('Motor yağı değişecek, lastiklere de baktır'); s.assertEqual(r['konu'], 'Araba'); s.assertEqual(Y.bul('Gökyüzü bu akşam çok güzeldi')['oner'], []); s.assertEqual(Y.bul('Yarın marketten buğday alıyorum')['oner'][0], 'Alışveriş')
        s.assertEqual(Y.bul('Alışverişe ekle, süt ve ekmek')['konu'], 'Alışveriş'); s.assertEqual(Y.bul('Okul, spor, alışveriş derken yoruldum')['konu'], None); Y.dil = lambda: 'en'; s.assertEqual(Y.bul('Buy milk and eggs from the store')['oner'][0], 'Shopping'); d.kapat()
    def test_ilgisiz_konu_onerilmez(s):
        """Açık tek konu var diye her nota o önerilmez; ortak kelimesi tesadüf olan not oraya konmaz."""
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = Anlam(y / 'v'); Y = Yer(d, A)
        if not A.var: d.kapat(); s.skipTest('model yok')
        def ogren(): L = [m for m in Y.yazilar() if oz(m) not in A.y]; A.y |= {oz(m): v for m, v in zip(L, A.yon(L))}; A.surum += 1
        for m in ('Arabanın camını değiştireceğim', 'Arabaya yeni silecek alacağım', 'Arabanın kapısı ses yapıyor'): d.ekle(m, 'Araba')
        ogren(); fikir = 'Aklıma yeni bir uygulama fikri geldi, insanlar evdeki ilaçları takip edecek'; Y.acma = lambda: ['fikir']; s.assertEqual({q: Y.bul(fikir)[q] for q in ('konu', 'oner')}, dict(konu=None, oner=['Fikirler']))
        for m in ('Sunumu cuma gününe yetiştir', 'Yarın erken kalkmam lazım', 'Küçük bir kahve arabası kurup sahilde satış yapmayı düşünüyorum', 'Bugün gerçekten çok yoruldum'): r = Y.bul(m); s.assertIsNone(r['konu'], m); s.assertNotIn('Araba', r['oner'][:1] if 'kahve' not in m else [], m)
        s.assertEqual(Y.oner(fikir, haric=['Fikirler']), []); d.konu_ac('Projeler'); ogren(); s.assertEqual(Y.bul(fikir)['konu'], 'Projeler')          # aynı konu, kullanıcının verdiği adla
        d.konu_ac('Film'); d.konu_ac('Kitap'); ogren(); r = Y.bul('Kütüphaneden aldığım romanı bu hafta bitirmem lazım'); s.assertIsNone(r['konu']); s.assertNotIn('Film ve kitap', r['oner']); d.kapat()
    def test_kendisi_acar(s):
        """Çok emin olduğu notta günlük konuyu Misola açar. Emin değilse, kullanıcı o konuyu kapattıysa, konuların çoğunu kendisi adlandırdıysa ya da not onlardan birine de benziyorsa açmaz, önerir."""
        y = GECICI / uuid.uuid4().hex[:8]; d = Defter(y / 'n', y / 'v', 'a'); A = Anlam(y / 'v'); Y = Yer(d, A); bak = lambda m: (lambda r: (r['konu'], r['oner']))(Y.bul(m))
        if not A.var: d.kapat(); s.skipTest('model yok')
        def ogren(): L = [m for m in Y.yazilar() if oz(m) not in A.y]; A.y |= {oz(m): v for m, v in zip(L, A.yon(L))}; A.surum += 1
        for m, k in {'Arabanın silecekleri değişecek': 'Araba', 'Marketten süt alacağım': 'Alışveriş', 'Aklıma yeni bir ürün fikri geldi, bir takvim yapacağım': 'Fikirler', 'Yarın dişçiye randevu alacağım': 'Sağlık'}.items(): s.assertEqual(bak(m), (k, None), m)
        s.assertEqual(Y.bul('Marketten süt alacağım')['neden'], dict(tur='benzer', sozler=[])); s.assertEqual(d.konular(), [])                  # bul yalnız söyler, konuyu not açar
        for m in ('Gökyüzü bu akşam çok güzeldi', 'Yarın erken kalkmam lazım', 'Sunumu cuma gününe yetiştir', 'Kapı kolunu değiştirmeyi unutma'): s.assertIsNone(bak(m)[0], m)
        Y.acma = lambda: ['araba']; s.assertEqual(bak('Arabanın silecekleri değişecek'), (None, ['Araba'])); s.assertEqual(bak('Marketten süt alacağım')[0], 'Alışveriş'); Y.acma = lambda: ()
        film = 'Bu akşam izlemek için yeni çıkan bilim kurgu filmini bul'; s.assertEqual(bak(film)[0], 'Film ve kitap')
        for m in ('Hafta sonu izlenecek film listesi yap', 'Yeni çıkan diziyi izlemeye başla', 'Yönetmenin ilk filmini de izle'): d.ekle(m, 'Sinema gecesi')
        ogren(); s.assertEqual(bak('Marketten süt alacağım'), (None, ['Alışveriş'])); [d.konu_ac(k) for k in ('Araba', 'Ev', 'Sağlık')]; ogren(); s.assertEqual(bak('Marketten süt alacağım')[0], 'Alışveriş'); k, o = bak(film); s.assertNotEqual(k, 'Film ve kitap'); s.assertTrue(k == 'Sinema gecesi' or o[0] == 'Sinema gecesi', (k, o))
        for m in ('Lunara için renkleri seç', 'Lunara sayfasındaki yazıyı kısalt'): d.ekle(m, 'Lunara')
        ogren(); m = 'Lunara için yeni bir uygulama fikri geldi aklıma'; k, o = bak(m); s.assertNotEqual(k, 'Fikirler'); s.assertTrue(k == 'Lunara' or 'Lunara' in o or 'Fikirler' in o, (k, o)); d.kapat()
    def test_bozuk_hazir(s):
        from misola.hazir import Hazir
        y = GECICI / uuid.uuid4().hex[:8]; y.mkdir(); z = dict(np.load(KLASOR / 'konular.npz')); s.assertIsNone(Hazir(y).W); s.assertIsNotNone(Hazir().W)
        for ek in (None, dict(ad=z['ad'][:-1]), dict(ad=np.array('x')), dict(b=z['b'][:3]), dict(W=z['W'].astype(str)), dict(W=z['W'] * np.nan), dict(K=z['K'][:9])):
            if ek is None: (y / 'konular.npz').write_bytes((KLASOR / 'konular.npz').read_bytes()[:9000])
            else: np.savez(y / 'konular.npz', **z | ek)
            s.assertIsNone(Hazir(y).W, ek and list(ek))
if __name__ == '__main__': unittest.main()
