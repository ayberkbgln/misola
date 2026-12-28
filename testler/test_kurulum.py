"""Yalnız DENEME kurucusu, geçici klasör ve ona ait HKCU anahtarı."""
import hashlib, os, subprocess, sys, time, unittest, winreg, zipfile
from pathlib import Path
from unittest.mock import patch
from ortak import GECICI

KOK = Path(__file__).resolve().parents[1]
CSC = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
ANA = 'Software\\MISOLA_DENEME\\' + GECICI.name
KUR = GECICI / 'Kur.exe'
HEDEF = GECICI / 'Hedef'
VERI = GECICI / 'Veri'
ORTAM = dict(os.environ, MISOLA_DENEME=str(GECICI), TMP=str(GECICI), TEMP=str(GECICI))


def derle():
    kaynak = KOK / 'paket/Kurulum.cs'
    if 'MISOLA_DENEME' not in kaynak.read_text('utf-8'):
        raise RuntimeError('Deneme yolları yok')
    w = CSC.parent / 'WPF'
    a = [CSC, '/nologo', '/target:winexe', '/platform:x64', '/codepage:65001', '/define:DENEME']
    subprocess.run([*a, '/out:Kur.exe', '/reference:System.IO.Compression.dll', '/reference:System.Xaml.dll',
                    *(f'/reference:{w / d}.dll' for d in ('PresentationCore', 'PresentationFramework', 'WindowsBase')),
                    kaynak], cwd=GECICI, env=ORTAM, check=True)
    (GECICI / 'Ses.cs').write_text("""
using System.IO;
class Ses {
    static void Main(string[] a) {
        if (a.Length > 0) { File.WriteAllText("istek", a[0]); return; }
        File.WriteAllText("hazir", "");
        while (!File.Exists("bitir")) System.Threading.Thread.Sleep(100);
    }
}""")
    subprocess.run([*a, '/out:Misola.exe', 'Ses.cs'], cwd=GECICI, env=ORTAM, check=True)


def paket(surum, eksik=False):
    liste = []
    with zipfile.ZipFile(GECICI / 'Misola.paket', 'w') as z:
        for ad, b in [('Misola.exe', (GECICI / 'Misola.exe').read_bytes()), ('surum', surum.encode()), ('Kaldir.exe', KUR.read_bytes())]:
            z.writestr(ad, b)
            if not (eksik and ad == 'Misola.exe'):
                liste.append(f'{ad}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}')
        z.writestr('dosyalar.txt', '\n'.join([f'{surum}\t{sum(i.file_size for i in z.infolist())}', *liste]))


def sil():
    for ek in ('\\Run', '\\Kaldir', ''):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, ANA + ek)
        except FileNotFoundError:
            pass


class Paket(unittest.TestCase):
    def test_eksik_ve_bos(s):
        from paket import paketle
        d = GECICI / 'dist'
        ic = d / '_internal'
        yollar = [d / 'Misola.exe', ic / 'motor/duy.py', ic / 'anlam/model_int8.onnx',
                  ic / 'anlam/tokenizer.json', ic / 'anlam/konular.npz', ic / 'ad-duyma/dinle.py',
                  ic / 'ad-duyma/ozellik.py', ic / 'ad-duyma/misola.npz', ic / 'ad-duyma/model/iz.onnx',
                  ic / 'yazitipi/Geologica.ttf', ic / 'yazitipi/HankenGrotesk.ttf']
        for m in ('whisper-small', 'whisper-turbo'):
            yollar.extend(ic / 'motor/modeller' / m / ad for ad in ('model.bin', 'config.json', 'tokenizer.json'))
        for y in yollar:
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b'x')
        with patch.object(paketle, 'KOK', GECICI), patch.object(paketle, 'CIKAN', d):
            paketle.denetle(d)
            for y in yollar:
                with s.subTest(dosya=y):
                    y.unlink()
                    with s.assertRaises(ValueError):
                        paketle.kurulum()
                    y.touch()
                    with s.assertRaises(ValueError):
                        paketle.kurulum()
                    y.write_bytes(b'x')


