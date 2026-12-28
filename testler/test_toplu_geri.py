import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from ortak import GECICI
from misola.defter import Defter, KUTU


class TopluGeri(unittest.TestCase):
    def test_yeniden_acinca_son_degisiklikleri_koru(self):
        with TemporaryDirectory(dir=GECICI) as gecici:
            kok = Path(gecici)
            yollar = kok / 'notlar', kok / 'veri', 'a'
            d = Defter(*yollar)
            try:
                ilk = d.ekle('Lastikleri değiştir')
                diger = d.ekle('İlanı yenile')
                acan = d.ekle('Yağı kontrol et', 'Araba')
                no = d.tasi([ilk, diger], 'Araba', secilen=[acan], acan=acan)
                d.duzenle(ilk, 'Kış lastiklerini değiştir')
                d.tasi(diger, 'Satış')
            finally:
                d.kapat()

            d = Defter(*yollar)
            try:
                self.assertEqual(d.geri_al(no), 'yer')
                self.assertEqual([d.not_(i)['konu'] for i in (acan, ilk, diger)],
                                 [KUTU, KUTU, 'Satış'])
                self.assertFalse(d.konu_var('Araba'))
                dosya = d.kok / d.not_(ilk)['yol']
                self.assertIn('Kış lastiklerini değiştir', dosya.read_text('utf-8'))
                self.assertEqual(len(list(d.kok.rglob('*.md'))), 3)
                self.assertEqual(d.tara(), 0)
                self.assertIsNone(d.geri_al(no))
            finally:
                d.kapat()


if __name__ == '__main__':
    unittest.main()
