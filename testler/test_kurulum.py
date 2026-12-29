"""Yalnız DENEME kurucusu, yerel sunucu, geçici klasör ve ona ait HKCU anahtarı."""
import hashlib, io, os, re, subprocess, sys, tempfile, threading, time, unittest, zipfile
if sys.platform != 'win32':
    print('yalnız Windows')
    sys.exit()
import winreg
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from ortak import GECICI
import indir, kurucu
from paket import paketle

KOK = Path(__file__).resolve().parents[1]
YER = '_internal/motor/modeller/whisper-small/model.bin'
BUYUK = '_internal/motor/modeller/whisper-turbo/model.bin'
DLL = 'nvidia/cublas/bin/cublas64_12.dll'
KART = '_internal/motor/' + DLL
SES = bytes(range(256)) * 8192
KES = 524288


def satir(yer, veri, adres, kosul='hep'):
    return f'{yer}\t{len(veri)}\t{hashlib.sha256(veri).hexdigest()}\t{kosul}\t{adres}\n'


class Sunucu(BaseHTTPRequestHandler):
    def log_message(s, *a):
        pass

    def do_GET(s):
        t = s.server.test
        aralik = s.headers.get('Range')
        t.istek.append((s.path, aralik))
        if s.path in t.yon:
            s.send_response(302)
            s.send_header('Location', t.yon[s.path])
            s.send_header('Content-Length', '0')
            s.end_headers()
            return
        if s.path not in t.ver or t.hal == '404':
            s.send_error(404)
            return
        b = t.ver[s.path]
        if t.hal in ('bozuk', 'bir_bozuk'):
            b = b'!' + b[1:]
            if t.hal == 'bir_bozuk':
                t.hal = ''
        bas = 0
        if aralik and t.hal not in ('yoksay', 'yoksay_kop'):
            m = re.fullmatch(r'bytes=(\d+)-', aralik)
            if not m or int(m[1]) >= len(b):
                s.send_error(416)
                return
            bas = int(m[1])
            s.send_response(206)
            s.send_header('Content-Range', f'bytes {bas}-{len(b)-1}/{len(b)}')
        else:
            s.send_response(200)
        s.send_header('Content-Length', str(len(b) - bas))
        s.send_header('Accept-Ranges', 'bytes')
        s.end_headers()
        if t.hal in ('kop', 'bir_kop', 'yoksay_kop'):
            if t.hal == 'bir_kop':
                t.hal = ''
            b = b[:KES]
            s.close_connection = True
        s.wfile.write(b[bas:])


class Paket(unittest.TestCase):
    def test_liste(s):
        satirlar = list(indir.indirilecek())
        s.assertEqual([q[3] for q in satirlar], ['hep'] * 4 + ['buyuk'] * 5 + ['hep'] * 4 + ['kart'] * 3)
        s.assertEqual(satirlar[-3], indir.ARSIV)
        s.assertEqual({q[4].split('!')[0] for q in satirlar[-2:]}, {indir.ARSIV[0]})
        s.assertIn(KART, [q[0] for q in satirlar])

    def test_eksik_ve_bos(s):
        d = GECICI / 'dist'
        yollar = []
        for ad, b in kurucu.ornek().items():
            y = d / ad
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b)
            yollar.append(y)
        with patch.object(paketle, 'GECICI', GECICI), patch.object(paketle, 'CIKAN', d):
            liste = GECICI / 'indirilecek.txt'
            metin = paketle.indirme_listesi()
            liste.write_bytes(metin.encode())
            paketle.denetle(d)
            for y in yollar + [liste]:
                with s.subTest(dosya=y):
                    veri = y.read_bytes()
                    y.unlink()
                    with s.assertRaises(ValueError):
                        paketle.kurulum()
                    y.touch()
                    with s.assertRaises(ValueError):
                        paketle.kurulum()
                    y.write_bytes(veri)
            for q in metin.splitlines(True):
                liste.write_bytes(metin.replace(q, '').encode())
                with s.assertRaises(ValueError):
                    paketle.denetle(d)
            liste.write_bytes(metin.encode())
            for ad in (YER, KART, '_internal/anlam/tokenizer.json', '_internal/av.libs/x.dll'):
                y = d / ad
                y.parent.mkdir(parents=True, exist_ok=True)
                y.write_bytes(b'x')
                with s.assertRaises(ValueError):
                    paketle.denetle(d)
                y.unlink()

    def test_gercek_yalniz_https(s):
        kaynak = (KOK / 'paket/Kurulum.cs').read_text('utf-8')
        # Gerçek kurucuyu çalıştırmadan DENEME dallarını çıkar.
        gercek = re.sub(r'#if\s+(!?)DENEME\b(.*?)#endif',
                        lambda m: m[2].partition('#else')[0 if m[1] else 2], kaynak, flags=re.S)
        gercek = re.sub(r'//[^\n]*', '', gercek.replace('://', ':__'))
        s.assertNotRegex(gercek, r'Host\s*==')        # yerel sunucu yalnız denemede
        s.assertRegex(gercek, r'(?is)(?:UriSchemeHttps|"https(?::__)?").{0,350}(?:throw|return\s+false|&&|\|\|)')
        s.assertNotRegex(gercek, r'(?i)UriSchemeHttp\b|"http:__')


