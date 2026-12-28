import ctypes, os, time, unittest, uuid
from pathlib import Path
from unittest.mock import patch
from ortak import GECICI
from misola import esit
from misola.ayar import Ayar
from misola.defter import Defter, Degismis


class T(unittest.TestCase):
    def setUp(s):
        s.k = GECICI / uuid.uuid4().hex[:8]
        s.d = Defter(s.k / 'not', s.k / 'veri', 'a')
        s.addCleanup(s.d.kapat)
        s.i = s.d.ekle('ilk', 'Bahçe')
        s.y = s.d.kok / s.d.not_(s.i)['yol']
        s.e = esit.Esit(s.d, Ayar(s.d.veri))

    def test_dolu_hedef(s):
        hedef = s.d.kok / 'Bahce'
        hedef.mkdir()
        with s.assertRaises((ValueError, OSError)):
            s.d.adlandir('Bahçe', 'Bahce')
        s.assertTrue(s.y.exists() and hedef.exists())
        s.assertEqual(s.d.not_(s.i)['konu'], 'Bahçe')

    def test_yarim_ad(s):
        tasi = Path.rename
        def kes(y, h):
            if h.name == 'Bahce':
                raise PermissionError
            return tasi(y, h)
        with patch.object(Path, 'rename', kes):
            s.assertRaises(PermissionError, s.d.adlandir, 'Bahçe', 'Bahce')
        s.assertTrue(s.y.exists())

    def test_kapanma(s):
        tasi = Path.rename
        def kes(y, h):
            if y.name.startswith('.'):
                raise PermissionError
            return tasi(y, h)
        with patch.object(Path, 'rename', kes):
            s.assertRaises(PermissionError, s.d.adlandir, 'Bahçe', 'Bahce')
        s.d.tara(0)
        s.assertTrue(s.y.exists())
        s.assertEqual(len(s.d.notlar()), 1)

    def test_ikinci_tasimadan_sonra_kapanma(s):
        tasi = Path.rename
        def kes(y, h):
            tasi(y, h)
            if h.name == 'Bahce':
                raise SystemExit
        with patch.object(Path, 'rename', kes):
            s.assertRaises(SystemExit, s.d.adlandir, 'Bahçe', 'Bahce')
        s.d.kapat()
        d = Defter(s.k / 'not', s.k / 'veri', 'a')
        s.addCleanup(d.kapat)
        s.assertTrue(s.y.exists())
        s.assertEqual(d.tara(0), 0)

    def test_yedek(s):
        oku = s.d._oku
        with patch.object(s.d, '_oku', lambda y: None if y.suffix == '.yedek' else oku(y)):
            s.d.duzenle(s.i, 'son')
        s.assertTrue(any('ilk' in oku(y) for y in (s.d.veri / 'cop').iterdir()))

    def test_yerine(s):
        tasi = os.replace
        g = s.y.with_suffix('.yedek')
        def kes(a, b):
            if b == s.y and a != g:
                s.assertFalse(s.y.exists())
                raise PermissionError
            tasi(a, b)
        with patch.object(ctypes.windll.kernel32, 'ReplaceFileW', return_value=0), patch('os.replace', kes):
            s.assertRaises(PermissionError, s.d._yerine, s.y, 'son', g)
        s.assertIn('ilk', s.d._oku(s.y))
        s.assertFalse(g.exists())

    def test_stat(s):
        stat = Path.stat
        def bak(y, **kw):
            if y == s.y:
                raise PermissionError
            return stat(y, **kw)
        with patch.object(Path, 'stat', bak):
            s.assertEqual(s.d.tara(0), 0)
        with patch.object(Path, 'rglob', return_value=[]):
            s.assertEqual(s.d.tara(0), 0)
        s.y.write_bytes(b'\xff')
        s.assertEqual(s.d.tara(0), 0)
        s.assertFalse(s.d._r(s.i)['sil'])

    def test_geri_gecmis(s):
        no = s.d.duzenle(s.i, 'son')
        j = s.d.ekle('başka')
        duzenle = s.d.duzenle
        def araya(*a, **kw):
            duzenle(j, 'değişti')
            return duzenle(*a, **kw)
        with patch.object(s.d, 'duzenle', araya):
            s.assertEqual(s.d.geri_al(no), 'metin')
        s.assertEqual(s.d.geri_al(), 'metin')
        s.assertEqual(s.d.not_(j)['metin'], 'başka')

    def test_geri_yaris(s):
        no = s.d.duzenle(s.i, 'son')
        duzenle = s.d.duzenle
        def araya(*a, **kw):
            duzenle(s.i, 'başka')
            return duzenle(*a, **kw)
        with patch.object(s.d, 'duzenle', araya):
            s.assertEqual(s.d.geri_al(no), 'degismis')
        s.assertEqual(s.d.not_(s.i)['metin'], 'başka')
        s.assertEqual(s.d.geri_al(), 'metin')
        s.assertEqual(s.d.not_(s.i)['metin'], 'son')

    def test_kasa(s):
        s.e.kur(s.k / 'a')
        s.d.sil(s.i)
        s.e.katil(s.k / 'a', s.e.anahtar())
        s.assertEqual(s.e.bekleyen(), 1)
        j = s.d.ekle('açık')
        s.e.kur(s.k / 'b')
        s.assertEqual([r[0] for r in s.d.db.execute('select id from sira')], [j])
        with patch.object(esit, 'TOPLA', 0):
            s.assertEqual(s.e.tur(), 'tamam')
        for y in s.e.kok.rglob('*.mis'):
            s.assertEqual([u['id'] for u in s.e._coz(y, y.relative_to(s.e.kok).with_suffix('').as_posix())], [j])

    def test_silinmis(s):
        s.d.sil(s.i)
        s.assertRaises(Degismis, s.d.duzenle, s.i, 'son', onceki='ilk')

    def test_cop(s):
        s.y.write_text(s.d._oku(s.y).replace('tarih:', 'etiket: ev\ntarih:'), encoding='utf-8')
        an = time.time() - 40 * 86400
        os.utime(s.y, (an, an))
        no = s.d.sil(s.i)
        s.d.bakim()
        c = s.d.veri / 'cop' / f'{s.i}.md'
        s.assertTrue(c.exists())
        s.d.geri_al(no)
        s.assertIn('etiket: ev', s.d._oku(s.y))
        s.assertFalse(c.exists())

    def test_kur(s):
        k = s.k / 'bulut'
        with patch.object(esit, 'koru', side_effect=OSError):
            s.assertRaises(OSError, s.e.kur, k)
        s.assertFalse(s.e.var_mi(k))
        s.assertEqual(s.e.kur(k), s.e.anahtar())


if __name__ == '__main__':
    unittest.main()
