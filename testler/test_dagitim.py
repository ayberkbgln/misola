import hashlib
import subprocess
import unittest
import zipfile
from ortak import GECICI
from paket.dagitim import SURUM, hazirla, ozet_dosya


class Dagitim(unittest.TestCase):
    def setUp(self):
        self.hedef = GECICI / self._testMethodName
        self.exe = GECICI / 'Misola Kurulum.exe'
        self.exe.write_bytes(b'kur')
        (GECICI / 'Once oku.txt').write_text('test')
        with zipfile.ZipFile(GECICI / 'Misola.paket', 'w') as z:
            liste = [f'{SURUM}\t6']
            for ad, veri in [('Misola.exe', b'app'), ('Kaldir.exe', b'kur')]:
                z.writestr(ad, veri)
                liste.append(f'{ad}\t3\t{hashlib.sha256(veri).hexdigest()}')
            z.writestr('dosyalar.txt', '\n'.join(liste))

    def test_arsiv(self):
        hazirla(GECICI, self.hedef)
        yol, = self.hedef.glob('*.zip')
        with zipfile.ZipFile(yol) as z:
            self.assertEqual(set(z.namelist()), {self.exe.name, 'Misola.paket', 'Once oku.txt'})
        self.assertEqual(yol.with_suffix('.zip.sha256').read_text().split()[0], ozet_dosya(yol))

    def test_izinler_klasorden_gelir(self):
        hazirla(GECICI, self.hedef)
        dosyalar = list(self.hedef.iterdir())
        self.assertEqual(len(dosyalar), 2)
        for yol in dosyalar:
            izin = subprocess.run(['icacls', str(yol)], capture_output=True, check=True).stdout
            self.assertIn(b'(I)', izin)

    def test_farkli_kurucu(self):
        self.exe.write_bytes(b'xyz')
        with self.assertRaises(ValueError):
            hazirla(GECICI, self.hedef)
        self.assertFalse(self.hedef.exists())

    def test_fazla_dosya(self):
        with zipfile.ZipFile(GECICI / 'Misola.paket', 'a') as z:
            z.writestr('fazla', 'x')
        with self.assertRaises(ValueError):
            hazirla(GECICI, self.hedef)


if __name__ == '__main__':
    unittest.main()