class Kurulum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = GECICI / 'derleme'
        cls.d.mkdir()
        kurucu.derle(cls.d, cls.d / 'Kaldir.exe')
        (cls.d / 'Ses.cs').write_text("""
using System.IO;
class Ses {
    static void Main(string[] a) {
        if (a.Length > 0) { File.WriteAllText("istek", a[0]); return; }
        File.WriteAllText("hazir", "");
        while (!File.Exists("bitir")) System.Threading.Thread.Sleep(100);
    }
}""")
        subprocess.run([paketle.CSC, '/nologo', '/target:winexe', '/platform:x64', '/define:DENEME',
                        '/out:Misola.exe', 'Ses.cs'], cwd=cls.d, check=True)

    def setUp(s):
        s.kok = Path(tempfile.mkdtemp(prefix='kur-', dir=GECICI))
        s.hedef, s.veri, s.inen = (s.kok / ad for ad in ('Hedef', 'Veri', 'Hedef.inen'))
        s.ana = 'Software\\MISOLA_DENEME\\' + s.kok.name
        s.exe = s.kok / 'Misola-Kurulum.exe'
        s.ortam = dict(os.environ, MISOLA_DENEME=str(s.kok), TMP=str(s.kok), TEMP=str(s.kok),
                       MISOLA_KART='0', MISOLA_GUCLU='0', NO_PROXY='127.0.0.1')
        s.addCleanup(s.sil)
        s.hal, s.istek, s.ver, s.yon = '', [], {'/ses': SES}, {}
        sunucu = ThreadingHTTPServer(('127.0.0.1', 0), Sunucu)
        sunucu.test = s
        s.url = f'http://127.0.0.1:{sunucu.server_port}'
        threading.Thread(target=sunucu.serve_forever, args=(.05,), daemon=True).start()
        s.addCleanup(sunucu.server_close)
        s.addCleanup(sunucu.shutdown)

    def sil(s):
        for ek in ('\\Run', '\\Kaldir', ''):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, s.ana + ek)
            except FileNotFoundError:
                pass

    def paket(s, surum='1', eksik=False, liste=None):
        if liste is None:
            liste = satir(YER, SES, s.url + '/ses')
        (s.d / 'indirilecek.txt').write_bytes(liste.encode())
        kayit = []
        with zipfile.ZipFile(s.d / 'Misola.paket', 'w') as z:
            for ad, b in [('Misola.exe', (s.d / 'Misola.exe').read_bytes()), ('surum', surum.encode()),
                          ('Kaldir.exe', (s.d / 'Kaldir.exe').read_bytes())]:
                z.writestr(ad, b)
                if not (eksik and ad == 'Misola.exe'):
                    kayit.append(f'{ad}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}')
            z.writestr('dosyalar.txt', '\n'.join([f'{surum}\t{sum(i.file_size for i in z.infolist())}', *kayit]))
        kurucu.derle(s.d, s.exe, True)

    def calis(s, *a, kod=0, ortam=None):
        g = s.kok / 'misola-kurulum.log'
        g.unlink(missing_ok=True)
        p = subprocess.run([s.exe, '/sessiz', *a], cwd=s.kok, env=ortam or s.ortam, timeout=90)
        s.assertEqual(p.returncode, kod, g.read_text('utf-8') if g.exists() else '')
        if kod == 1:
            s.assertTrue(g.is_file() and g.stat().st_size)
        if kod == 0 and '/kaldir' not in a:
            s.assertFalse(s.inen.exists())

    def test_kosullar(s):
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z:
            z.writestr(DLL, b'kart')
            z.writestr('fazla', b'fazla')
        s.ver.update({'/buyuk': b'turbo', '/kart': b.getvalue()})
        liste = (satir(YER, SES, s.url + '/ses') + satir(BUYUK, b'turbo', s.url + '/buyuk', 'buyuk')
                 + satir('@cublas.whl', b.getvalue(), s.url + '/kart', 'kart')
                 + satir(KART, b'kart', '@cublas.whl!' + DLL, 'kart'))
        s.paket(liste=liste)
        for kart, guclu in ((0, 0), (0, 1), (1, 0), (1, 1)):
            with s.subTest(kart=kart, guclu=guclu):
                s.istek.clear()
                s.calis(ortam=dict(s.ortam, MISOLA_KART=str(kart), MISOLA_GUCLU=str(guclu)))
                beklenen = {YER: SES}
                yollar = ['/ses']
                if kart or guclu:
                    beklenen[BUYUK] = b'turbo'
                    yollar.append('/buyuk')
                if kart:
                    beklenen[KART] = b'kart'
                    yollar.append('/kart')
                s.assertCountEqual([p for p, _ in s.istek], yollar)
                bas, *satirlar = (s.hedef / 'dosyalar.txt').read_text('utf-8-sig').splitlines()
                kayit = {ad: (int(n), sha) for ad, n, sha in (q.split('\t') for q in satirlar)}
                s.assertEqual(set(kayit), {'Misola.exe', 'Kaldir.exe', 'surum'} | set(beklenen))
                s.assertEqual(int(bas.split('\t')[1]), sum(n for n, _ in kayit.values()))
                for ad, veri in beklenen.items():
                    s.assertEqual((s.hedef / ad).read_bytes(), veri)
                    s.assertEqual(kayit[ad], (len(veri), hashlib.sha256(veri).hexdigest()))
                s.assertEqual((s.hedef / BUYUK).exists(), bool(kart or guclu))
                s.assertEqual((s.hedef / KART).exists(), bool(kart))
                s.assertFalse(any(y.name in ('fazla', 'cublas.whl', '@cublas.whl') for y in s.hedef.rglob('*')))
                s.calis('/kaldir')
                s.assertFalse(s.hedef.exists())

    def test_kisa_kopma(s):
        s.paket()
        s.hal = 'bir_kop'
        s.calis()
        s.assertEqual(s.istek, [('/ses', None), ('/ses', f'bytes={KES}-')])
        s.assertEqual((s.hedef / YER).read_bytes(), SES)

    def surdur(s, hal):
        s.paket()
        s.hal = 'kop'
        s.calis(kod=1)
        s.assertGreaterEqual(len(s.istek), 2)
        s.assertTrue(any(y.is_file() and y.read_bytes() == SES[:KES] for y in s.inen.rglob('*')))
        s.istek.clear()
        s.hal = hal
        s.calis()
        s.assertEqual(s.istek, [('/ses', f'bytes={KES}-')])
        s.assertEqual((s.hedef / YER).read_bytes(), SES)

    def test_yeniden_baslat(s):
        s.surdur('')

    def test_range_yoksay(s):
        s.surdur('yoksay')

    def test_bir_bozuk(s):
        s.paket()
        s.hal = 'bir_bozuk'
        s.calis()
        s.assertEqual(s.istek, [('/ses', None)] * 2)
        s.assertEqual((s.hedef / YER).read_bytes(), SES)

    def hata(s, hal):
        s.paket()
        s.calis()
        once = {y: y.read_bytes() for y in s.hedef.rglob('*') if y.is_file()}
        s.ver['/ses'] = b'yeni'
        s.paket('2', liste=satir(YER, b'yeni', s.url + '/ses'))
        s.istek.clear()
        s.hal = hal
        s.calis(kod=1)
        s.assertTrue(s.istek)
        s.assertEqual(once, {y: y.read_bytes() for y in s.hedef.rglob('*') if y.is_file()})

    def test_bozuk(s):
        s.hata('bozuk')
        s.assertEqual(s.istek, [('/ses', None)] * 2)
        s.assertFalse(any(y.is_file() and y.read_bytes() == b'!eni' for y in s.inen.rglob('*')))

    def test_404(s):
        s.hata('404')

    def test_hep_ayni_yerde_kopan(s):
        """Kaldığı yerden sürdürmeyen ve hep aynı yerde kopan sunucuyla sonsuza dek uğraşmaz."""
        s.paket()
        s.hal = 'yoksay_kop'
        s.calis(kod=1)
        s.assertLess(len(s.istek), 10)
        s.assertFalse(s.hedef.exists())

    def test_yonlendirme(s):
        s.yon['/git'] = '/ses'
        s.paket(liste=satir(YER, SES, s.url + '/git'))
        s.calis()
        s.assertEqual([p for p, _ in s.istek], ['/git', '/ses'])
        s.assertEqual((s.hedef / YER).read_bytes(), SES)
        s.istek.clear()
        # Şifresiz adrese giden yönlendirmeye hiç istek gitmez. localhost de yerel sunucudur, izinli yazımı 127.0.0.1.
        s.ver['/yeni'] = b'yeni'
        s.yon['/git'] = s.url.replace('127.0.0.1', 'localhost') + '/yeni'
        s.paket('2', liste=satir(YER, b'yeni', s.url + '/git'))
        s.calis(kod=1)
        s.assertEqual([p for p, _ in s.istek], ['/git'])
        s.assertEqual((s.hedef / 'surum').read_text(), '1')

    def test_yabanci_yedek(s):
        """Adı Misola.eski olan ama bizim koymadığımız klasöre dokunulmaz."""
        y = s.kok / 'Hedef.eski' / 'benim.txt'
        y.parent.mkdir()
        y.write_bytes(b'benim')
        s.paket()
        for surum in ('1', '2'):
            s.paket(surum)
            s.calis()
            s.assertEqual((s.hedef / 'surum').read_text(), surum)
            s.assertEqual(y.read_bytes(), b'benim')
            s.assertFalse((s.hedef / 'benim.txt').exists())
        s.assertEqual([q.name for q in s.kok.glob('Hedef.*')], ['Hedef.eski'])
        # İçinde başka bir programın aynı adlı listesi olsa da.
        y.with_name('dosyalar.txt').write_text('Dosyalarım\nbenim.txt\n', 'utf-8')
        s.calis()
        s.assertEqual(len(list(y.parent.iterdir())), 2)

    def test_baglanti_klasoru(s):
        """Kurulum klasöründeki bir alt klasör başka yere bağlanmışsa oradaki dosyalar silinmez."""
        s.paket()
        s.calis()
        dis = s.kok / 'dis'
        (s.hedef / YER).parent.rename(dis)
        subprocess.run(['cmd', '/c', 'mklink', '/J', str((s.hedef / YER).parent), str(dis)], check=True, capture_output=True)
        s.calis('/kaldir')
        s.assertEqual((dis / 'model.bin').read_bytes(), SES)

    def test_yan_klasor_baglantisi(s):
        """Yeni sürümün hazırlandığı klasör başka yere bağlanmışsa kurulum durur, oraya dokunmaz."""
        s.paket()
        s.calis()
        dis = s.kok / 'dis'
        dis.mkdir()
        for ad in ('dosyalar.txt', 'Misola.exe'):
            (dis / ad).write_bytes((s.hedef / ad).read_bytes())
        s.paket('2')
        for ad in ('Hedef.yeni', 'Hedef.eski', 'Hedef.eski.misola'):
            with s.subTest(ad=ad):
                y = s.kok / ad
                subprocess.run(['cmd', '/c', 'mklink', '/J', str(y), str(dis)], check=True, capture_output=True)
                s.calis(kod=1)
                y.rmdir()
                s.assertEqual(len(list(dis.iterdir())), 2)
                s.assertEqual((s.hedef / 'surum').read_text(), '1')

    def test_kilitli_kisayol(s):
        s.paket()
        s.calis()
        with open(s.kok / 'Menu.lnk', 'rb'):            # açık dosya silinemez
            s.calis('/kaldir')
        s.assertTrue((s.kok / 'Menu.lnk').exists())
        s.assertFalse(s.hedef.exists() or (s.kok / 'Masa.lnk').exists())
        with s.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, s.ana + '\\Kaldir')

    def test_kisayol_yazilamiyor(s):
        """Menüye yazılamıyorsa kurulum yarım kalmaz, kısayol masaüstüne konur ve kaldırılabilir."""
        (s.kok / 'Menu.lnk').mkdir()
        s.paket()
        s.calis('/masasiz')
        s.assertTrue((s.kok / 'Masa.lnk').is_file())
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, s.ana + '\\Kaldir') as k:
            s.assertIn('Kaldir.exe', winreg.QueryValueEx(k, 'UninstallString')[0])

    def test_bozuk_onbellek(s):
        """Arşivden çıkmış ama içi bozulmuş dosya aynı boyda diye kurulmaz."""
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z:
            z.writestr(DLL, b'kart')
        s.ver['/kart'] = b.getvalue()
        s.paket(liste=satir('@cublas.whl', b.getvalue(), s.url + '/kart', 'kart') + satir(KART, b'kart', '@cublas.whl!' + DLL, 'kart'))
        s.inen.mkdir()
        (s.inen / hashlib.sha256(b'kart').hexdigest()).write_bytes(b'bozu')
        s.calis(ortam=dict(s.ortam, MISOLA_KART='1'))
        s.assertEqual((s.hedef / KART).read_bytes(), b'kart')

    def test_disari(s):
        s.paket()
        s.calis()
        s.paket('2', liste=satir('../disari', SES, s.url + '/ses'))
        s.calis(kod=1)
        s.assertFalse((s.kok / 'disari').exists())
        s.assertEqual((s.hedef / 'surum').read_text(), '1')

    def test_guncelle(s):
        s.paket()
        s.calis()
        s.istek.clear()
        s.paket('2')
        s.calis()
        s.assertEqual(s.istek, [])
        s.assertEqual((s.hedef / 'surum').read_text(), '2')
        s.assertEqual((s.hedef / YER).read_bytes(), SES)
        (s.hedef / YER).write_bytes(b'?' * len(SES))
        s.calis()
        s.assertEqual(s.istek, [('/ses', None)])
        s.assertEqual((s.hedef / YER).read_bytes(), SES)

    def test_kaldir_exe(s):
        s.paket()
        s.calis()
        yabanci = (s.hedef / YER).with_name('benim.txt')
        yabanci.write_bytes(b'benim')
        subprocess.run([s.hedef / 'Kaldir.exe', '/sessiz'], cwd=s.kok, env=s.ortam, timeout=30, check=True)
        for _ in range(300):
            if not (s.kok / 'Menu.lnk').exists() and not (s.hedef / 'dosyalar.txt').exists():
                break
            time.sleep(.05)
        s.assertEqual(yabanci.read_bytes(), b'benim')
        s.assertEqual([y for y in s.hedef.rglob('*') if y.is_file()], [yabanci])

    def test_kapanmiyor(s):
        s.paket('1')
        s.calis()
        s.paket('2')
        with subprocess.Popen([s.hedef / 'Misola.exe'], cwd=s.kok, env=s.ortam) as p:
            try:
                for _ in range(100):
                    if (s.kok / 'hazir').exists():
                        break
                    time.sleep(.05)
                s.assertTrue((s.kok / 'hazir').exists())
                for a in [(), ('/kaldir', '/veriyi')]:
                    bas = time.monotonic()
                    s.calis(*a, kod=1)
                    s.assertGreaterEqual(time.monotonic() - bas, 45)
                    s.assertIsNone(p.poll())
                    s.assertEqual((s.hedef / 'surum').read_text(), '1')
                    s.assertEqual((s.kok / 'istek').read_text(), '--kapat')
                    s.assertIn('Misola kapanamadı. Saatin yanındaki simgesinden Çık de, sonra yeniden dene.',
                               (s.kok / 'misola-kurulum.log').read_text('utf-8'))
            finally:
                (s.kok / 'bitir').touch()
        s.calis('/kaldir')

    def test_kur(s):
        s.paket('1')
        s.calis(kod=2, ortam=dict(s.ortam, MISOLA_DENEME=''))
        s.assertFalse(s.hedef.exists())
        s.calis('/hedef:' + str(s.kok / 'baska'))
        s.assertTrue((s.kok / 'Menu.lnk').exists() and (s.kok / 'Masa.lnk').exists())
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, s.ana + '\\Run') as k:
            s.assertIn(str(s.hedef), winreg.QueryValueEx(k, 'Misola')[0])
        s.paket('2', True)
        s.calis(kod=1)
        s.assertEqual((s.hedef / 'surum').read_text(), '1')
        s.paket('2')
        s.calis('/masasiz')
        s.assertEqual((s.hedef / 'surum').read_text(), '2')
        s.assertFalse((s.kok / 'Masa.lnk').exists())
        s.veri.mkdir(exist_ok=True)
        (s.veri / 'ayar.json').touch()
        s.calis('/kaldir')
        s.assertTrue((s.veri / 'ayar.json').exists())
        s.assertFalse(s.hedef.exists() or (s.kok / 'Menu.lnk').exists())
        with s.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, s.ana + '\\Kaldir')

    def test_veri(s):
        s.paket()
        i = '0123456789abcdefabcd'
        silinecek = ['ayar.json', 'nota.wav', 'misola.log', f'ses/{i}.opus',
                     f'kayit/{i}.pcm', f'kayit/{i}.adli', f'kayit/{i}.sor', 'paylas/Not.md', 'paylas/Ev.md']
        silinecek += [d + '.db' + e for d in ('misola', 'anlam') for e in ('', '-wal', '-shm')]
        kalan = ['anım.md', 'özel.txt', 'esit.anahtar', f'cop/{i}.md', 'cop/benim.md', 'ses/müzik.opus', 'paylas/benim.md', 'alt/ayar.json']
        for ad in silinecek + kalan:
            y = s.veri / ad
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b'benim')
        (s.veri / 'paylas/Not.md').write_text('Ev, 2 Mart 2026 10.22\n\nNot\n', 'utf-8')
        (s.veri / 'paylas/Ev.md').write_text('## Ev\n\n- 2 Mart 2026 10.22: Not\n', 'utf-8')
        s.calis('/kaldir', '/veriyi')
        for ad in silinecek + ['kayit']:
            s.assertFalse((s.veri / ad).exists(), ad)
        for ad in kalan:
            s.assertEqual((s.veri / ad).read_bytes(), b'benim')
            (s.veri / ad).unlink()
        (s.veri / 'alt').rmdir()
        s.calis('/kaldir', '/veriyi')
        s.assertFalse(s.veri.exists())


if __name__ == '__main__':
    unittest.main()
