"""Google Drive'a bağlanma penceresi, gerçek ağ ve tarayıcı olmadan. MISOLA_RESIM verilirse pencerenin resmini oraya kaydeder."""
import os, time, unittest, uuid
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from ortak import GECICI
from PySide6.QtWidgets import QApplication
from test_drive import Bulut
from misola import drive as D, esit as E, uygulama as U
from misola.arayuz.ortak import yazitipleri
from misola.yer import Giris

q = QApplication.instance() or QApplication([])
yazitipleri()


class T(unittest.TestCase):
    def setUp(s):
        s.kok, s.b, s.L = GECICI / uuid.uuid4().hex, Bulut(), []
        s.tarayici = lambda: dict(grant_type='authorization_code', code='x', redirect_uri='http://127.0.0.1/', code_verifier='y')
        for h, ad, v in ((D, 'KIMLIK', 'test'), (D, '_tarayici', lambda iptal, acici: s.tarayici())):
            p = patch.object(h, ad, v)
            p.start()
            s.addCleanup(p.stop)

    def cihaz(s, ad):
        a = U.Ayar(s.kok / ad / 'veri')
        a.koy(notlar=str(s.kok / ad / 'notlar'))
        with patch.object(U.Kisayol, 'koy', return_value=True), patch.object(U.Uygulama, '_menu_kur', lambda s: None):
            u = U.Uygulama(q, a, kaynak=object())
        u.drive.istek = s.b
        u.ac()
        u.pencere.sayfa('ayarlar')

        def kapat():
            u.esles.dur()
            u.esit.dur()
            q.processEvents()
            q.removeNativeEventFilter(u.kisayol)
            u.serit.kapan()
            u.pencere.hide()
            u.pencere.deleteLater()
            time.sleep(.05)
            u.defter.kapat()
        s.addCleanup(kapat)
        return u

    def bekle(s, f, sn=12):
        son = time.monotonic() + sn
        while not f() and time.monotonic() < son:
            q.processEvents()
            time.sleep(.01)
        s.assertTrue(f())

    def resim(s, u, ad):
        if y := os.environ.get('MISOLA_RESIM'):
            u.pencere.resize(1280, 800)
            q.processEvents()
            c = u.pencere.yigin.currentWidget().verticalScrollBar()
            c.setValue(c.maximum() * 2 // 3)
            q.processEvents()
            u.pencere.grab().save(f'{y}/{ad}.png')

    def satir(s, u, ad):
        return next((d, f) for a, d, f in u.esit_satirlari(None) if a == ad)

    def test_ilk_ve_ikinci_cihaz(s):
        a, b = s.cihaz('a'), s.cihaz('b')
        i = a.defter.ekle('çatı için usta ara')
        s.resim(a, 'ayarlar-once')
        s.satir(a, 'Cihazlarınla eşitle')[1]()
        s.bekle(lambda: a.pencere.kasa.isVisible())
        k = a.pencere.kasa
        s.assertEqual((k.kod, k.anahtar), (E.kod_a(a.esit.ham), a.esit.anahtar()))
        s.assertEqual(a.ayar['esit']['tur'], 'drive')
        s.resim(a, 'cihaz-ekle')
        k.hide()
        s.assertEqual(a.esit.tur(), 'tamam')
        s.resim(a, 'ayarlar-sonra')
        # İkinci bilgisayar kodu gösterir, telefon gibi yanıtlarız
        b.esles.ac()
        s.bekle(lambda: b.pencere.kasa.isVisible())
        s.resim(b, 'kodu-okut')
        _, sid, anahtar = E.kod_oku(b.pencere.kasa.kod)
        E.cevapla(a.drive, a.esit.kasa, a.esit.ham, sid, anahtar)
        s.bekle(lambda: b.pencere.kasa.isHidden())
        s.assertFalse(b.esles.suruyor)
        s.assertEqual(b.esit.tur(), 'tamam')
        s.assertEqual(b.defter.not_(i)['metin'], 'çatı için usta ara')
        s.assertTrue(b.drive.dosya.exists())
        # Bağlantıyı kesmek ötekini etkilemez
        s.satir(b, 'Cihazlarınla eşitle')[1]()
        s.assertFalse(b.drive.dosya.exists())
        s.assertFalse(b.ayar['esit']['acik'])
        a.defter.ekle('yeni')
        s.assertEqual(a.esit.tur(), 'tamam')
        # Yeniden bağlanınca kod istemez
        b.esles.ac()
        s.bekle(lambda: b.ayar['esit']['acik'])
        s.bekle(lambda: not b.esles.suruyor)
        s.assertFalse(b.pencere.kasa.isVisible())

    def test_anahtar_ve_vazgec(s):
        a, b = s.cihaz('a'), s.cihaz('b')
        a.esles.ac()
        s.bekle(lambda: a.pencere.kasa.isVisible())
        a.pencere.kasa.hide()
        s.assertTrue(a.ayar['esit']['acik'])            # kurulduktan sonra kapatmak bağlantıyı kesmez
        b.esles.ac()
        k = b.pencere.kasa
        s.bekle(lambda: k.isVisible())
        b.pencere._kac()
        s.assertTrue(k.isHidden())
        s.assertFalse(b.esles.suruyor or b.drive.dosya.exists() or b.ayar['esit']['acik'])
        b.esles.ac()
        s.bekle(lambda: k.isVisible())
        k.alan.setText('AAAA')
        k._bagla()
        s.assertIn('yanlış yazılmış', k.hata)
        k.alan.setText(E.anahtar_yaz(bytes(16)))
        k._bagla()
        s.bekle(lambda: 'kasanın değil' in k.hata)
        s.assertTrue(k.isVisible())
        k.alan.setText(a.esit.anahtar())
        k._bagla()
        s.bekle(lambda: k.isHidden())
        s.assertTrue(b.ayar['esit']['acik'])
        s.assertEqual(b.esit.kasa, a.esit.kasa)

    def test_ilk_baglanan_kazanir(s):
        """Telefon kodu okuttuktan sonra, daha haberi pencereye gelmeden yazılan başka anahtar ya da Vazgeç bağlantıyı bozmaz."""
        a, b, c = s.cihaz('a'), s.cihaz('b'), s.cihaz('c')
        a.drive.giris()
        a.esit.kur_yer(a.drive)
        ilk = {k: v for k, v in s.b.veri.items()}
        s.b.veri.clear()
        c.drive.giris()
        ikinci = c.esit.kur_yer(c.drive)
        s.b.veri.update(ilk)
        for deneme in ('anahtar', 'vazgec'):
            b.esles.ac()
            s.bekle(lambda: b.pencere.kasa.isVisible())
            _, sid, k = E.kod_oku(b.pencere.kasa.kod)
            E.cevapla(a.drive, a.esit.kasa, a.esit.ham, sid, k)
            son = time.monotonic() + 8
            while not b.ayar['esit']['acik'] and time.monotonic() < son:
                time.sleep(.01)                         # olaylar işlenmiyor: bağlandı haberi sırada bekliyor
            if deneme == 'anahtar':
                b.esles.anahtar(ikinci)
                time.sleep(.3)
            else:
                b.pencere._kac()
            s.bekle(lambda: b.pencere.kasa.isHidden() and not b.esles.suruyor)
            s.assertEqual(b.esit.kasa, a.esit.kasa)
            s.assertTrue(b.drive.dosya.exists() and b.ayar['esit']['acik'])
            b.esles.kes()
            b.esit.dosya.unlink()

    def test_ikinci_kasanin_sakli_anahtari(s):
        """Drive'da iki kasa kalmışsa yeniden bağlanan cihaz kendi eski kasasına dönmez, ilkinin kodunu bekler."""
        a, b = s.cihaz('a'), s.cihaz('b')
        a.drive.giris()
        a.esit.kur_yer(a.drive)
        ilk = dict(s.b.veri)
        s.b.veri.clear()
        b.drive.giris()
        b.esit.kur_yer(b.drive)
        s.b.veri = {**ilk, **s.b.veri}
        b.esles.kes()
        b.esles.ac()
        s.bekle(lambda: b.pencere.kasa.isVisible())
        s.assertTrue(b.pencere.kasa.kod and b.esit.sakli())

    def test_baska_hesaba_yeniden_giris(s):
        a = s.cihaz('a')
        a.esles.ac()
        s.bekle(lambda: a.pencere.kasa.isVisible())
        a.pencere.kasa.hide()
        a.drive.istek = Bulut()
        with patch.object(a.pencere.bildir, 'goster') as g:
            a.esles.ac()
            s.bekle(lambda: g.called)
            g.assert_called_once_with('Bu Google hesabında notların yok')
        s.assertFalse(a.drive.istek.veri)
        s.assertEqual(a.esit.tur(), 'kasa')
        s.assertEqual(s.satir(a, 'Durum')[1], a.esles.ac)

    def test_anahtar_okunamazken_yeniden_giris(s):
        """Bağlıyken anahtar dosyası okunamıyor: yeniden giriş başka hesapta sessizce yeni kasa açmaz."""
        a = s.cihaz('a')
        a.esles.ac()
        s.bekle(lambda: a.pencere.kasa.isVisible())
        a.pencere.kasa.hide()
        a.drive.istek = Bulut()
        a.esit.dosya.unlink()
        with patch.object(a.pencere.bildir, 'goster') as g:
            a.esles.ac()
            s.bekle(lambda: g.called)
        s.assertIn('Anahtar', g.call_args[0][0])
        s.assertFalse(a.drive.istek.veri)

    def test_klasor(s):
        """Klasör geç açılsa da pencere beklemez; yarım kalan kurulum aynı klasör seçilince sürer; yanlış anahtar panelde kalır."""
        a, b = s.cihaz('a'), s.cihaz('b')
        y = s.kok / 'bulut'
        with patch.object(a.esit, '_bagla', side_effect=OSError), patch.object(a.pencere.bildir, 'goster') as g:
            a.esit_bagla(str(y))
            s.bekle(lambda: 'Bu klasöre yazılamıyor' in str(g.call_args))
        asil, k = E.KlasorYeri.liste, a.pencere.kasa
        def gec(yer):
            time.sleep(.5)
            return asil(yer)
        with patch.object(E.KlasorYeri, 'liste', gec):
            t = time.monotonic()
            a.esit_bagla(str(y))
            s.assertLess(time.monotonic() - t, .3)
            s.bekle(lambda: k.isVisible())
        s.assertEqual((k.anahtar, k.kod), (a.esit.anahtar(), None))
        k = b.pencere.kasa
        b.esit_bagla(str(y))
        s.bekle(lambda: k.isVisible())
        k.alan.setText(E.anahtar_yaz(bytes(16)))
        k._bagla()
        s.bekle(lambda: 'kasanın değil' in k.hata)
        s.assertTrue(k.isVisible())
        k.alan.setText(a.esit.anahtar())
        k._bagla()
        s.bekle(lambda: k.isHidden())
        s.assertEqual((b.esit.kasa, b.ayar['esit']['tur']), (a.esit.kasa, 'klasor'))

    def test_giris_olmazsa(s):
        a = s.cihaz('a')
        s.tarayici = lambda: (_ for _ in ()).throw(Giris())
        with patch.object(a.pencere.bildir, 'goster') as g:
            a.esles.ac()
            s.assertEqual(s.satir(a, 'Cihazlarınla eşitle')[0], 'Tarayıcıda bekliyor')
            s.bekle(lambda: g.called)
            g.assert_called_once_with('Google ile bağlanamadım')
        s.assertFalse(a.esles.suruyor)
        with patch.object(D, 'KIMLIK', ''):
            s.assertEqual([x[0] for x in a.esit_satirlari(None)], ['Cihazların arasında eşitle'])


if __name__ == '__main__':
    unittest.main()
