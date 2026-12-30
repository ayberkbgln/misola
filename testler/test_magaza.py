"""Microsoft Store sürümü: kimlik, veri yeri, başlangıç görevi, ekran kartı kitaplıkları ve paketin kuralları. Paket kurulmaz."""
import contextlib, ctypes, io, json, os, sys, unittest
if sys.platform != 'win32':
    print('yalnız Windows')
    sys.exit()
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ortak import GECICI
from misola import ayar, magaza, yazi
from paket import magaza as uretici, paketle


class Cekirdek32:
    """Windows'un paket kimliği yanıtları."""
    def __init__(s, aile='', yol=''):
        s.GetCurrentPackageFamilyName, s.GetCurrentPackagePath = s._f(aile), s._f(yol)

    @staticmethod
    def _f(deger):
        def f(n, b):
            if not deger:
                return 15700
            yer = n._obj
            if b is None or yer.value < len(deger) + 1:
                yer.value = len(deger) + 1
                return 122
            b.value = deger
            return 0
        return f


class Kimlik(unittest.TestCase):
    AILE, YOL = 'Misola.Deneme_abc', r'C:\Program Files\WindowsApps\Misola.Deneme_1.0.0.0_x64__abc'

    def aile(s, exe, **k):
        with patch.object(ctypes.windll, 'kernel32', Cekirdek32(**k)):
            return ayar.paket_ailesi(exe)

    def test_paketin_icinden(s):
        s.assertEqual(s.aile(s.YOL + r'\Misola.exe', aile=s.AILE, yol=s.YOL), s.AILE)

    def test_kurulu_surumu_paketli_program_acti(s):
        """Windows Terminal'den açılan Misola, Terminal'in kimliğini taşır ama mağaza sürümü değildir."""
        s.assertEqual(s.aile(r'C:\Users\a\AppData\Local\Programs\Misola\Misola.exe', aile=s.AILE, yol=s.YOL), '')
        s.assertEqual(s.aile(s.YOL + r'2\Misola.exe', aile=s.AILE, yol=s.YOL), '')

    def test_paketsiz(s):
        s.assertEqual(s.aile(r'C:\Misola\Misola.exe'), '')
        s.assertFalse(ayar.MAGAZA)

    def test_veri_iki_surumde_ayri(s):
        a, b = ayar.veri_yeri(r'C:\yerel', ''), ayar.veri_yeri(r'C:\yerel', s.AILE)
        s.assertEqual(a, Path(r'C:\yerel\Misola'))
        s.assertEqual(b, Path(r'C:\yerel\Packages') / s.AILE / 'LocalState')

    def test_oteki_surumun_klasoru(s):
        k = GECICI / 'yerel'
        for y, notlar in ((k / 'Misola/ayar.json', 'A'), (k / 'Packages' / s.AILE / 'LocalState/ayar.json', 'B')):
            y.parent.mkdir(parents=True)
            y.write_text(json.dumps(dict(notlar=str(k / notlar))), 'utf-8')
        with patch.dict(os.environ, LOCALAPPDATA=str(k)):
            s.assertFalse(ayar.iki_surum(s.AILE))
            klasik, store = ayar.belgeler() / 'Misola Notları', ayar.belgeler() / 'Misola Notları (Store)'      # kurulunca açacakları klasör
            s.assertEqual(list(ayar.oteki_notlar(s.AILE)), [klasik, k / 'A'])      # kaldırılıp yeniden kurulursa eski klasörüne döner
            y = k / 'Programs/Misola/Misola.exe'
            y.parent.mkdir(parents=True)
            y.write_bytes(b'x')
            s.assertTrue(ayar.iki_surum(s.AILE))
            s.assertFalse(ayar.iki_surum(''))
            s.assertEqual(list(ayar.oteki_notlar(s.AILE)), [klasik, k / 'A'])
            s.assertEqual(list(ayar.oteki_notlar('')), [store, k / 'B'])
            (k / 'Packages' / s.AILE / 'LocalState/ayar.json').write_text('{', 'utf-8')
            s.assertEqual(list(ayar.oteki_notlar('')), [store])
        for a, b, r in (('A', 'A', True), ('A', 'a/alt', True), ('A/alt', 'A', True), ('A', 'AB', False)):
            s.assertIs(ayar.ic_ice(k / a, k / b), r)

    def test_magazada_kendini_denemez(s):
        """Deneme sahte not ekler, kasa kurar. Mağaza sürümünde MISOLA_VERI silindiği için gerçek notlarda çalışırdı."""
        from misola.sina import sina
        with patch.dict(os.environ), patch.object(ayar, 'Ayar', Mock(side_effect=AssertionError)):
            os.environ.pop('MISOLA_VERI', None)
            s.assertEqual(sina('yok.wav', str(GECICI / 'sonuc.json')), 2)

    def test_gunluk_yazilamadi(s):
        with patch.object(sys, 'stderr', Mock(write=Mock(side_effect=OSError(28, 'dolu')), isatty=lambda: False)):
            try:
                raise ValueError
            except ValueError:
                ayar.hata_yaz()

    def test_gunlukte_not_icerigi_yok(s):
        with contextlib.redirect_stderr(io.StringIO()) as g:
            try:
                open(GECICI / 'yok' / ('dok' + 'tora gideceğim.md'))
            except OSError:
                ayar.hata_yaz()
        s.assertIn('FileNotFoundError', g.getvalue())
        s.assertNotIn('doktora', g.getvalue())


