"""Anlamadığını söyleme, emin olunmayan sözler, mikrofon denemesi. Model ve mikrofon gerekmez."""
import io, os, queue, sqlite3, threading, time, unittest, uuid
from types import SimpleNamespace
from unittest.mock import patch
from ortak import GECICI
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import numpy as np
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication
from misola import cekirdek as C, ses as S, uygulama as U
from misola.arayuz.ayarlar import MIK, OLCER
from misola.ayar import Ayar
from misola.defter import ANLAMADIM, KUTU, Defter
from misola.konu import Yer
from misola.yazi import Yazi, kuskulu, uyum

q = QApplication.instance() or QApplication([])


def blok(v):
    return np.full(S.BLOK, v, np.float32)


class Olcu(unittest.TestCase):
    def test_uyum(s):
        k, h = uyum('Marketten çay al', ['Marketten çay al.', 'marketten çay al'])
        s.assertEqual((k, h), (1, 1))
        k, h = uyum('Salondaki', ['Salonda ki', 'salondaki.'])
        s.assertEqual((k, h), (.5, 1))                  # kısa sözde bu yüzden harfe bakılır
        s.assertLess(uyum('Altyazı M.K.', ['Şarkı söylüyor', 'Hadi gidelim artık'])[0], .1)

    def test_kuskulu(s):
        L = ['Belli kilo un al', 'Belli kilo un al', 'Belli kilo un al', 'Elli kilo un al', 'Elli kilo un al.']
        s.assertEqual(kuskulu('Elli kilo un al', L), [['Elli', 'Belli']])
        s.assertEqual(kuskulu('Un al, elli kilo', ['Un al belli kilo'] * 4 + ['Un al, elli kilo']), [['elli', 'belli']])
        s.assertEqual(kuskulu('Cuma günü dış çi var', ['Cuma günü dişçi var'] * 4 + ['Cuma günü dış çi var']), [['dış çi', 'dişçi']])
        s.assertEqual(kuskulu('Süt al', ['Süt al.'] * 5), [])
        s.assertEqual(kuskulu('Süt al Ali', ['Süt al Veli', 'Süt al Deli', 'Süt al Peri', 'Süt al Biri', 'Süt al Ali']), [['Ali', '']])      # herkes başka duymuş: seçenek yok
        s.assertEqual(kuskulu('Süt al', ['']), [['Süt al', '']])

    def test_emin(s):
        y = Yazi(Ayar(GECICI / uuid.uuid4().hex))
        def dene(metin, guven, L, hizli=True, sn=3):
            y._tahminler = lambda *a: L
            with patch.object(Yazi, 'hizli', hizli):
                return y.emin(np.zeros(int(sn * 16000), 'f'), dict(metin=metin, guven=guven, dil='tr'))
        ayni = ['Yarın sabah marketten süt al'] * 5
        s.assertEqual(dene(ayni[0], -.2, ayni), (True, []))
        s.assertFalse(dene('İzlediğiniz için teşekkür ederim', -.3, ['Bugün hava güzel', 'Kapıyı aç', 'Gel hadi gel', 'Ne dedin', 'İzlediğiniz için teşekkür ederim'])[0])
        s.assertFalse(dene(ayni[0], -.9, ayni)[0])      # hepsi aynı ama modelin güveni çok düşük
        s.assertTrue(dene('Süt al', -.3, ['Süt al', 'Sütal', 'süt al.', 'Süt hal', 'Süt al'])[0])
        s.assertEqual(dene(ayni[0], -.2, ayni[:2] + ['İzlediğiniz için teşekkür ederim.', 'Altyazı M.K.', 'Abone olmayı unutmayın']), (True, []))      # ezber cümleler oy kullanmaz
        s.assertFalse(dene(ayni[0], -.2, ['Altyazı M.K.'] * 5)[0])
        s.assertEqual(dene('', -9, []), (False, []))
        s.assertTrue(dene(ayni[0], -.4, [], hizli=False)[0])
        s.assertFalse(dene(ayni[0], -.6, [], hizli=False)[0])
        s.assertEqual(dene('uzun söz', -.2, None, sn=40), (True, []))

    def test_ad_kart_takilinca(s):
        """Kart cevap vermezse ya da başka işteyse ada küçük model bakar; takılı işin üstüne yenisi yığılmaz."""
        y, dur, kart = Yazi(Ayar(GECICI / uuid.uuid4().hex)), threading.Event(), []
        y.d, y.kucuk, x = SimpleNamespace(cihaz='cuda', m='kart'), 'küçük', np.ones(16000, 'f')
        def puan(m, ses, en):
            if m == 'küçük': return -5.
            kart.append(1)
            dur.wait(9)
            return -30.
        with patch('misola.yazi.ad_puani', puan), patch('sys.stderr', io.StringIO()) as gunluk:
            t = time.monotonic()
            s.assertTrue(y.ad_var(x))
            s.assertLess(time.monotonic() - t, 5)
            t = time.monotonic()
            s.assertTrue(y.ad_var(x))                   # kart hâlâ takılı: hiç beklenmez
            s.assertLess(time.monotonic() - t, 1)
            s.assertEqual(len(kart), 1)
            dur.set()
            y.takili.wait(1)
            s.assertTrue(y.takili.is_set())
            s.assertFalse(y.ad_var(x))                  # kart düzeldi, yine o bakar
            tut, birak = threading.Event(), threading.Event()
            def mesgul():
                with y.k: tut.set(); birak.wait(9)
            i = threading.Thread(target=mesgul, daemon=True); i.start(); tut.wait(1)
            s.assertTrue(y.ad_var(x))
            birak.set(); i.join(1)
        s.assertEqual([q.split('(')[1][:5] for q in gunluk.getvalue().splitlines()], ['hafif', 'hafif', 'guclu', 'hafif'])

    def test_yorum(s):
        for soz, oda, b in ((-38, -65, 'iyi'), (-52, -70, 'iyi'), (-57, -80, 'kisik'), (-50, -57, 'kisik'), (-30, -35, 'gurultu'), (-30, None, 'iyi'), (None, -60, None)):
            s.assertEqual(S.yorum(soz, oda), b, (soz, oda))
        s.assertEqual(S.duzey([(-40, .9)] * 9 + [(-65, .01)] * 9), (-40, -65))
        s.assertEqual(S.duzey([(-40, .9)] * 2), (None, None))


