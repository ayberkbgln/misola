import sys, unittest
from ortak import GECICI
from misola import aktar as A
N = [dict(konu='Bahçe', tarih='2026-12-26T14:32:00+03:00', metin='Boru al'), dict(konu='Ev', tarih='2026-12-25T09:05:00+03:00', metin='Boya\nkırık beyaz'), dict(konu='Bahçe', tarih='2026-12-24T09:05:00+03:00', metin='Toprak')]
class T(unittest.TestCase):
    def test_metin(s):
        s.assertEqual(A.metin(N[:1]), 'Bahçe, 26 Aralık 2026 14.32\n\nBoru al\n'); s.assertEqual(A.metin(N), '## Bahçe\n\n- 24 Aralık 2026 09.05: Toprak\n- 26 Aralık 2026 14.32: Boru al\n\n## Ev\n\n- 25 Aralık 2026 09.05: Boya\n  kırık beyaz\n')
    def test_ekle(s):
        for ic in (b'', b'eski', b'eski\r\nsatir\r\n', '\ufeffTürkçe ğüş\n'.encode()):
            y = GECICI / 'a.md'; y.write_bytes(ic); k = A.dosyaya_ekle(y, N[:1]); b = y.read_bytes(); s.assertTrue(b.startswith(ic)); s.assertIn('Boru al'.encode(), b); s.assertEqual(b.count(b'\n') == b.count(b'\r\n'), b'\r\n' in ic); s.assertTrue(A.eklemeyi_geri_al(*k)); s.assertEqual(y.read_bytes(), ic)
        k = A.dosyaya_ekle(y, N); y.write_bytes(y.read_bytes() + b'sonradan'); s.assertFalse(A.eklemeyi_geri_al(*k)); s.assertTrue(y.read_bytes().endswith(b'sonradan'))
    def test_koru(s):
        y = GECICI / 'b.docx'; y.write_bytes(b'PK'); s.assertRaises(ValueError, A.dosyaya_ekle, y, N); y = GECICI / 'c.txt'; y.write_bytes('ğüş'.encode('cp1254')); s.assertRaises(ValueError, A.dosyaya_ekle, y, N); s.assertEqual(y.read_bytes(), 'ğüş'.encode('cp1254'))
    def test_tek_basina(s):
        y = GECICI / 'd.md'; y.write_bytes(b'x'); k = A.dosyaya_ekle(y, N)
        with open(y, 'ab') as f:
            if sys.platform != 'win32': import fcntl; fcntl.flock(f, fcntl.LOCK_EX)      # Mac'te açık olmak yetmez, kilitli olmalı
            s.assertRaises(ValueError, A.eklemeyi_geri_al, *k); s.assertRaises(ValueError, A.dosyaya_ekle, y, N); f.write(b'son')
        s.assertFalse(A.eklemeyi_geri_al(*k)); s.assertRaises(ValueError, A.dosyaya_ekle, GECICI / 'yok.md', N); s.assertFalse((GECICI / 'yok.md').exists())
    def test_ad(s): s.assertEqual(A.dosya_adi(N[:1]), 'Boru al.md'); s.assertEqual(A.dosya_adi(N), 'Bahçe.md')
if __name__ == '__main__': unittest.main()