class Acilis(unittest.TestCase):
    """Sahte StartupTask: request_enable_async, kullanıcı kapattıysa hâli değiştirmez."""
    def setUp(s):
        try:
            from winrt.windows.applicationmodel import StartupTaskState
        except ImportError:
            s.skipTest('winrt kurulu değil')
        s.D = StartupTaskState
        s.gorev = SimpleNamespace(state=s.D.DISABLED)

        def ac():
            if s.gorev.state == s.D.DISABLED:
                s.gorev.state = s.D.ENABLED
            return SimpleNamespace(get=lambda: s.gorev.state)

        def kapat():
            if s.gorev.state == s.D.ENABLED:
                s.gorev.state = s.D.DISABLED
        s.gorev.request_enable_async, s.gorev.disable = ac, kapat
        s.istenen = []
        sahte = SimpleNamespace(get_async=lambda ad: s.istenen.append(ad) or SimpleNamespace(get=lambda: s.gorev))
        for p in (patch('winrt.windows.applicationmodel.StartupTask', sahte), patch.object(ayar, 'MAGAZA', 'x')):
            p.start()
            s.addCleanup(p.stop)

    def test_ac_kapat(s):
        s.assertIs(ayar.acilista(), False)
        s.assertIs(ayar.acilista(True), True)
        s.assertIs(ayar.acilista(), True)
        s.assertIs(ayar.acilista(False), False)
        s.assertEqual(set(s.istenen), {'Misola'})

    def test_kullanici_kapatti(s):
        s.gorev.state = s.D.DISABLED_BY_USER
        s.assertIs(ayar.acilista(True), False)

    def test_kurum_acik_tutuyor(s):
        s.gorev.state = s.D.ENABLED_BY_POLICY
        s.assertIs(ayar.acilista(False), True)

    def test_kayit_defterine_dokunulmaz(s):
        with patch('misola.sistem.windows.winreg', Mock(side_effect=AssertionError)) as w:
            ayar.acilista(True)
            ayar.acilista(False)
            s.assertEqual(w.mock_calls, [])

    def test_windows_yanit_vermedi(s):
        def patla(ad):
            raise OSError('yok')
        with patch('winrt.windows.applicationmodel.StartupTask', SimpleNamespace(get_async=patla)), patch.object(sys, 'stderr', None):
            s.assertIsNone(ayar.acilista())              # kapalı sanılmaz

    def test_kim_acti(s):
        from winrt.windows.applicationmodel.activation import ActivationKind as A
        for kind, r in ((A.STARTUP_TASK, True), (A.LAUNCH, False)):
            with patch('winrt.windows.applicationmodel.AppInstance', SimpleNamespace(get_activated_event_args=lambda: SimpleNamespace(kind=kind))):
                s.assertIs(magaza.kendi_acildi(), r)
        with patch('winrt.windows.applicationmodel.AppInstance', SimpleNamespace(get_activated_event_args=lambda: None)):
            s.assertIs(magaza.kendi_acildi(), False)


