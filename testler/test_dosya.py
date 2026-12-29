import os, time, unittest, uuid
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
        with patch('misola.sistem.degistir', return_value=False), patch('os.replace', kes):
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
            s.assertEqual([u['id'] for u in esit._coz(s.e.ham, s.e.kasa, y.relative_to(s.e.kok).with_suffix('').as_posix(), y.read_bytes())], [j])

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

    def test_eskiyen_silinmisin_yazisi_kalmaz(s):
        """Geri alma süresi dolunca yazı veri klasöründe hiçbir yerde durmaz; öteki cihaz silindiğini yine bilir."""
        s.d.duzenle(s.i, 'karabatak cümlesi', onceki='ilk')
        s.d.sil(s.i)
        s.d.bakim()
        s.assertEqual(s.d.durum(s.i)['metin'], 'karabatak cümlesi')      # daha geri alınabilir
        eski = s.d.durum(s.i)
        an = time.time() - 31 * 86400
        os.utime(s.d.veri / 'cop' / f'{s.i}.md', (an, an))
        s.d.saat = lambda: time.time() + 31 * 86400
        s.d.bakim()
        u = s.d.durum(s.i)
        s.assertEqual((u['metin'], u['sil'], u['mv']), ('Silindi', 1, {}))
        s.d.db.execute('pragma wal_checkpoint(truncate)')
        s.assertFalse([y for y in s.d.veri.rglob('*') if y.is_file() and b'karabatak' in y.read_bytes()])
        b = Defter(s.k / 'not2', s.k / 'veri2', 'b')
        s.addCleanup(b.kapat)
        b.birles(dict(eski, sil=0, sg={}, yv={}, yz=0))
        s.assertTrue(b.birles(esit._temiz(u)))
        s.assertEqual((b.durum(s.i)['metin'], b.durum(s.i)['sil']), ('karabatak cümlesi', 1))      # orada kendi süresi dolunca gider
        s.assertFalse(s.d.birles(b.durum(s.i)))         # yolda kalan eski paket yazıyı geri getirmez
        s.assertFalse(s.d.birles(eski))
        s.assertEqual((s.d.durum(s.i)['metin'], s.d.durum(s.i)['sil']), ('Silindi', 1))
        s.assertTrue(s.d.birles(dict(eski, sil=0, sg={}, yv={}, yz=0, metin='çevrimdışı', mv=eski['mv'] | {'b': 1}, mz=eski['mz'] + 1)))      # silindiğini görmeden orada değiştirilmiş
        s.assertEqual((s.d.not_(s.i)['metin'], len(s.d.notlar())), ('çevrimdışı', 1))

    def test_temizlenmis_yazinin_kopyasi_olmaz(s):
        """Silme süresi dolduktan sonra, silinen hâli hiç görmemiş bir cihazın düzeltmesi gelir."""
        ilk = s.d.durum(s.i)
        s.d.duzenle(s.i, 'karabatak cümlesi', onceki='ilk')
        s.d.sil(s.i)
        s.d.db.execute('delete from gecmis')
        (s.d.veri / 'cop' / f'{s.i}.md').unlink()
        s.d.saat = lambda: time.time() + 31 * 86400
        s.d.bakim()
        s.d.birles(dict(ilk, metin='öteki', mv=ilk['mv'] | {'b': 1}, mz=ilk['mz'] + 1, mc='b'))
        s.assertEqual([n['metin'] for n in s.d.notlar()], ['öteki'])

    def ikinci(s, ad):
        b = Defter(s.k / f'not-{ad}', s.k / f'veri-{ad}', ad)
        s.addCleanup(b.kapat)
        return b

    def temizle(s, d):
        """Geri alma süresi dolar ve bakım yapılır."""
        d.db.execute('delete from gecmis')
        (d.veri / 'cop' / f'{s.i}.md').unlink(missing_ok=True)
        d.saat = lambda: time.time() + 31 * 86400
        d.bakim()
        s.assertEqual(d.durum(s.i)['metin'], 'Silindi')

    def test_gec_gelen_geri_alma_yaziyi_da_getirir(s):
        """Bir bilgisayar silmeyi son gün geri alır, haberi ötekine bakım yapıldıktan sonra varır."""
        b = s.ikinci('b')
        no = s.d.sil(s.i)
        b.birles(s.d.durum(s.i))
        s.temizle(b)
        s.d.geri_al(no)
        s.assertTrue(b.birles(s.d.durum(s.i)))
        s.assertEqual([n['metin'] for n in b.notlar()], ['ilk'])
        s.assertFalse(s.d.birles(b.durum(s.i)))
        s.assertEqual([n['metin'] for n in s.d.notlar()], ['ilk'])

    def test_yeni_cihaz_silinen_yaziyi_eski_paketten_almaz(s):
        b, eski = s.ikinci('b'), s.d.durum(s.i)
        s.d.sil(s.i)
        silik = s.d.durum(s.i)
        s.temizle(s.d)
        b.birles(esit._temiz(s.d.durum(s.i)))
        for u in (eski, silik):
            s.assertFalse(b.birles(u))
        s.assertEqual((b.durum(s.i)['metin'], b.notlar()), ('Silindi', []))

    def test_silinenle_cakisan_duzeltme_her_sirada_ayni(s):
        """Silinen yazı, bakım yapılmış olsun olmasın, paketler hangi sırayla gelirse gelsin ayrı not olarak dönmez."""
        ilk = s.d.durum(s.i)
        s.d.duzenle(s.i, 'karabatak cümlesi', onceki='ilk')
        s.d.sil(s.i)
        silik, oteki = s.d.durum(s.i), dict(ilk, metin='öteki', mv=ilk['mv'] | {'b': 1}, mz=ilk['mz'] + 1, mc='b')
        s.temizle(s.d)
        temiz = s.d.durum(s.i)
        for n, L in enumerate(([ilk, silik, oteki], [ilk, oteki, silik], [oteki, silik], [silik, oteki], [temiz, oteki], [oteki, temiz], [temiz, silik, oteki], [silik, temiz, oteki], [oteki, temiz, silik])):
            b = s.ikinci(f'c{n}')
            for u in L:
                b.birles(dict(u))
            s.assertEqual([q['metin'] for q in b.notlar()], ['öteki'], n)

    def test_eski_tarihli_yedek_hemen_silinmez(s):
        y = s.k / 'x'
        y.write_text('kurtarılacak', 'utf-8')
        os.utime(y, (1, 1))
        s.d._yedek(y, 'Okunamayan yedek')
        (s.d.veri / 'cop/baskasinin.txt').write_text('x')
        os.utime(s.d.veri / 'cop/baskasinin.txt', (1, 1))
        s.d.bakim()
        s.assertEqual({y.suffix for y in (s.d.veri / 'cop').iterdir()}, {'.yedek', '.txt'})
        (s.d.veri / f'cop/Okunamayan yedek 12345678 {int(time.time()) - 31 * 86400}.yedek').write_text('x')
        s.d.bakim()
        s.assertEqual(len([*(s.d.veri / 'cop').glob('*.yedek')]), 1)

    def test_kur(s):
        k = s.k / 'bulut'
        with patch.object(esit, 'koru', side_effect=OSError):
            s.assertRaises(OSError, s.e.kur, k)
        s.assertFalse(s.e.var_mi(k))
        s.assertEqual(s.e.kur(k), s.e.anahtar())


if __name__ == '__main__':
    unittest.main()