class SahteYazi:
    d = None

    def __init__(s, *a, **k):
        import threading
        s.k, s.metin, s.sonuc = threading.RLock(), 'Uydurma bir cümle', (False, [])

    def isit(s):
        pass

    def coz(s, ses, ara=False, adli=False):
        return dict(metin=s.metin, dil='tr', guven=-.2)

    def duzelt(s, t, dil):
        return t

    def emin(s, ses, r):
        return s.sonuc


class SahteMik:
    def __init__(s):
        s.acik = False

    def ac(s, ver):
        s.acik = True

    def kapat(s):
        s.acik = False


class Algi:
    def __call__(s, p):
        return float(p[0] > .01)


class Cekirdek(unittest.TestCase):
    def setUp(s):
        y = GECICI / uuid.uuid4().hex[:8]
        s.a = Ayar(y / 'veri')
        s.a.koy(notlar=str(y / 'notlar'), nota=False)
        s.d, s.olay, s.m = Defter(s.a['notlar'], s.a.veri, 'a'), [], SahteMik()
        with patch.object(C, 'Yazi', SahteYazi):
            s.c = C.Cekirdek(s.a, s.d, lambda t, **v: s.olay.append((t, v)), kaynak=s.m)
        p = patch.object(S, 'Algi', Algi)
        p.start()
        s.addCleanup(p.stop)
        s.addCleanup(s.d.kapat)

    def isle(s):
        while not s.c.is_.empty():
            x = s.c.is_.get()
            getattr(s.c, '_i_' + x[0])(*x[1:])

    def soyle(s, gur=.05, oda=.0005):
        s.c._k_basla('tik', None)
        for v in [oda] * 10 + [gur] * 40 + [oda] * 60:
            s.c._parca(blok(v))
        s.isle()
        return s.d.notlar()[0]

    def test_anlamadi(s):
        s.a.koy(ses_sakla='hemen')
        n = s.soyle()
        s.assertEqual((n['metin'], n['konu'], n['neden']['tahmin'], n['ses']), (ANLAMADIM, KUTU, 'Uydurma bir cümle', True))
        t, v = s.olay[-1]
        s.assertEqual((t, v['anladi'], v['sebep']), ('bitti', False, 'iyi'))
        s.assertNotIn('Uydurma', (s.d.kok / n['yol']).read_text('utf-8'))      # tahmin dosyaya girmez
        s.assertEqual(list(s.c.klasor.iterdir()), [])

    def test_sebep(s):
        s.assertEqual(s.soyle(.0012 * 10, .009)['neden']['sebep'], 'gurultu')
        s.assertEqual(s.c.mik_hal, 'gurultu')

    def test_anladi(s):
        s.c.yazi.sonuc = True, [['cümle', 'gümle']]
        n = s.soyle()
        s.assertEqual((n['metin'], n['kusku'], n['neden']), ('Uydurma bir cümle', [['cümle', 'gümle']], None))
        s.assertTrue(s.olay[-1][1]['anladi'])

    def test_bos_yazi(s):
        s.c.yazi.metin = ''
        n = s.soyle()
        s.assertEqual((n['metin'], n['neden']['tahmin']), (ANLAMADIM, ''))

    def test_yari(s):
        s.assertTrue(C.anlasildi([(10, True), (3, False)]))
        s.assertFalse(C.anlasildi([(3, True), (10, False)]))
        s.assertFalse(C.anlasildi([]))

    def test_deneme(s):
        s.c.yazi.sonuc = True, []
        s.c._k_dene()
        s.assertTrue(s.m.acik)
        for v in [.0005] * 10 + [.05] * 30 + [.0005] * 60:
            s.c._parca(blok(v))
        s.assertFalse(s.m.acik)
        s.isle()
        s.assertEqual([(t, v['hal']) for t, v in s.olay], [('deneme', 'dinle'), ('deneme', 'iyi')])
        s.assertEqual(s.olay[-1][1]['metin'], 'Uydurma bir cümle')
        s.assertEqual((s.d.notlar(), s.c.klasor.exists() and list(s.c.klasor.iterdir())), ([], False))      # hiçbir yere yazılmaz

    def test_deneme_sessiz(s):
        for v, hal in ((0., 'sessiz'), (.0005, 'duymadim')):
            s.c._k_dene()
            for _ in range(260):
                s.c._parca(blok(v))
            s.isle()
            s.assertEqual((s.olay[-1][1]['hal'], s.m.acik), (hal, False))

    def test_deneme_birakilir(s):
        s.c._k_dene()
        s.c._k_dene_birak()
        s.assertEqual((s.olay[-1][1]['hal'], s.m.acik, s.c.deneme), ('', False, None))
        s.c._k_dene()
        s.c._k_basla('tik', None)                       # not almak denemeden önce gelir
        s.assertIsNone(s.c.deneme)
        s.assertTrue(s.m.acik)
        s.c._k_vazgec()
        s.c._k_dene()
        s.c._k_mik_yok()
        s.assertIn(('deneme', dict(hal='yok', metin='')), s.olay)

    def test_deneme_dinlerken(s):
        s.c.dinliyor = s.c.mik = True
        s.c._k_dene()
        s.c._k_dene_birak()
        s.assertTrue(s.c.mik)                           # ad dinleme sürüyor, mikrofon açık kalır


    def test_deneme_sonucu_istenmiyor(s):
        s.c.yazi.sonuc = True, []
        s.c._k_dene()
        for v in [.0005] * 10 + [.05] * 30 + [.0005] * 60:
            s.c._parca(blok(v))
        s.c._k_dene_birak()                             # sayfa kapandı, ses daha yazıya çevrilmedi
        s.isle()
        s.assertEqual([v['hal'] for t, v in s.olay], ['dinle', ''])

    def test_suphe_denemeyi_nota_cevirmez(s):
        s.c.dinliyor = s.c.mik = True
        s.c.no = 500
        s.c._k_dene()
        s.c._k_supheden(490)
        s.assertIsNone(s.c.kayit)
        s.assertIsNotNone(s.c.deneme)

    def test_mikrofon_kopar_doner(s):
        s.a.koy(dinle=True)
        s.c.kulak = type('Q', (), dict(ver=lambda *a: None))()
        s.c._k_dinle(True)
        with patch.object(s.m, 'ac', side_effect=OSError('yok')) as f:
            s.c._bekci()
            s.assertEqual(f.call_count, 0)              # ses daha yeni geldi
            s.c.gelen -= 6
            s.c._bekci()
            s.assertEqual((s.c.dinliyor, s.c.mik, f.call_count), (False, False, 1))
            s.assertIn(('dinliyor', dict(acik=False)), s.olay)
            s.c.kopuk = 1
            n = len(s.olay)
            s.c._bekci()
            s.assertEqual((s.c.dinliyor, len(s.olay)), (False, n))      # beklerken ekrana bir şey çıkmaz
        s.c.kopuk = 1
        s.c._bekci()
        s.assertEqual((s.c.dinliyor, s.c.mik, s.c.kopuk), (True, True, None))

    def test_mikrofon_sonradan_takilir(s):
        s.a.koy(dinle=True)
        s.c.kulak = type('Q', (), dict(ver=lambda *a: None))()
        with patch.object(s.m, 'ac', side_effect=OSError('Mikrofon bulunamadı')):
            s.c._k_dinle(True)
        s.assertTrue(not s.c.dinliyor and s.c.kopuk)
        s.c.kopuk = 1
        s.c._bekci()
        s.assertTrue(s.c.dinliyor)

    def test_mikrofon_uyanir(s):
        s.c._k_basla('tik', None)
        s.m.acik = False
        s.c.gelen -= 6
        s.c._bekci()                                    # ses akışı durdu, yeniden açılır, kayıt sürer
        s.assertTrue(s.c.kayit and s.c.mik and s.m.acik)
        s.c._k_vazgec()

    def test_sessiz_mikrofon(s):
        s.c._k_basla('tik', None)
        for _ in range(200):
            s.c._parca(blok(0.))
        s.assertEqual(s.olay[-1][1]['neden'], 'sessiz')

    def test_bos_bolum_sayilir(s):
        k = type('K', (), dict(kanit=[dict(ses=np.zeros(320000), r=dict(metin=''))], son=dict(ses=np.zeros(48000), r=dict(metin='Süt al'))))()
        with patch.object(s.c.yazi, 'emin', lambda ses, r: (bool(r['metin']), []), create=True):
            s.assertFalse(s.c._emin_ol(k)[0])

    def test_gec_kalan_on_ceviri(s):
        s.c._k_basla('tik', None)
        k = s.c.kayit
        for v in [.0005] * 10 + [.05] * 40 + [.0005] * 60:
            s.c._parca(blok(v))
        s.assertIsNone(s.c.kayit)
        s.assertIsNone(s.c._kalani_coz(k, k.son_ses - 512, on=True))
        s.assertEqual((k.onceden, k.son), ({}, None))
        s.isle()

    def test_addan_onceki_soz_kurtarmada_girmez(s):
        s.c.klasor.mkdir(parents=True)
        y = s.c.klasor / 'a1.sor'
        y.write_bytes(C.ham(np.concatenate([blok(.05)] * 60)))
        k = type('K', (), dict(yol=y))()
        C.kesinlestir(k)
        s.c.yazi.metin, s.c.yazi.sonuc = 'Şifrem kırmızı kapı. Misola, süt al', (True, [])
        s.c._i_kurtar()
        s.assertEqual(s.d.notlar()[0]['metin'], 'Süt al')