class Kart(unittest.TestCase):
    def test_sira_ve_tam_yol(s):
        L = []
        with patch.object(ctypes, 'WinDLL', L.append):
            s.assertTrue(yazi.kart_yukle(Path('C:/k')))
        s.assertEqual(L, ['nvcuda.dll', str(Path('C:/k/cublasLt64_12.dll')), str(Path('C:/k/cublas64_12.dll'))])

    def test_surucu_yok(s):
        L = []

        def yukle(y):
            L.append(y)
            raise OSError
        with patch.object(ctypes, 'WinDLL', yukle):
            s.assertFalse(yazi.kart_yukle(Path('C:/k')))
        s.assertEqual(L, ['nvcuda.dll'])                # 0,8 GB'lık kitaplık boşuna yüklenmez


class Paket(unittest.TestCase):
    def ornek(s):
        import kurucu
        b = {ad: len(v) for ad, v in kurucu.ornek().items()}
        b.update({yer: boy for yer, _, boy, _ in uretici.agirlar()})
        return b | {ad: 9 for ad in ('AppxManifest.xml', 'resources.pri', *('_internal/' + a for a in uretici.CALISMA), *('Resimler/' + a for a in uretici.resim_adlari()))}

    def test_tamam(s):
        uretici.icerik(s.ornek())

    def test_eksik_ya_da_fazla(s):
        for ad in ('_internal/motor/modeller/whisper-turbo/model.bin', '_internal/motor/nvidia/cublas/bin/cublasLt64_12.dll', '_internal/ad-duyma/model/melspectrogram.onnx',
                   'AppxManifest.xml', 'resources.pri', 'Misola.exe', '_internal/anlam/konular.npz', '_internal/lisanslar/LICENSE',
                   '_internal/lisanslar/pyside6-essentials/LGPL-3.0.txt', '_internal/lisanslar/modeller/MIT.txt',
                   '_internal/PySide6/Qt6Core.dll', '_internal/' + uretici.CALISMA[-1], 'Resimler/Kare44.targetsize-16_altform-unplated.png'):
            b = s.ornek()
            del b[ad]
            with s.subTest(eksik=ad), s.assertRaises(ValueError):
                uretici.icerik(b)
        for ad in ('Kaldir.exe', 'indirilecek.txt', 'resources.scale-200.pri', '_internal/motor/modeller/baska/model.bin', '_internal/nvidia/x.dll', '_internal/' + 'u' * 170,
                   '_internal/misola.db', '_internal/baska.exe', '_internal/google.json', '_internal/yazı.txt', 'Resimler/yanlis.png', 'indir.py'):
            with s.subTest(fazla=ad), s.assertRaises(ValueError):
                uretici.icerik(s.ornek() | {ad: 1})
        with s.assertRaises(ValueError):
            uretici.icerik(s.ornek() | {'_internal/motor/modeller/whisper-small/model.bin': 5})

    def test_simge_boylari(s):
        a = uretici.resim_adlari()                      # Microsoft yarımı yukarı yuvarlar
        s.assertEqual([a[f'{y}.png'][:2] for y in ('StoreLogo.scale-125', 'Kare71.scale-150', 'Kare44.scale-100', 'Genis310.scale-125')], [(63, 63), (107, 107), (44, 44), (388, 188)])

    def test_eski_derleme_girmez(s):
        g = GECICI / 'derleme'
        exe = g / 'dist/Misola/Misola.exe'
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b'x')
        ozet = dict(kaynak=paketle.ozetler(paketle.KOK, paketle.KAYNAKLAR), cikan=paketle.ozetler(exe.parent))
        s.assertIn('misola/ayar.py', ozet['kaynak'])

        def yaz(**k):
            (g / 'derleme.json').write_text(json.dumps(ozet | k), 'utf-8')
        yaz()
        s.assertEqual(list(uretici.taze(g)), ['Misola.exe'])
        yaz(kaynak=ozet['kaynak'] | {'misola/ayar.py': 'eski'})
        s.assertRaisesRegex(ValueError, 'kaynak.*ayar.py', uretici.taze, g)
        yaz()
        (exe.parent / 'fazla.txt').write_text('x')
        s.assertRaisesRegex(ValueError, 'çıkan dosya.*fazla', uretici.taze, g)
        (exe.parent / 'fazla.txt').unlink()
        exe.write_bytes(b'abc')
        s.assertRaisesRegex(ValueError, 'çıkan dosya.*Misola.exe', uretici.taze, g)
        uretici._aynen(ozet['cikan'], ozet['cikan'] | {'Kaldir.exe': 'x'})
        s.assertRaisesRegex(ValueError, 'hazirla', uretici._aynen, ozet['cikan'], {'Misola.exe': 'yeni derleme'})

    def paketle_(s, yap=lambda d: None):
        """makeappx yerine düz zip."""
        import zipfile
        g = GECICI / 'paket'
        d = g / 'magaza'
        (d / 'alt').mkdir(parents=True, exist_ok=True)
        (d / 'AppxManifest.xml').write_text(uretici.bildirim(uretici.DENEME), 'utf-8')
        (d / 'alt/a b.txt').write_text('içerik', 'utf-8')
        (g / 'magaza-ozet.json').write_text(json.dumps({y.relative_to(d).as_posix(): uretici.indir.ozet(y) for y in d.rglob('*') if y.is_file()}))
        yap(d)

        def pack(a, **k):
            with zipfile.ZipFile(a[-1], 'w') as z:
                for y in d.rglob('*'):
                    if y.is_file():
                        z.write(y, y.relative_to(d).as_posix().replace(' ', '%20'))
                z.writestr('AppxBlockMap.xml', 'x')
        with patch.object(uretici, 'icerik', lambda b: None), patch.object(uretici, 'taze', lambda g: {}), patch.object(uretici, 'agirlar', lambda: ()), patch.object(uretici, 'arac', str), \
                patch.object(uretici, 'KIMLIK', GECICI / 'yok.json'), patch.object(uretici.subprocess, 'run', pack), contextlib.redirect_stdout(io.StringIO()):
            return uretici.paket(g)

    def test_paketin_ici_bayt_bayt(s):
        s.assertEqual(s.paketle_().name, 'Misola-Store-deneme.msix')
        with s.assertRaisesRegex(ValueError, 'aynı değil'):       # boyu aynı, içi başka
            s.paketle_(lambda d: (d / 'alt/a b.txt').write_text('icerik!', 'utf-8'))
        s.assertFalse((GECICI / 'paket/Misola-Store-deneme.msix').exists())
        with s.assertRaisesRegex(ValueError, 'Kimlik ya da sürüm'):
            s.paketle_(lambda d: (d / 'AppxManifest.xml').write_text(uretici.bildirim(dict(uretici.DENEME, ad='12345Ad.Misola')), 'utf-8'))

    def test_bildirim(s):
        k = dict(ad='12345Ad.Misola', yayinci='CN=0A&B', yayinci_adi='Bir "Ad"')
        r = ET.fromstring(uretici.bildirim(k, '1.2.3').encode())
        a = '{http://schemas.microsoft.com/appx/manifest/foundation/windows10}'
        i = r.find(a + 'Identity')
        s.assertEqual((i.get('Name'), i.get('Publisher'), i.get('Version')), (k['ad'], k['yayinci'], '1.2.3.0'))
        s.assertEqual(r.find(f'{a}Properties/{a}PublisherDisplayName').text, k['yayinci_adi'])
        s.assertEqual({q.get('Name') for q in r.find(a + 'Capabilities')}, {'runFullTrust', 'microphone'})      # internet izni istenmiyor
        for kotu in ('0.1.7', '1.0', '1.0.0.1'):
            with s.assertRaises(ValueError):
                uretici.bildirim(k, kotu)

    def test_kimlik_dosyasi(s):
        y = GECICI / 'magaza.json'
        with patch.object(uretici, 'KIMLIK', y):
            s.assertEqual(uretici.kimlik(), (uretici.DENEME, False))
            iyi = dict(ad='12345Ad.Misola', yayinci='CN=0A', yayinci_adi='Ad')
            y.write_text(json.dumps(iyi))
            s.assertEqual(uretici.kimlik(), (iyi, True))
            for kotu in (iyi | {'yayinci': '0A'}, iyi | {'ad': 'ş'}, iyi | {'yayinci_adi': ' '}, {'ad': 'x'}, uretici.DENEME, iyi | {'ad': 'Misola.Deneme'}, iyi | {'ad': '12345Ad.Baska'}, iyi | {'ad': 'Misola' + 'a' * 50}):      # büyük küçük harf fark etmez
                y.write_text(json.dumps(kotu))
                with s.assertRaises(ValueError):
                    uretici.kimlik()


if __name__ == '__main__':
    unittest.main()
