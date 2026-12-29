import hashlib, subprocess, sys, unittest, zipfile
if sys.platform != 'win32':
    print('yalnız Windows')
    sys.exit()
from ortak import GECICI
import kurucu
from paket import paketle
from paket.dagitim import AD, SURUM, hazirla, ozet_dosya


class Dagitim(unittest.TestCase):
    def setUp(s):
        s.d = GECICI / s._testMethodName
        s.d.mkdir()
        s.hedef = s.d / 'Dagitim'
        s.exe = s.d / AD
        (s.d / 'indirilecek.txt').write_bytes(paketle.indirme_listesi().encode())
        kurucu.derle(s.d, s.d / 'Kaldir.exe')
        dosyalar = kurucu.ornek()
        dosyalar['Kaldir.exe'] = (s.d / 'Kaldir.exe').read_bytes()
        with zipfile.ZipFile(s.d / 'Misola.paket', 'w') as z:
            liste = [f'{SURUM}\t{sum(map(len, dosyalar.values()))}']
            for ad, veri in dosyalar.items():
                z.writestr(ad, veri)
                liste.append(f'{ad}\t{len(veri)}\t{hashlib.sha256(veri).hexdigest()}')
            z.writestr('dosyalar.txt', '\n'.join(liste))

    def hazirla(s):
        kurucu.derle(s.d, s.exe, True)
        for ad in ('Misola.paket', 'indirilecek.txt', 'Kaldir.exe'):
            (s.d / ad).unlink()
        hazirla(s.d, s.hedef)

    def test_tek_exe(s):
        s.hazirla()
        yol = s.hedef / AD
        s.assertEqual(yol.read_bytes(), s.exe.read_bytes())
        s.assertEqual(yol.with_suffix('.exe.sha256').read_text().split(), [ozet_dosya(yol), AD])

    def test_izinler_klasorden_gelir(s):
        s.hazirla()
        dosyalar = list(s.hedef.iterdir())
        s.assertEqual(len(dosyalar), 2)
        for yol in dosyalar:
            izin = subprocess.run(['icacls', str(yol)], capture_output=True, check=True).stdout
            s.assertIn(b'(I)', izin)

    def test_farkli_kurucu(s):
        (s.d / 'yazi.txt').write_bytes(b'baska')
        with s.assertRaises(ValueError):
            s.hazirla()
        s.assertFalse(s.hedef.exists())

    def test_fazla_dosya(s):
        with zipfile.ZipFile(s.d / 'Misola.paket', 'a') as z:
            z.writestr('fazla', 'x')
        with s.assertRaises(ValueError):
            s.hazirla()

    def test_ozeti_tutmayan_dosya(s):
        y = s.d / 'Misola.paket'
        with zipfile.ZipFile(y) as z:
            parcalar = {ad: z.read(ad) for ad in z.namelist()}
        parcalar['Misola.exe'] = b'xyz'
        with zipfile.ZipFile(y, 'w') as z:
            for ad, b in parcalar.items():
                z.writestr(ad, b)
        with s.assertRaisesRegex(ValueError, 'Misola.exe'):
            s.hazirla()
        s.assertFalse(s.hedef.exists())

    def test_bozuk_liste(s):
        y = s.d / 'indirilecek.txt'
        y.write_bytes(y.read_bytes().replace(b'https:', b'http:', 1))
        with s.assertRaises(ValueError):
            s.hazirla()
        s.assertFalse(s.hedef.exists())

    def test_gecersiz_exe(s):
        s.exe.write_bytes(b'xyz')
        with s.assertRaises(ValueError):
            hazirla(s.d, s.hedef)
        s.assertFalse(s.hedef.exists())


if __name__ == '__main__':
    unittest.main()