class SessizAygit(unittest.TestCase):
    def test_tek_mikrofon_dongu_yok(s):
        m = S.Mikrofon(Ayar(GECICI / uuid.uuid4().hex))
        acilan = []

        class Akis:
            def __init__(a, device, **k):
                acilan.append(device)

            def start(a): pass
            def close(a): pass
        import sounddevice as sd
        with patch.object(sd, 'InputStream', Akis), patch.object(S.sistem, 'mikrofon_izni', lambda: 'var'), patch.object(S.Mikrofon, 'liste', staticmethod(lambda t=False: [(1, 'Tek')])), patch.object(S.threading, 'Thread', lambda target, daemon: type('T', (), dict(start=lambda q: target()))()):
            m.ac(lambda p: None)
            for _ in range(200):
                m._parca(np.zeros((S.BLOK, 1), 'f'), S.BLOK, None, None)
        s.assertEqual(acilan, [1, 1])                   # bir kez başka aygıt aradı, sonra durdu

    @unittest.skipIf(S.sistem.MAC, 'Mac izni baştan sorar')
    def test_izin_kapali(s):
        import sounddevice as sd
        m = S.Mikrofon(Ayar(GECICI / uuid.uuid4().hex))

        def acilmaz(**k):
            raise sd.PortAudioError('x')
        for izin, soz in (('yok', S.IZIN_YOK), ('var', 'Mikrofon bulunamadı')):
            with patch.object(sd, 'InputStream', acilmaz), patch.object(S.sistem, 'mikrofon_izni', lambda: izin), patch.object(S.Mikrofon, 'liste', staticmethod(lambda t=False: [(1, 'Tek')])), s.assertRaisesRegex(OSError, soz):
                m.ac(lambda p: None)

    def test_izin_sorulurken_bekler(s):
        import sounddevice as sd

        def dene(yanit, acilir=True, ses=False, vazgec=False, mac=False, liste=((1, 'Tek'),), once=False):
            m, L, izinler = S.Mikrofon(Ayar(GECICI / uuid.uuid4().hex)), [], iter(['sorulacak'] * 3)
            say = dict(acilan=0, uyku=0)

            class Akis:
                def __init__(a, **k):
                    say['acilan'] += 1
                    if not acilir and say['acilan'] == 1:
                        raise sd.PortAudioError('x')

                def start(a):
                    m._parca(np.full((S.BLOK, 1), .1 if ses else 0, 'f'), S.BLOK, None, None)

                def close(a): pass

            class Vaz(type(m.vaz)):
                def wait(a, _=None):
                    say['uyku'] += 1
                    if vazgec:
                        m.vazgec()
                    return a.is_set()
            m.vaz = Vaz()
            if once:                                    # mikrofon açılmadan hemen önce vazgeçildi
                m.vazgec()
            with patch.object(sd, 'InputStream', Akis), patch.object(S.sistem, 'mikrofon_izni', lambda: next(izinler, yanit)), patch.object(S.sistem, 'MAC', mac), patch.object(S.Mikrofon, 'liste', staticmethod(lambda t=False: list(liste))):
                try:
                    son = m.ac(L.append)
                except OSError as e:
                    son = str(e)
            m._parca(np.ones((S.BLOK, 1), 'f'), S.BLOK, None, None)
            return son, say['acilan'], say['uyku'] > 0, len(L), m.akis is not None
        s.assertEqual(dene('var'), ('Tek', 2, True, 2, True))                   # izinden önceki sessizlik kayda girmez, sonra yeniden açılır
        s.assertEqual(dene('var', acilir=False), ('Tek', 2, True, 2, True))     # izin çıkmadan açılamayan aygıt da bekler
        s.assertEqual(dene('yok')[0], S.IZIN_YOK)
        s.assertEqual(dene('yok')[4], False)
        s.assertEqual(dene('sorulacak', ses=True), ('Tek', 1, False, 2, True))  # ses geliyorsa beklemez, ilk parça da kayda girer
        s.assertEqual(dene('sorulacak', vazgec=True), ('Vazgeçildi', 1, True, 0, False))
        s.assertEqual(dene('sorulacak', once=True)[0], 'Vazgeçildi')
        s.assertEqual(dene('var', acilir=False, mac=True, liste=((1, 'Bir'), (2, 'İki')))[:2], ('Bir', 3))      # Mac'te açılmayan aygıt atlanır, izin ikincide beklenir


