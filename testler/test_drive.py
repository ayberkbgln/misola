"""Ağsız Drive, oturum ve eşitleme sınamaları."""
import base64, hashlib, http.client, json, random, socket, threading, time, unittest, uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlencode, urlsplit

from ortak import GECICI
from test_esit import Cihaz, gelecek
from misola import drive as D, esit as E
from misola.yer import Bekle, Dolu, Giris


class Bulut:
    def __init__(s):
        s.veri, s.sayfa, s.gec, s.cevap = {}, 1000, 0, []
        s.kayip = s.bozuk = False
        s.kilit, s.no = threading.Lock(), 0
        s.formlar, s.aramalar = [], []

    def koy(s, ad, b):
        with s.kilit:
            s.no += 1
            i = f'id{s.no:06}'
            d = dict(id=i, name=ad, size=str(len(b)), md5Checksum=hashlib.md5(b).hexdigest(),
                     createdTime=datetime.now(timezone.utc).isoformat())
            s.veri[i] = d, b
            return d

    def __call__(s, yontem, url, h, b):
        u = urlsplit(url)
        q = parse_qs(u.query)
        if u.netloc == 'oauth2.googleapis.com':
            s.formlar.append((u.path, parse_qs(b.decode())))
            return 200, {}, b'{"access_token":"test-oturum","refresh_token":"test-yenile","expires_in":3600}'
        assert u.netloc == 'www.googleapis.com' and h['Authorization'].startswith('Bearer ')
        if s.cevap:
            yanit = s.cevap.pop(0)
            if yanit:
                return yanit
        if yontem == 'POST':
            assert u.path == '/upload/drive/v3/files' and q['uploadType'] == ['multipart']
            c = b'--' + h['Content-Type'].split('boundary=')[1].encode()
            _, bilgi, veri, _ = b.split(c)
            o = json.loads(bilgi.split(b'\r\n\r\n', 1)[1])
            assert o['parents'] == ['appDataFolder']
            d = s.koy(o['name'], veri.split(b'\r\n\r\n', 1)[1][:-2])
            if s.kayip:
                raise OSError('yanıt yok')
            if s.bozuk:
                d = dict(d, md5Checksum='0' * 32)
            return 200, {}, json.dumps(d).encode()
        if u.path == '/drive/v3/files':
            assert q['spaces'] == ['appDataFolder'] and q['pageSize'] == ['1000']
            assert q['fields'] == ['nextPageToken,files(id,name,size,md5Checksum,createdTime)']
            s.aramalar.append(q)
            with s.kilit:
                L = [d for d, _ in s.veri.values()]
            if s.gec and L:
                s.gec -= 1
                L.pop()
            i = int(q.get('pageToken', [0])[0])
            o = dict(files=L[i:i + s.sayfa])
            if i + s.sayfa < len(L):
                o['nextPageToken'] = str(i + s.sayfa)
            return 200, {}, json.dumps(o).encode()
        i = u.path.split('/')[-1]
        if i not in s.veri:
            return 404, {}, b''
        if yontem == 'DELETE':
            del s.veri[i]
            return 204, {}, b''
        assert q['alt'] == ['media']
        return 200, {}, s.veri[i][1]


