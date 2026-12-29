"""Pencere, şerit ve açılış, gerçek ses ve kısayol olmadan."""
import os, sqlite3, threading, time, unittest, uuid
from pathlib import Path
from unittest.mock import Mock, patch
from ortak import GECICI
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtWidgets import QApplication
from misola import uygulama as U
from misola.defter import Degismis

q = QApplication.instance() or QApplication([])


class T(unittest.TestCase):
    def test_kurulum_notu_kesmez(s):
        """Not söylenirken gelen kapatma isteği boşa düşer, sonradan da kapatmaz."""
        q, u = Mock(), Mock()
        u.cekirdek.kayit = object()
        U.kapan(q, u)
        q.quit.assert_not_called()
        u.cekirdek.kayit = None
        U.kapan(q, u)
        q.quit.assert_called_once()

    def setUp(s):
        s.y = GECICI / uuid.uuid4().hex
        a = U.Ayar(s.y / 'veri')
        a.koy(notlar=str(s.y / 'notlar'))
        with patch.object(U.Kisayol, 'koy', return_value=True), patch.object(U.Uygulama, '_menu_kur', lambda s: None):
            s.u = U.Uygulama(q, a, kaynak=object())
        s.z, s.d = s.u.serit, s.u.defter
        s.d.dinleyen.clear()
        s.i, s.j = s.d.ekle('elma'), s.d.ekle('armut')
        s.u.ac()
        s.p = s.u.pencere
        s.a = s.p.ayrinti

    def tearDown(s):
        q.processEvents()
        q.removeNativeEventFilter(s.u.kisayol)
        s.z.kapan()
        s.p.hide()
        s.p.deleteLater()
        s.d.kapat()

    def bekle(s, f):
        son = time.monotonic() + 5
        while not f() and time.monotonic() < son:
            q.processEvents()
            time.sleep(.01)
        s.assertTrue(f())

    def yaz(s):
        s.a.ac(s.i)
        s.a.yazi.setPlainText('taslak')

    def test_sil_geri_al(s):
        s.yaz()
        s.p.sil([s.i])
        s.assertTrue(s.a.isHidden())
        s.p.bildir.g()
        s.assertEqual(s.d.not_(s.i)['metin'], 'taslak')

    def test_baska_not(s):
        s.yaz()
        s.p.sil([s.j])
        s.assertTrue(s.a.isVisible())
        s.assertEqual(s.d.not_(s.i)['metin'], 'taslak')

    def test_disk_dolu(s):
        s.yaz()
        with patch.object(s.d, 'duzenle', side_effect=OSError()), patch.object(s.u.cekirdek, 'olay') as olay:
            s.p.sil([s.j])
            olay.assert_called_once()
            s.assertEqual(olay.call_args.args, ('hata',))
        s.assertEqual(len(s.d.notlar()), 2)
        s.assertTrue(s.a.isVisible())

    def test_secim(s):
        s.p.ara.setText('ar')
        s.p.sayfalar['ara'].secili.add(s.j)
        s.p.secim_degisti()
        s.p.ara.setText('elma')
        s.assertFalse(s.p.secili())
        s.assertTrue(s.p.secim.isHidden())

    def test_tazele(s):
        for ad in ('akis', 'konu', 'ara'):
            with s.subTest(ad=ad):
                i = s.d.ekle('kiraz')
                if ad == 'konu':
                    s.p.konu(U.KUTU)
                elif ad == 'ara':
                    s.p.ara.setText('kiraz')
                s.p.sayfalar[ad].secili.add(i)
                s.d.sil(i)
                s.p.tazele()
                s.assertFalse(s.p.secili())

    def test_silinmis(s):
        s.yaz()
        s.d.sil(s.i)
        s.a.tazele()
        s.assertCountEqual([n['metin'] for n in s.d.notlar()], ['armut', 'taslak'])
        s.assertTrue(s.p.bildir.isVisible())

    def test_yok(s):
        s.yaz()
        asil = s.d.not_
        def oku(i):
            if i == s.i:
                raise KeyError(i)
            return asil(i)
        with patch.object(s.d, 'not_', oku), patch.object(s.d, 'duzenle', side_effect=Degismis(s.i)):
            s.a.tazele()
        s.assertIn('taslak', [n['metin'] for n in s.d.notlar()])

    def test_kurtarilamadi(s):
        s.yaz()
        with patch.object(s.d, 'duzenle', side_effect=Degismis(s.i)), patch.object(s.d, 'ekle', side_effect=sqlite3.OperationalError()), patch.object(s.u.cekirdek, 'olay') as olay:
            s.a.kapan()
            s.a.ac(s.j)
            s.p.close()
            olay.assert_called_once()
        s.assertTrue(s.a.isVisible())
        s.assertEqual(s.a.yazi.toPlainText(), 'taslak')

    def test_klasor(s):
        eski = s.d.kok
        y = s.y / 'dosya'
        y.touch()
        s.assertIs(s.u.klasor_degis(str(y)), False)
        s.assertTrue(s.p.bildir.isVisible())
        s.assertEqual(s.d.kok, eski)
        s.assertEqual(U.Ayar(s.u.ayar.veri)['notlar'], str(eski))
        with patch.object(U, 'oteki_notlar', lambda: [s.y / 'yeni']):
            s.assertIs(s.u.klasor_degis(str(s.y / 'yeni/alt')), False)      # öteki sürümün klasörü
        s.assertIs(s.u.klasor_degis(str(s.y / 'yeni')), True)
        s.assertEqual(len(list(s.d.kok.rglob('*.md'))), 2)

    def test_ayar_yazilamadi(s):
        eski = s.d.kok
        with patch('misola.ayar.yaz', side_effect=OSError()):
            s.assertFalse(s.u.klasor_degis(str(s.y / 'yeni')))
        s.assertEqual(s.d.kok, eski)
        s.assertEqual(s.d.bilgi('kok'), str(eski))
        s.assertEqual(s.u.ayar['notlar'], str(eski))

    def test_grup(s):
        s.u.grup = s.i, s.d.tasi([s.i, s.j], 'Meyve')
        with patch.object(s.d, 'geri_al', return_value='degismis'):
            s.u._geri_al(s.i)
        s.assertEqual(s.z.hal, 'hata')
        s.assertEqual({n['konu'] for n in s.d.notlar()}, {'Meyve'})

    def test_kilit(s):
        k = U._kilit(s.y)
        s.assertTrue(k.tryLock(0))
        s.assertFalse(U._kilit(s.y).tryLock(0))
        k.unlock()
        s.assertTrue(U._kilit(s.y).tryLock(0))

    def test_kayip(s):
        s.d.kayip = [s.i, s.j]
        s.u._tazele()
        s.p._kac()
        s.u._tazele()
        s.assertTrue(s.p.kasa.isHidden())
        s.p.close()
        s.u.ac()
        s.assertTrue(s.p.kasa.isVisible())
        s.p.kasa.goster('anahtar')
        s.p._kac()
        s.assertTrue(s.p.kasa.isHidden())

    def test_anlam(s):
        for baglan in (True, False):
            with s.subTest(baglan=baglan):
                a = s.u.anlam
                a.yol.write_bytes(b'iyi')
                db = Mock()
                hata = sqlite3.OperationalError('kilitli')
                db.execute.side_effect = [None, []] if baglan else [hata, None, []]
                a.yazilar = lambda: []
                a.bitti.clear()
                with patch.object(sqlite3, 'connect', side_effect=[hata if baglan else db, db]), patch.object(a.bitti, 'wait') as bekle, patch.object(a.uyan, 'wait', side_effect=lambda t: a.bitti.set()):
                    a._dongu()
                    bekle.assert_called()
                s.assertEqual(a.yol.read_bytes(), b'iyi')

    def test_acilista_baslama(s):
        """Mağaza sürümünde Windows geç yanıt verir: pencere beklemez, bilmediğini kapalı göstermez."""
        from misola.arayuz import ayarlar as A
        a = s.p.sayfalar['ayarlar']
        satir = lambda: next(d for ad, d, _ in a.satirlar() if ad == 'Bilgisayar açılınca başla')
        bekle, yanit = threading.Event(), [False]
        with patch.object(A, 'KURULU', True), patch.object(A, 'MAGAZA', 'x'), patch.object(A, 'acilista', lambda ac: bekle.wait(5) and yanit[0]), patch.object(A.sistem, 'acilis_ayari') as ac:
            a.tazele()
            s.assertEqual(satir(), 'Windows’a soruyorum')
            bekle.set()
            s.bekle(lambda: a.acilis is False)
            s.assertIs(satir(), False)
            a._acilis_sor(True)                         # kullanıcı Görev Yöneticisi'nden kapatmış
            s.bekle(lambda: ac.called)
            ac.assert_called_once_with()

    def test_acilista_soru(s):
        s.u.cekirdek.olay('sor', id='bir', metin='ilk')
        s.u.cekirdek.olay('sor', id='iki', metin='ikinci')
        q.processEvents()
        s.assertEqual(s.z.bilgi['id'], 'bir')
        s.z.dinle()
        s.z.toplan()
        s.u._haber('sor', dict(id='üç', metin='son'))
        s.assertEqual(s.z.bilgi['id'], 'bir')

    def test_sira(s):
        c = s.u.cekirdek
        c.kayit = object()
        s.z.dinle()
        for i in ('bir', 'iki'):
            c.olay('sor', id=i, metin=i)
        q.processEvents()
        s.assertTrue(s.z.dinliyor)
        c.kayit = None
        c.olay('bos', neden='ses yok')
        q.processEvents()
        s.assertEqual(s.z.bilgi['id'], 'bir')
        c.olay('sor', id='üç', metin='üç')
        q.processEvents()
        s.assertEqual(s.z.bilgi['id'], 'bir')
        s.z._sure_doldu()
        q.processEvents()
        s.assertEqual(c.is_.get_nowait(), ('sakla', 'bir', False))
        s.assertEqual(s.z.bilgi['id'], 'iki')
        s.z.sakla.emit('iki', True)
        s.z.dur()
        q.processEvents()
        s.assertEqual(s.z.bilgi['id'], 'üç')


if __name__ == '__main__':
    unittest.main()