class Defterde(unittest.TestCase):
    def setUp(s):
        y = GECICI / uuid.uuid4().hex[:8]
        s.d = Defter(y / 'n', y / 'v', 'a')
        s.addCleanup(s.d.kapat)

    def test_yalniz_yazisi_buysa_sil(s):
        i = s.d.ekle(ANLAMADIM)
        y = s.d.kok / s.d.not_(i)['yol']
        y.write_text(y.read_text('utf-8').replace(ANLAMADIM, 'Dışarıda düzelttim'), 'utf-8')
        s.assertIsNone(s.d.sil(i, metin=ANLAMADIM))
        s.assertEqual([n['metin'] for n in s.d.notlar()], ['Dışarıda düzelttim'])

    def test_kusku_yeni_yaziya_kalmaz(s):
        i = s.d.ekle('Elli kilo un al', kusku=[['Elli', 'Belli']])
        y = s.d.kok / s.d.not_(i)['yol']
        y.write_text(y.read_text('utf-8').replace('Elli kilo un al', 'Elli yaşına girdi'), 'utf-8')
        s.d.tara(0)
        s.assertEqual((s.d.not_(i)['metin'], s.d.not_(i)['kusku']), ('Elli yaşına girdi', []))

    def test_tasinca_tahmin_kalir(s):
        i = s.d.ekle(ANLAMADIM, neden=dict(tur='anlasilmadi', tahmin='x', sebep=None))
        j = s.d.ekle('Süt al', neden=dict(tur='benzer', sozler=['süt']))
        s.d.tasi([i, j], 'Ev')
        s.assertEqual((s.d.not_(i)['neden']['tahmin'], s.d.not_(j)['neden']), ('x', None))

    def test_gecici_paylasim(s):
        from misola import aktar
        k = GECICI / uuid.uuid4().hex[:8]
        k.mkdir(parents=True)
        for ad in ('eski.md', 'yeni.md', 'baskasinin.txt'):
            (k / ad).write_text('x', 'utf-8')
        os.utime(k / 'eski.md', (1, 1))
        os.utime(k / 'baskasinin.txt', (1, 1))
        aktar.paylasim_sil(k)
        s.assertEqual({y.name for y in k.iterdir()}, {'yeni.md', 'baskasinin.txt'})
        i = s.d.ekle('yeni')
        with patch('misola.sistem.paylas', return_value=True):
            s.assertTrue(aktar.paylas(k, [s.d.not_(i)]))
        s.assertEqual({y.name for y in k.iterdir()}, {'yeni.md', 'yeni 2.md', 'baskasinin.txt'})      # öncekini hâlâ okuyan olabilir

    def test_ses_kalsin(s):
        a, b, c = s.d.ekle(ANLAMADIM), s.d.ekle(ANLAMADIM), s.d.ekle('Süt al')
        s.d.sil(b)
        s.assertEqual(s.d.sesler([a, b, c, 'x']), ({a, b}, {'x'}))      # çöpteki geri alınabilir
        (s.d.veri / 'cop' / f'{b}.md').unlink()
        s.d.db.execute('delete from gecmis')
        s.assertEqual(s.d.sesler([])[0], {a})
        s.d.duzenle(a, 'Süt al')
        s.assertEqual(s.d.sesler([])[0], {a})           # yazdığını geri alırsa ses yine gerekir

    def test_silinirken_disarida_yazilan(s):
        i = s.d.ekle(ANLAMADIM)
        y, asil = s.d.kok / s.d.not_(i)['yol'], s.d._dizin

        def araya(j):
            asil(j)
            if y.exists():
                y.write_text(y.read_text('utf-8').replace(ANLAMADIM, 'Tam o an yazdım'), 'utf-8')
        s.d._dizin = araya
        s.d.sil(i, metin=ANLAMADIM)
        s.d._dizin = asil
        s.assertEqual([n['metin'] for n in s.d.notlar()], ['Tam o an yazdım'])

    def test_geri_al_yazilamazsa_dizin_degismez(s):
        i = s.d.ekle('Süt al')
        s.d.duzenle(i, 'Ekmek al')
        with patch.object(s.d, '_dosyaya', side_effect=PermissionError('kapalı')), s.assertRaises(PermissionError):
            s.d.geri_al()
        s.assertEqual((s.d.not_(i)['metin'], s.d.geri_al(), s.d.not_(i)['metin']), ('Ekmek al', 'metin', 'Süt al'))

    def test_silinen_okunamayan_notun_sesi(s):
        i = s.d.ekle(ANLAMADIM)
        y = s.d.kok / s.d.not_(i)['yol']
        s.d.sil(i)
        (s.d.veri / 'cop' / f'{i}.md').unlink()
        s.assertEqual(s.d.sesler(())[0], {i})           # geri alınabilir
        s.d.db.execute('delete from gecmis')
        s.assertEqual(s.d.sesler(())[0], set())

    def test_girilemeyen_klasor(s):
        s.d.ekle('Süt al', 'Ev')
        asil = os.scandir

        def tara(k):
            if str(k).endswith('Ev'):
                raise PermissionError('girilmez')
            return asil(k)
        with patch.object(os, 'scandir', tara):
            s.d.tara(0)
        s.assertTrue(s.d.eksik)
        s.assertEqual(len(s.d.notlar()), 1)             # silinmiş sayılmaz

    def test_girilemeyen_klasore_tasinan_silinmez(s):
        i = s.d.ekle('Süt al')
        y = s.d.kok / s.d.not_(i)['yol']
        k = s.d.kok / 'Kapalı'
        k.mkdir()
        os.replace(y, k / y.name)
        asil = os.scandir

        def tara(a):
            if str(a).endswith('Kapalı'):
                raise PermissionError('girilmez')
            return asil(a)
        with patch.object(os, 'scandir', tara):
            s.d.tara(0)
            s.d.tara(0)
        s.assertEqual(len(s.d.notlar()), 1)
        s.d.tara(0)
        n = s.d.not_(i)
        s.assertEqual((n['konu'], n['dis'], len(s.d.notlar())), ('Kapalı', False, 1))
        (s.d.kok / 'bozuk.md').write_bytes(b'\xff\xfe\xfa')
        (s.d.kok / n['yol']).unlink()
        s.d.tara(0)
        s.assertEqual(s.d.notlar(), [])                 # yazısı bozuk bir dosya silmeyi durdurmaz

    def test_geri_donen_farkliysa_coptekine_dokunulmaz(s):
        i = s.d.ekle('Süt al')
        s.d.sil(i)
        s.d.db.execute("update nt set metin='Başka yazı' where id=?", (i,))
        s.d.geri_al()
        s.assertEqual(s.d.not_(i)['metin'], 'Başka yazı')
        L = list((s.d.veri / 'cop').iterdir())
        s.assertTrue(len(L) == 1 and L[0].suffix == '.yedek' and 'Süt al' in L[0].read_text('utf-8'))

    def test_yarim_silmeden_kalan_ezilmez(s):
        i = s.d.ekle('Süt al')
        y, c = s.d.kok / s.d.not_(i)['yol'], s.d.veri / 'cop'
        c.mkdir(exist_ok=True)
        (c / f'{i}.md').write_text('Dışarıda yazılmış', 'utf-8')
        y.unlink()
        s.d.tara(0)
        s.assertEqual(sorted((z.suffix, 'Dışarıda' in z.read_text('utf-8')) for z in c.iterdir()), [('.md', False), ('.yedek', True)])

    def test_okunamayan_dosyanin_sesi(s):
        y = s.d.kok / 'Gelen Kutusu'
        y.mkdir(parents=True, exist_ok=True)
        (y / 'a.md').write_bytes(b'\xff\xfe\xfa')
        s.d.tara(0)
        s.assertTrue(s.d.eksik)
        (y / 'a.md').write_text('Süt al', 'utf-8')
        s.d.tara(0)
        s.assertFalse(s.d.eksik)

    def test_ayni_kimlikli_iki_dosya(s):
        for ad, m in (('A.md', 'Birinci yazı'), ('B.md', 'İkinci yazı')):
            i = s.d.ekle('geçici')
            y = s.d.kok / s.d.not_(i)['yol']
            t = y.read_text('utf-8').replace('geçici', m).replace(i, 'f' * 20)
            s.d.sil(i)
            (s.d.kok / ad).write_text(t, 'utf-8')
        s.d.tara(0)
        s.assertEqual({n['metin'] for n in s.d.notlar()}, {'Birinci yazı', 'İkinci yazı'})

    def test_geri_alma_tikanmaz(s):
        s.d.kok.mkdir(exist_ok=True)
        i = s.d.ekle('Süt al')
        s.d.tasi(i, 'Ev')
        y = s.d.kok / 'Benim.md'
        y.write_text('Kendi yazım', 'utf-8')
        s.d.tara(0)
        y.write_text('Kendi yazım değişti', 'utf-8')
        s.d.tara(0)
        s.assertEqual(s.d.geri_al(), 'yer')             # başkasının dosyası geri alma sırasına girmez
        j = s.d.ekle('Ekmek al')
        s.d.duzenle(j, 'Ekmek ve su al')
        with s.d._t():
            s.d.db.execute("update nt set metin='Başka cihazdan' where id=?", (j,))
        s.d.tasi(i, 'İş')
        s.d.geri_al()
        s.assertEqual((s.d.geri_al(), s.d.geri_al()), ('degismis', None))

    def test_kayit_kapanmazsa_geri_alinir(s):
        asil, n = s.d.db, []

        class Db:
            def __getattr__(q, a): return getattr(asil, a)

            def execute(q, x, *a):
                if x == 'commit' and not n:
                    n.append(1)
                    raise sqlite3.OperationalError('disk')
                return asil.execute(x, *a)
        s.d.db = Db()
        with s.assertRaises(sqlite3.OperationalError):
            s.d.konu_ac('Ev')
        s.assertFalse(asil.in_transaction)
        s.d.konu_ac('Bahçe')
        s.assertFalse(asil.in_transaction)
        s.d.db = asil

    def test_eski_dizin(s):
        y = GECICI / uuid.uuid4().hex[:8]
        d = Defter(y / 'n', y / 'v', 'a')
        i = d.ekle('Süt al')
        d.kapat()
        b = sqlite3.connect(y / 'v/misola.db')
        b.execute('alter table nt drop column kusku')
        b.commit()
        b.close()
        d = Defter(y / 'n', y / 'v', 'a')
        s.assertEqual((d.not_(i)['metin'], d.not_(i)['kusku']), ('Süt al', []))
        d.kusku_koy(i, [['Süt', 'Üst']])
        s.assertEqual(d.not_(i)['kusku'], [['Süt', 'Üst']])
        d.kapat()

    def test_konuya_karismaz(s):
        y = GECICI / uuid.uuid4().hex[:8]
        d = Defter(y / 'n', y / 'v', 'a')
        Y = Yer(d)
        d.konu_ac('Ses')
        i = d.ekle(ANLAMADIM)
        s.assertEqual(Y.bekleyen('Ses'), [])
        d.tasi(i, 'Ses')
        s.assertNotIn(ANLAMADIM, Y.yazilar())
        d.kapat()