class T(unittest.TestCase):
    def setUp(s):
        p = patch.object(D, 'KIMLIK', 'test')
        p.start()
        s.addCleanup(p.stop)
        s.kok, s.b = GECICI / uuid.uuid4().hex, Bulut()
        s.a = s.cihaz('a')
        s.y = s.a.yer

    def cihaz(s, ad):
        a = Cihaz(s.kok, ad)
        a.yer = D.DriveYeri(a.a, s.b)
        a.yer.erisim, a.yer.son = 'test', time.monotonic() + 3600
        a.e.drive = lambda: a.yer
        s.addCleanup(a.d.kapat)
        return a

    def test_liste(s):
        s.b.sayfa = 1
        a, b = [s.y.yaz('kasa.json', v) for v in (b'a', b'b')]
        s.assertEqual(s.y.liste(), [a, b])
        s.assertEqual(s.y.oku(b, 1), b'b')
        s.assertRaises(ValueError, s.y.oku, a, 0)
        s.b.cevap = [None, (200, {}, b'{}')]
        s.assertRaises(OSError, s.y.liste)
        s.b.cevap = [None, (500, {}, b'')]
        s.assertRaises(Bekle, s.y.liste)
        s.y.sil(a)
        s.y.sil(a)
        s.assertEqual(s.y.liste(), [b])
        s.b.bozuk = True
        s.assertRaises(OSError, s.y.yaz, 'kasa.json', b'test')

    def test_kurulum_yarida_kalir(s):
        """Kasa buluta yazıldı, program bağlanamadan kapandı. Sonraki deneme aynı kasayı kendi anahtarıyla sürdürür."""
        with patch.object(s.a.e, '_bagla', side_effect=OSError):
            s.assertRaises(OSError, s.a.e.kur_yer, s.y)
        e = E.Esit(s.a.d, s.a.a, drive=lambda: s.y)
        a = e.kur_yer(s.y)
        s.assertEqual((a, len(s.b.veri)), (e.anahtar(), 1))
        s.assertFalse(e.aday.exists())
        s.assertEqual(e.tur(), 'tamam')
        s.assertRaises(FileExistsError, s.cihaz('b').e.kur_yer, s.y)

    def test_tur_surerken_hesap_degisirse(s):
        """Kullanıcı tur sürerken başka Google hesabına girer: süren tur yeni hesaba hiçbir şey yazmaz."""
        a, oteki = s.a, Bulut()
        a.e.kur_yer(s.y)
        i = a.d.ekle('gizli')
        def istek(yontem, url, h, b):
            if 'oauth2' in url:
                return 200, {}, json.dumps(dict(access_token='B', refresh_token='yb', expires_in=3600)).encode()
            return (oteki if h['Authorization'] == 'Bearer B' else s.b)(yontem, url, h, b)
        s.y.istek, asil = istek, E._paket
        def paket(*x):
            s.y.giris()
            return asil(*x)
        with patch.object(D, '_tarayici', lambda *x: dict(grant_type='authorization_code', code='x')), patch.object(E, '_paket', paket):
            a.e.tur()
        s.assertFalse(oteki.veri)
        s.assertEqual(a.e.bekleyen(), 1)
        a.e.sonra = 0
        s.assertEqual((a.e.tur(), a.e.yazi()), ('kasa', 'Bu Google hesabında notların yok'))
        s.assertFalse(oteki.veri)

    def test_gec_kalan_giris_yenisini_bozmaz(s):
        eski, yeni = threading.Event(), threading.Event()
        eski.set()
        s.y.iptal, n = yeni, s.y.nesil
        s.assertRaises(Giris, s.y.giris, eski)
        s.assertEqual((yeni.is_set(), s.y.iptal, s.y.nesil), (False, yeni, n))

    def test_hatalar(s):
        D.ayar.yaz(s.y.dosya, D.koru(b'test-yenile'))
        s.b.cevap = [(401, {}, b'')]
        s.assertEqual(s.y.liste(), [])
        s.assertEqual(len(s.b.formlar), 1)
        s.b.cevap = [(401, {}, b'')] * 2
        s.assertRaises(Giris, s.y.liste)
        s.assertEqual(len(s.b.formlar), 2)
        for neden, hata in [('rateLimitExceeded', Bekle), ('userRateLimitExceeded', Bekle),
                            ('storageQuotaExceeded', Dolu), ('forbidden', Giris)]:
            s.b.cevap = [(403, {}, json.dumps(dict(error=dict(errors=[dict(reason=neden)]))).encode())]
            s.assertRaises(hata, s.y.liste)
        s.y.liste()
        for kod, sn in [(429, 2), (500, 4), (503, 8)]:
            s.b.cevap = [(kod, {}, b'')]
            with s.assertRaises(Bekle) as e:
                s.y.liste()
            s.assertEqual(int(e.exception.sn), sn)
        s.b.cevap = [(429, {'retry-after': '99'}, b'')]
        with s.assertRaises(Bekle) as e:
            s.y.liste()
        s.assertEqual(e.exception.sn, 99)
        s.b.cevap = [(302, {'Location': 'https://example.org'}, b'test-yenile')]
        s.assertRaises(OSError, s.y.liste)
        s.y.istek = Mock(side_effect=OSError('test-yenile'))
        with s.assertRaises(OSError) as e:
            s.y.liste()
        s.assertNotIn('test-yenile', str(e.exception))
        for url in ('http://www.googleapis.com', 'https://www.googleapis.com.example.org', 'https://example.org'):
            s.assertRaises(OSError, D.istek, 'GET', url, {}, None)

    def test_giris(s):
        with patch.object(D, 'KIMLIK', ''):
            s.assertFalse(D.hazir())
            s.assertRaises(Giris, s.y.giris)
        gelen = []
        def ac(url):
            q = parse_qs(urlsplit(url).query)
            gelen.append(q)
            u = urlsplit(q['redirect_uri'][0])
            c = http.client.HTTPConnection(u.hostname, u.port, timeout=2)
            try:
                c.request('GET', '/?' + urlencode(dict(code='test-kodu', state=q['state'][0] if len(gelen) == 1 else 'yanlış')))
                gelen[-1]['sayfa'] = c.getresponse().read()
            finally:
                c.close()
        s.y.giris(acici=ac)
        q = gelen[0]
        s.assertEqual(q['scope'], [D.KAPSAM])
        s.assertEqual((q['access_type'], q['prompt'], q['code_challenge_method']), (['offline'], ['select_account consent'], ['S256']))
        f = s.b.formlar[0][1]
        s.assertEqual(f['code'], ['test-kodu'])
        s.assertEqual(q['code_challenge'][0], base64.urlsafe_b64encode(hashlib.sha256(f['code_verifier'][0].encode()).digest()).decode().rstrip('='))
        s.assertNotIn(b'test-yenile', s.y.dosya.read_bytes())
        s.assertEqual(D.ac(s.y.dosya.read_bytes()), b'test-yenile')
        def kapali(url):                                # yabancı istek oturumu ne açar ne bitirir, kullanıcı vazgeçince hemen döner
            q = parse_qs(urlsplit(url).query)
            u = urlsplit(q['redirect_uri'][0])
            bos = socket.create_connection((u.hostname, u.port))
            for v in (dict(code='x', state='yanlış'), dict(error='access_denied', state=q['state'][0])):
                c = http.client.HTTPConnection(u.hostname, u.port, timeout=5)
                c.request('GET', '/?' + urlencode(v))
                gelen.append(c.getresponse().status)
                c.close()
            bos.close()
        t = time.monotonic()
        s.assertRaises(Giris, s.y.giris, acici=kapali)
        s.assertLess(time.monotonic() - t, 20)
        s.assertEqual((gelen[-2:], len(s.b.formlar)), ([400, 400], 1))
        iptal = threading.Event()
        s.assertRaises(Giris, s.y.giris, iptal, lambda url: iptal.set())
        s.y.cik()                                       # izin geri çekilmez, öteki cihazlar bağlı kalır
        s.assertFalse(s.y.dosya.exists())
        s.assertEqual(len(s.b.formlar), 1)

    def test_ayni_anda(s):
        b = s.cihaz('b')
        once, sonra = threading.Barrier(2), threading.Barrier(2)
        def basla(a):
            liste = a.yer.liste
            def beraber():
                L = liste()
                (sonra if L else once).wait(4)
                return L
            with patch.object(a.yer, 'liste', beraber):
                try:
                    return a.e.kur_yer(a.yer)
                except FileExistsError:
                    return None
        with ThreadPoolExecutor(2) as t:
            L = list(t.map(basla, (s.a, b)))
        s.assertEqual(L.count(None), 1)
        s.assertEqual(len(s.y.liste()), 1)
        s.assertEqual(sum(x.a['esit']['acik'] for x in (s.a, b)), 1)

    def test_iki(s):
        a, b = s.a, s.cihaz('b')
        a.e.kur_yer(s.y)
        ilk = s.b.veri.pop('id000001')
        an = b.e.kur_yer(b.yer)
        s.b.veri['id000001'] = ilk
        b.d.ekle('ikinci')
        s.assertEqual(b.e.tur(), 'iki')
        s.assertEqual(a.e.tur(), 'tamam')
        s.assertFalse(a.e.bozuk)
        s.assertEqual(a.metinler(), [])
        c = s.cihaz('c')
        c.e.katil_yer(c.yer, E.anahtar_oku(an))
        s.assertEqual(c.e.tur(), 'iki')
        s.assertEqual(c.metinler(), ['ikinci'])
        s.b.veri.pop('id000002')
        c.d.ekle('bekler')
        s.assertEqual(c.e.tur(), 'kasa')
        s.assertEqual(c.e.bekleyen(), 1)

    def test_eslesme(s):
        a, b, kod = s.a, s.cihaz('b'), E.KodB()
        a.e.kur_yer(s.y)
        _, sid, k = E.kod_oku(kod.yazi)
        E.cevapla(s.y, a.e.kasa, a.e.ham, sid, bytes(32))
        yanlis = s.y.liste()[-1]
        E.cevapla(s.y, a.e.kasa, a.e.ham, sid, k)
        dogru = s.y.liste()[-1]
        iptal, oku = threading.Event(), b.yer.oku
        def gec(d, en):
            if d.ad == 'kasa.json':
                iptal.set()
            return oku(d, en)
        with patch.object(b.yer, 'oku', gec):
            s.assertFalse(kod.bekle(b.yer, b.e, iptal))
        s.assertFalse(b.e.dosya.exists())
        s.assertIn(dogru, s.y.liste())
        iptal.clear()
        s.assertTrue(kod.bekle(b.yer, b.e, iptal))
        s.assertEqual(a.e.anahtar(), b.e.anahtar())
        s.assertIn(yanlis, s.y.liste())
        s.assertNotIn(dogru, s.y.liste())
        c, kod = s.cihaz('c'), E.KodB()                 # yanıtı silememek eşleşmeyi bozmaz
        _, sid, k = E.kod_oku(kod.yazi)
        E.cevapla(s.y, a.e.kasa, a.e.ham, sid, k)
        with patch.object(c.yer, 'sil', side_effect=OSError):
            s.assertTrue(kod.bekle(c.yer, c.e, iptal))
        s.assertEqual(c.e.tur(), 'tamam')

    def test_kasa_yaniti_kayip(s):
        s.b.kayip = True
        an = s.a.e.kur_yer(s.y)
        s.assertEqual(s.a.e.anahtar(), an)
        s.assertEqual(len(s.y.liste()), 1)

    def test_kasa_md5(s):
        s.b.bozuk = True
        s.assertRaises(OSError, s.a.e.kur_yer, s.y)
        s.assertFalse(s.a.e.dosya.exists())

    def test_durumlar(s):
        s.a.e.kur_yer(s.y)
        s.a.d.ekle('sırada')
        for neden, hal in [('storageQuotaExceeded', 'dolu'), ('yasak', 'giris'), ('rateLimitExceeded', 'bekle')]:
            s.b.cevap = [(403, {}, json.dumps(dict(error=dict(errors=[dict(reason=neden)]))).encode())]
            s.assertEqual(s.a.e.tur(), hal)
        s.assertEqual(s.a.e.tur(), 'bekle')
        s.assertEqual(s.a.e.bekleyen(), 1)

    def test_yanit_kaybi(s):
        s.b.gec = 1
        an = s.a.e.kur_yer(s.y)
        b = s.cihaz('b')
        b.e.katil_yer(b.yer, E.anahtar_oku(an))
        s.a.d.ekle('kaybolmaz')
        cihaz = s.a.d.cihaz
        s.b.kayip = True
        s.assertEqual(s.a.e.tur(), 'yok')
        s.assertEqual(s.a.e.bekleyen(), 1)
        s.b.kayip = False
        s.a.e.tur()
        s.assertEqual(s.a.e.bekleyen(), 0)
        s.assertEqual(cihaz, s.a.d.cihaz)
        b.e.tur()
        s.assertEqual(b.metinler(), ['kaybolmaz'])

    def test_takilma(s):
        for islem in ('birak', 'dur', 'degis'):
            a = s.cihaz(islem)
            y = a.yer
            s.b.veri.clear()
            a.e.kur_yer(y)
            i = a.d.ekle('ilk')
            geldi, sal = threading.Event(), threading.Event()
            yaz = y.yaz
            def takil(*x, **k):
                geldi.set()
                sal.wait(4)
                return yaz(*x, **k)
            with patch.object(y, 'yaz', takil), ThreadPoolExecutor(1) as havuz:
                f = havuz.submit(a.e.tur)
                try:
                    s.assertTrue(geldi.wait(2))
                    t = time.monotonic()
                    s.assertEqual(a.e.bekleyen(), 1)
                    s.assertIn('1 not', a.e.yazi())
                    a.d.duzenle(i, 'ikinci')
                    if islem == 'dur':
                        a.e.dur()
                        a.d.kapat()
                    elif islem == 'birak':
                        a.e.birak()
                    else:
                        a.e.kur(a.bulut)
                    s.assertLess(time.monotonic() - t, 1)
                finally:
                    sal.set()
                f.result(2)
            if islem != 'dur':
                s.assertEqual(a.e.bekleyen(), 1)

    def test_tek_tur(s):
        a = s.a
        a.e.kur_yer(s.y)
        i = a.d.ekle('ilk')
        yaz = s.y.yaz
        def degis(*x, **k):
            if not once:
                once.append(1)
                a.d.duzenle(i, 'ikinci')
                a.e.tur()
                a.e.tur()
            return yaz(*x, **k)
        once = []
        s.b.aramalar.clear()
        with patch.object(s.y, 'yaz', degis):
            a.e.tur()
        s.assertEqual(len(s.b.aramalar), 2)
        s.assertEqual(len(s.b.veri), 3)
        s.assertEqual(a.e.bekleyen(), 0)

    def test_parti(s):
        a = s.a
        a.e.kur_yer(s.y)
        for i in range(201):
            a.d.ekle(f'not {i}')
        for n in (700000, 700001, 1100000, 4 << 20):
            a.d.ekle('x' * n)
        s.assertEqual(a.e.tur(), 'tamam')
        s.assertEqual(a.e.bekleyen(), 1)
        L = [E._coz(a.e.ham, a.e.kasa, d.ad[:-4], s.y.oku(d, 5 << 20)) for d in s.y.liste() if d.ad.endswith('.mis')]
        s.assertEqual(sum(map(len, L)), 204)
        s.assertEqual(max(map(len, L)), 200)
        s.assertTrue(all(len(v) == 1 or len(E._acik(v)) <= 1 << 20 for v in L))

    def test_topla(s):
        a = s.a
        a.e.kur_yer(s.y)
        i = a.d.ekle('ilk')
        with patch.object(E, 'TOPLA', 1):
            for j in range(3):
                a.d.duzenle(i, str(j))
                a.e.tur()
        an = json.loads(a.d.bilgi('esit_sil'))['an']
        n = len(s.b.veri)
        gelecek(a, an + 6 * 86400)
        s.assertEqual(len(s.b.veri), n)
        s.b.sayfa = 2
        s.b.cevap = [None, (200, {}, b'{}')]
        gelecek(a, an + 8 * 86400)
        s.assertEqual(len(s.b.veri), n)
        d, b = s.b.veri['id000002']
        s.b.veri['id000002'] = d, b[:-3]
        gelecek(a, an + 8 * 86400)
        s.assertEqual(len(s.b.veri), n)
        s.b.veri['id000002'] = d, b
        gelecek(a, an + 8 * 86400)
        s.assertLess(len(s.b.veri), n)

    def test_dort_cihaz(s):
        r = random.Random(20261229)
        a = s.a
        ham = E.anahtar_oku(a.e.kur_yer(s.y))
        L, kapali = [a], set()
        s.b.sayfa = 13
        toplandi = 0
        with patch.object(E, 'TOPLA', 4):
            for j in range(300):
                if j in (8, 25, 125):
                    x = s.cihaz('bcd'[len(L) - 1])
                    x.e.katil_yer(x.yer, ham)
                    L.append(x)
                    x.e.tur()
                x = r.choice(L)
                var = sorted((m, i) for i, (m, _, sil) in x.hal().items() if not sil)
                h = r.randrange(10)
                if h < 2 or not var:
                    x.d.ekle(f'not {j}', r.choice('ABC'))
                elif h == 2:
                    x.d.duzenle(r.choice(var)[1], f'yazı {j}')
                elif h == 3:
                    x.d.tasi(r.choice(var)[1], r.choice('ABC'))
                elif h == 4:
                    x.d.sil(r.choice(var)[1])
                elif h == 5:
                    x.d.geri_al()
                elif h == 6:
                    kapali.symmetric_difference_update([x])
                elif x not in kapali:
                    bek = json.loads(x.d.bilgi('esit_sil') or 'null')
                    if h == 7 and bek:
                        gelecek(x, bek['an'] + 8 * 86400)
                        toplandi += 1
                    else:
                        x.e.tur()
            for _ in range(5):
                r.shuffle(L)
                for x in L:
                    s.assertEqual(x.e.tur(), 'tamam')
        s.assertGreater(toplandi, 0)
        for x in L:
            s.assertEqual(x.e.bekleyen(), 0)
            s.assertEqual(a.hal(), x.hal())
            for i in a.hal():
                s.assertEqual(a.d.durum(i), x.d.durum(i))


if __name__ == '__main__':
    unittest.main()
