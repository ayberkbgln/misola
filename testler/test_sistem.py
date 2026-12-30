"""Bilgisayara bağlı işler. Windows'ta da Mac'te de koşar, ses çalmaz, pencere açmaz, anahtar zincirine yazmaz."""
import ast, ctypes, os, unittest, uuid
from pathlib import Path
from unittest.mock import patch

from ortak import GECICI
from misola import sistem

KOK = Path(sistem.__file__).parent


class T(unittest.TestCase):
    def setUp(s):
        s.k = GECICI / uuid.uuid4().hex
        s.k.mkdir()

    def test_iki_taraf_ayni_adlari_verir(s):
        def adlar(y):
            for a in ast.parse((KOK / f'{y}.py').read_text('utf-8')).body:
                if isinstance(a, ast.Assign) and getattr(a.targets[0], 'id', '') == '__all__':
                    return set(ast.literal_eval(a.value))
        s.assertEqual(adlar('mac'), adlar('windows'))
        s.assertEqual([a for a in adlar('mac') if not hasattr(sistem, a)], [])

    def test_yardimci_surec_ikinci_misola_acmaz(s):
        # Mac'te konuşma kütüphanesi yardımcı süreç açar. Paketteki program bunu en başta ayırmazsa ikinci bir Misola penceresi açılıyordu.
        ilk = [ast.unparse(a) for a in ast.parse((KOK.parent / '__main__.py').read_text('utf-8')).body]
        s.assertLess(ilk.index('multiprocessing.freeze_support()'), next(i for i, a in enumerate(ilk) if 'misola' in a))

    def test_bilgisayar(s):
        s.assertGreater(sistem.bellek(), 1)
        s.assertEqual(sistem.makine_no(), sistem.makine_no())
        s.assertGreater(len(set(sistem.makine_no())), 4)
        s.assertTrue(sistem.yerel().is_dir() and sistem.belgeler().is_dir())
        s.assertTrue(sistem.bulutlar() and all(isinstance(y, Path) for y in sistem.bulutlar()))

    def test_dosya_degistir(s):
        a, g, y = (s.k / ad for ad in ('a.md', 'g', 'y'))
        a.write_text('eski')
        g.write_text('yeni')
        s.assertTrue(sistem.degistir(a, g, y))
        s.assertEqual((a.read_text(), y.read_text(), g.exists()), ('yeni', 'eski', False))
        s.assertFalse(sistem.degistir(s.k / 'yok.md', a, s.k / 'y2'))
        s.assertEqual(a.read_text(), 'yeni')
        g.write_text('daha yeni')
        s.assertFalse(sistem.degistir(a, g, s.k / 'olmayan' / 'y'))      # eski hâli saklanamıyor: not yerinde kalır
        s.assertEqual((a.read_text(), g.read_text()), ('yeni', 'daha yeni'))

    def test_tek_basina(s):
        a = s.k / 'a.md'
        a.write_bytes(b'not')
        with sistem.tek_basina(a) as f:
            f.seek(0, 2)
            f.write(b' ek')
        s.assertEqual(a.read_bytes(), b'not ek')
        with s.assertRaisesRegex(ValueError, 'başka bir programda açık'):
            with sistem.tek_basina(a), sistem.tek_basina(a):
                pass
        with s.assertRaisesRegex(ValueError, 'yerinde yok'):
            with sistem.tek_basina(s.k / 'yok'):
                pass

    @unittest.skipIf(sistem.MAC, 'yalnız Windows')
    def test_mikrofon_izni(s):
        from misola.sistem import windows as w

        def sor(aile='', **kapali):
            class Anahtar:
                def __init__(a, kok, yol): a.ad = ('makine' if kok == w.winreg.HKEY_LOCAL_MACHINE else 'kisi') + yol[len(w.MIK_IZIN):].replace('\\', '_')
                def __enter__(a): return a
                def __exit__(a, *_): pass

            def deger(a, _):
                if a.ad not in kapali:
                    raise FileNotFoundError
                return kapali[a.ad], 1
            with patch.object(w.winreg, 'OpenKey', Anahtar), patch.object(w.winreg, 'QueryValueEx', deger), patch.object(w, 'paket_ailesi', lambda: aile):
                return w.mikrofon_izni()
        s.assertEqual([sor(), sor(makine='Allow', kisi='Allow'), sor(makine='Deny'), sor(kisi='Deny'), sor(kisi_NonPackaged='Deny')], ['var', 'var', 'yok', 'yok', 'yok'])
        s.assertEqual([sor('A_b', kisi_NonPackaged='Deny'), sor('A_b', kisi_A_b='Deny')], ['var', 'yok'])      # Store sürümünün izni ayrı
        s.assertEqual([sor('A_b', kisi_A_b='Prompt'), sor('A_b', kisi_A_b='Prompt', makine='Deny'), sor(kisi_NonPackaged='Prompt'), sor('A_b', kisi='Prompt')], ['sorulacak', 'yok', 'var', 'var'])

    @unittest.skipUnless(sistem.MAC, 'yalnız Mac')
    def test_mac(s):
        from misola.sistem import mac
        a = s.k / 'a.md'
        a.write_text('not')
        with s.assertRaisesRegex(ValueError, 'o arada değişti'):      # yazarken başka program dosyayı değiştirdi
            with sistem.tek_basina(a) as f:
                (s.k / 'b').write_text('başka')
                os.replace(s.k / 'b', a)
                f.write(b'x')
        s.assertEqual(a.read_text(), 'başka')
        g = mac._cati('Security')                       # anahtar zinciri yalnız aranır, olmayan ad -25300 döner
        ad = lambda x: ctypes.c_void_p.in_dll(g, x).value
        t = ctypes.c_void_p * 2
        d = mac._m(mac._sinif('NSDictionary'), 'dictionaryWithObjects:forKeys:count:', t(ad('kSecClassGenericPassword'), mac._yazi('Misola-olmayan')), t(ad('kSecClass'), ad('kSecAttrService')), 2,
                   tur=(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64))
        g.SecItemCopyMatching.argtypes = [ctypes.c_void_p] * 2
        s.assertEqual(g.SecItemCopyMatching(d, None), -25300)

    def test_kisayol(s):
        try:
            from misola.sistem import kisayol
        except ImportError:
            s.skipTest('PySide6 yok')
        s.assertTrue(kisayol.goster(sistem.KISAYOL))


if __name__ == '__main__':
    unittest.main()