class Ekran(unittest.TestCase):
    def setUp(s):
        y = GECICI / uuid.uuid4().hex
        a = U.Ayar(y / 'veri')
        a.koy(notlar=str(y / 'notlar'))
        with patch.object(U.Kisayol, 'koy', return_value=True), patch.object(U.Uygulama, '_menu_kur', lambda s: None):
            s.u = U.Uygulama(q, a, kaynak=SahteMik())
        s.z, s.d = s.u.serit, s.u.defter
        s.d.dinleyen.clear()
        s.i = s.d.ekle(ANLAMADIM, neden=dict(tur='anlasilmadi', tahmin='Elli kilo un al', sebep='gurultu'), kaynak='ses')
        s.u.ac()
        s.p, s.a = s.u.pencere, s.u.pencere.ayrinti

    def tearDown(s):
        q.processEvents()
        q.removeNativeEventFilter(s.u.kisayol)
        s.z.kapan()
        s.p.hide()
        s.p.deleteLater()
        s.d.kapat()

    def ciz(s, w):
        w.resize(max(w.width(), 480), max(w.height(), 900))
        w.render(QPixmap(w.size()))
        return [f for _, f in w.bolge]

    def test_serit(s):
        s.z.hal, s.z.git = 'dur', None
        s.u._haber('bitti', dict(id=s.i, anladi=False, sebep='gurultu'))
        s.assertEqual((s.z.bilgi['yazi'], [d[0] for d in s.z.bilgi['dugmeler']]), ('Anlayamadım, ortam gürültülü', ['Tekrar söyle', 'Sil']))

    def test_tekrar(s):
        with patch.object(s.u, 'dugme') as f:
            s.u._tekrar(s.i)
            f.assert_called_once_with('tekrar')
        yeni = s.d.ekle('Elli kilo un al')
        s.u._haber('basladi', dict(id=yeni, neden='tekrar'))
        s.u._haber('bitti', dict(id=yeni, anladi=True))
        s.assertEqual([n['id'] for n in s.d.notlar()], [yeni])

    def test_tekrar_yine_anlasilmadi(s):
        s.u.tekrar = s.i
        yeni = s.d.ekle(ANLAMADIM)
        s.u._haber('basladi', dict(id=yeni, neden='tekrar'))
        s.u._haber('bitti', dict(id=yeni, anladi=False))
        s.assertEqual(len(s.d.notlar()), 2)

    def test_tekrar_yerine_baska_not(s):
        s.u.tekrar = s.i
        yeni = s.d.ekle('Süt al')
        s.u._haber('basladi', dict(id=yeni, neden='tik'))
        s.u._haber('bitti', dict(id=yeni, anladi=True))
        s.assertEqual(len(s.d.notlar()), 2)

    def test_tekrar_araya_baska_kayit_girer(s):
        s.u.tekrar = s.i
        a, b = s.d.ekle('Elli kilo un al'), 'baska'
        s.u._haber('basladi', dict(id=a, neden='tekrar'))
        s.u._haber('basladi', dict(id=b, neden='tik'))
        s.u._haber('bitti', dict(id=a, anladi=True))
        s.assertEqual([n['id'] for n in s.d.notlar()], [a])

    def test_eski_kaydin_sonucu_yeniyi_kapatmaz(s):
        s.u._haber('basladi', dict(id='a', neden='tik'))
        s.u._haber('basladi', dict(id='b', neden='tik'))
        s.z.hal = 'dinle'
        with patch.object(s.z, 'dur') as f, patch.object(s.z, 'hata') as g:
            s.u._haber('bos', dict(id='a', neden='söz yok'))
            f.assert_not_called()
            s.u._haber('bos', dict(id='b', neden='söz yok'))
            f.assert_called_once()
            s.u._haber('bos', dict(id='b', neden='sessiz'))
            g.assert_called_once_with('Mikrofondan ses gelmiyor')

    def test_cakisan_not_silinmez(s):
        i = s.d.ekle('Süt al', 'Ev')
        s.a.ac(i)
        s.a.yazi.setPlainText('Süt ve ekmek al')
        s.d.duzenle(i, 'Başka cihazın yazısı')
        s.p.sil([i])
        s.assertEqual({n['metin'] for n in s.d.notlar('Ev')}, {'Başka cihazın yazısı', 'Süt ve ekmek al'})

    def test_konunun_tamami_aktarilir(s):
        for n in range(205):
            s.d.ekle(f'Not {n}', 'Ev')
        s.p.konu('Ev')
        with patch.object(s.u, 'aktar_menu') as f:
            s.p.konuyu_aktar()
        s.assertEqual(len(f.call_args.args[1]), 205)

    def test_ayni_soz_iki_kez(s):
        from misola.arayuz.tuval import kusku_yeri
        s.assertEqual(kusku_yeri('Ali geldi, Ali gitti', [['Ali', 'Veli']]), [])
        s.assertEqual(kusku_yeri('Ali geldi', [['Ali', 'Veli']]), [(0, 3)])

    def test_tahmini_yaz(s):
        s.u.ayar.koy(ses_sakla='hemen')
        o = s.u.ayar.veri / 'ses' / f'{s.i}.opus'
        S.opus_yaz(o, np.zeros(16000, 'f'))
        s.a.ac(s.i)
        s.assertIn(s.a._tahmini_yaz, s.ciz(s.a))
        s.a._tahmini_yaz()
        s.assertEqual((s.d.not_(s.i)['metin'], o.exists(), s.a.fark), ('Elli kilo un al', True, None))      # geri alınabilir, ses daha durur
        os.utime(o, (time.time() - 7200,) * 2)
        s.u._bakim()
        s.assertTrue(o.exists())
        s.d.db.execute('delete from gecmis')            # geri alma süresi doldu
        s.u._bakim()
        s.assertFalse(o.exists())
        o.write_bytes(b'x')
        s.u._bakim()
        s.assertTrue(o.exists())                        # yeni yazılan sese dokunulmaz
        s.assertNotIn(s.a._tahmini_yaz, s.ciz(s.a))

    def test_kusku(s):
        i = s.d.ekle('Elli kilo un al', kusku=[['Elli', 'Belli']], kaynak='ses')
        s.a.ac(i)
        s.ciz(s.a)
        s.assertEqual(len(s.a.yazi.extraSelections()), 1)
        s.a._kusku_sec('Elli', 'Belli')
        s.assertEqual((s.d.not_(i)['metin'], s.d.not_(i)['kusku'], s.a.fark), ('Belli kilo un al', [], None))
        s.ciz(s.a)
        i = s.d.ekle('Elli kilo un al', kusku=[['Elli', '']])
        s.a.ac(i)
        s.ciz(s.a)
        s.a._kusku_sec('Elli', 'Elli')
        s.assertEqual((s.d.not_(i)['metin'], s.d.not_(i)['kusku'], len(s.a.yazi.extraSelections())), ('Elli kilo un al', [], 0))

    def test_liste_cizilir(s):
        s.d.ekle('Elli kilo un al', kusku=[['Elli', 'Belli']])
        s.u._bakim()                                    # ilk taramadan sonra
        s.p.sayfalar['akis'].tazele()
        s.ciz(s.p.sayfalar['akis'])

    def test_ayarda_mikrofon(s):
        s.p.sayfa('ayarlar')
        w = s.p.sayfalar['ayarlar']
        satir = lambda: dict((a, d) for a, d, _ in w.satirlar())
        s.assertEqual(satir()['Mikrofonu dene'], 'Başla')
        s.u._haber('deneme', dict(hal='dinle', metin=''))
        s.assertIs(satir()['Mikrofonu dene'], OLCER)
        s.ciz(w)
        s.u._haber('deneme', dict(hal='iyi', metin='Merhaba'))
        s.assertEqual(satir()['Mikrofonu dene'], 'Sesin iyi geliyor: “Merhaba”')
        s.assertNotIn(S.sistem.AD + ' ses ayarını aç', satir())
        s.u._haber('deneme', dict(hal='kisik', metin=''))
        s.assertEqual(satir()['Mikrofonu dene'], 'Sesin kısık geliyor, söylediğini anlayamadım')
        s.assertIn(S.sistem.AD + ' ses ayarını aç', satir())
        s.u._haber('basladi', dict(id='x', neden='tik'))
        s.u.cekirdek.mik_hal = 'gurultu'
        s.assertEqual(satir()['Mikrofonu dene'], MIK['gurultu'])

    def test_ses_durur(s):
        with patch.object(U, 'sesleri_eskit') as f:
            s.u._bakim()
            s.assertEqual(f.call_args.kwargs['koru'], {s.i})


if __name__ == '__main__':
    unittest.main()