class Kurulum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        derle()
        cls.addClassCleanup(sil)

    def calis(s, *a, kod=0, ortam=ORTAM):
        p = subprocess.run([KUR, '/sessiz', *a], cwd=GECICI, env=ortam, timeout=70)
        g = GECICI / 'misola-kurulum.log'
        s.assertEqual(p.returncode, kod, g.read_text('utf-8') if g.exists() else '')

    def test_kapanmiyor(s):
        paket('1')
        s.calis()
        paket('2')
        with subprocess.Popen([HEDEF / 'Misola.exe'], cwd=GECICI, env=ORTAM) as p:
            try:
                for _ in range(100):
                    if (GECICI / 'hazir').exists():
                        break
                    time.sleep(.05)
                s.assertTrue((GECICI / 'hazir').exists())
                for a in [(), ('/kaldir', '/veriyi')]:
                    bas = time.monotonic()
                    s.calis(*a, kod=1)
                    s.assertGreaterEqual(time.monotonic() - bas, 45)
                    s.assertIsNone(p.poll())
                    s.assertEqual((HEDEF / 'surum').read_text(), '1')
                    s.assertEqual((GECICI / 'istek').read_text(), '--kapat')
                    s.assertIn('Misola kapanamadı. Saatin yanındaki simgesinden Çık de, sonra yeniden dene.',
                               (GECICI / 'misola-kurulum.log').read_text('utf-8'))
            finally:
                (GECICI / 'bitir').touch()
        s.calis('/kaldir')

    def test_kur(s):
        paket('1')
        s.calis(kod=2, ortam=dict(ORTAM, MISOLA_DENEME=''))
        s.assertFalse(HEDEF.exists())
        s.calis('/hedef:' + str(GECICI / 'baska'))
        s.assertTrue((GECICI / 'Menu.lnk').exists() and (GECICI / 'Masa.lnk').exists())
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ANA + '\\Run') as k:
            s.assertIn(str(HEDEF), winreg.QueryValueEx(k, 'Misola')[0])
        paket('2', True)
        s.calis(kod=1)
        s.assertEqual((HEDEF / 'surum').read_text(), '1')
        paket('2')
        s.calis('/masasiz')
        s.assertEqual((HEDEF / 'surum').read_text(), '2')
        s.assertFalse((GECICI / 'Masa.lnk').exists())
        VERI.mkdir(exist_ok=True)
        (VERI / 'ayar.json').touch()
        s.calis('/kaldir')
        s.assertTrue((VERI / 'ayar.json').exists())
        s.assertFalse(HEDEF.exists() or (GECICI / 'Menu.lnk').exists())
        with s.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, ANA + '\\Kaldir')

    def test_veri(s):
        i = '0123456789abcdefabcd'
        silinecek = ['ayar.json', 'nota.wav', 'misola.log', 'esit.anahtar', f'cop/{i}.md', f'ses/{i}.opus',
                     f'kayit/{i}.pcm', f'kayit/{i}.adli', f'kayit/{i}.sor', 'paylas/Not.md', 'paylas/Ev.md']
        silinecek += [d + '.db' + e for d in ('misola', 'anlam') for e in ('', '-wal', '-shm')]
        kalan = ['anım.md', 'özel.txt', 'cop/benim.md', 'ses/müzik.opus', 'paylas/benim.md', 'alt/ayar.json']
        for ad in silinecek + kalan:
            y = VERI / ad
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b'benim')
        (VERI / 'paylas/Not.md').write_text('Ev, 2 Mart 2026 10.22\n\nNot\n', 'utf-8')
        (VERI / 'paylas/Ev.md').write_text('## Ev\n\n- 2 Mart 2026 10.22: Not\n', 'utf-8')
        s.calis('/kaldir', '/veriyi')
        for ad in silinecek + ['kayit']:
            s.assertFalse((VERI / ad).exists(), ad)
        for ad in kalan:
            s.assertEqual((VERI / ad).read_bytes(), b'benim')
            (VERI / ad).unlink()
        (VERI / 'alt').rmdir()
        s.calis('/kaldir', '/veriyi')
        s.assertFalse(VERI.exists())


if __name__ == '__main__':
    unittest.main()
