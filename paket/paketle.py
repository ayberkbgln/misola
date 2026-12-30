"""Kurulum dosyasını üretir. İnternete çıkmaz, bilgisayarda duran parçaları toplar.
Kullanım: ortam\\Scripts\\python.exe -X utf8 paket\\paketle.py <geçici klasör> uygulama|kurulum|resim [çıktı]
uygulama: Python istemeyen klasör ve indirme listesi. kurulum: tek Misola-Kurulum.exe."""
import hashlib, json, os, re, shutil, struct, subprocess, sys, time, zipfile
from importlib import metadata
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
from misola import SURUM
import indir

MOTOR = Path(os.environ.get('MISOLA_MOTOR') or KOK / 'motor')

GECICI = Path(sys.argv[1]).resolve() if __name__ == '__main__' else KOK / 'tmp'
CIKAN = GECICI / 'dist' / 'Misola'
CSC = Path(os.environ.get('WINDIR', '')) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
AT = ['tkinter', 'sympy', 'mpmath', 'hf_xet', 'PIL', 'matplotlib', 'scipy', 'torch', 'pandas', 'IPython', 'setuptools', 'pkg_resources', 'pip', 'pytest', 'transformers', 'tensorflow',
      'mcp', 'aiohttp', 'uvicorn', 'starlette', 'fastapi', 'flask', 'werkzeug', 'pydantic', 'pydantic_core', 'websockets', 'watchfiles', 'jsonschema', 'clr', 'clr_loader', 'pythonnet',
      'winloop', 'httptools', 'jinja2', 'markupsafe', 'rpds', 'multidict', 'yarl', 'fsspec', 'gradio', 'numba', 'cv2', 'sklearn', 'PyQt5', 'PyQt6', 'PySide2', 'win32com', 'pythoncom', 'onnxruntime.quantization', 'onnxruntime.transformers', 'onnxruntime.tools', 'numpy.f2py', 'av', 'nvidia']


def qt():
    from PySide6.QtWidgets import QApplication
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    return QApplication([])


def simge(yol):
    """Her boyu ayrı çizilmiş .ico"""
    from PySide6.QtCore import QBuffer, QIODevice
    from misola.uygulama import uygulama_simgesi
    s, L = uygulama_simgesi(), []
    for n in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        b = QBuffer()
        b.open(QIODevice.OpenModeFlag.WriteOnly)
        s.pixmap(n, n).save(b, 'PNG')
        L.append((n, bytes(b.data())))
    yer, bas = 6 + 16 * len(L), b''
    for n, v in L:
        bas += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(v), yer)
        yer += len(v)
    yol.write_bytes(struct.pack('<HHH', 0, 1, len(L)) + bas + b''.join(v for _, v in L))


def surum_dosyasi(yol):
    n = tuple(int(q) for q in (SURUM + '.0').split('.'))
    yol.write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={n}, prodvers={n}, mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
kids=[StringFileInfo([StringTable('041F04B0', [StringStruct('FileDescription', 'Misola'), StringStruct('ProductName', 'Misola'), StringStruct('FileVersion', '{SURUM}'), StringStruct('ProductVersion', '{SURUM}'), StringStruct('OriginalFilename', 'Misola.exe')])]),
VarFileInfo([VarStruct('Translation', [0x041F, 1200])])])""", 'utf-8')


def indirme_listesi():
    satirlar = list(indir.indirilecek())
    yerler = set()
    for yer, boy, sha, kosul, adres in satirlar:
        if (yer.lower() in yerler or not yer.startswith(('_internal/', '@')) or '..' in yer.split('/')
                or '\\' in yer or boy <= 0 or not re.fullmatch('[0-9a-f]{64}', sha)
                or kosul not in ('hep', 'buyuk', 'kart') or re.search(r'[\r\n\t]', yer + adres)):
            raise ValueError(f'Geçersiz indirme: {yer}')
        if not adres.startswith('https://'):
            arsiv, _, ad = adres.partition('!')
            if arsiv != indir.ARSIV[0] or arsiv not in yerler or yer != '_internal/motor/' + ad or kosul != 'kart':
                raise ValueError(f'Geçersiz arşiv: {adres}')
        yerler.add(yer.lower())
    if len(satirlar) != 16:
        raise ValueError('İndirme listesi eksik')
    return ''.join('\t'.join(map(str, q)) + '\n' for q in satirlar)


def icerik(boylar, liste):
    """Hem PyInstaller çıktısı hem de exe içindeki zip aynı kurallardan geçer."""
    if liste != indirme_listesi():
        raise ValueError('indirilecek.txt uyuşmuyor')
    gereken = ['motor/duy.py', 'anlam/konular.npz', 'ad-duyma/dinle.py', 'ad-duyma/ozellik.py',
               'faster_whisper/assets/silero_vad_v6.onnx', 'yazitipi/Geologica-OFL.txt', 'yazitipi/HankenGrotesk-OFL.txt',
               'ad-duyma/misola.npz', 'lisanslar/LICENSE', 'lisanslar/LISANSLAR.md', 'lisanslar/modeller/MIT.txt', 'lisanslar/soundfile/LICENSE',
               'lisanslar/pyside6-essentials/LGPL-3.0.txt', 'lisanslar/pyside6-essentials/GPL-3.0.txt', '_soundfile_data/COPYING']
    for desen in ('Geologica*.ttf', 'Hanken*.ttf'):
        adlar = [y.name for y in (KOK / 'yazitipi').glob(desen)]
        if not adlar:
            raise ValueError(f'Yazı tipi eksik: {desen}')
        gereken.extend('yazitipi/' + ad for ad in adlar)
    for ad in ['Misola.exe', *('_internal/' + a for a in gereken)]:
        if not boylar.get(ad):
            raise ValueError(f'Dosya eksik ya da boş: {ad}')
    if not any(ad.lower().endswith('.dll') and 'sndfile' in Path(ad).name.lower() and n for ad, n in boylar.items()):
        raise ValueError('libsndfile eksik')
    inen = {q.split('\t')[0].lower() for q in liste.splitlines()}
    for ad in boylar:
        yol = ad.lower()
        if (yol.startswith(('_internal/motor/modeller/', '_internal/motor/nvidia/', '_internal/ad-duyma/model/',
                            '_internal/av/', '_internal/av.libs/', '_internal/nvidia/'))
                or yol in inen
                or Path(yol).name.startswith(('cublas', 'cudnn')) and yol.endswith('.dll')
                and yol != '_internal/ctranslate2/cudnn64_9.dll'):      # 0,3 MB'lık yükleyici, CTranslate2'nin kendi paketinde
            raise ValueError(f'Pakete girmemeli: {ad}')


def denetle(klasor):
    liste = GECICI / 'indirilecek.txt'
    if not liste.is_file():
        raise ValueError('indirilecek.txt eksik')
    icerik({y.relative_to(klasor).as_posix(): y.stat().st_size for y in klasor.rglob('*') if y.is_file()},
           liste.read_text('utf-8'))


KAYNAKLAR = ('misola/**/*.py', 'motor/duy.py', 'ad-duyma/*.py', 'ad-duyma/misola.npz', 'anlam/konular.npz', 'yazitipi/*', 'requirements.txt', 'indir.py', 'LICENSE', 'LISANSLAR.md', 'paket/paketle.py', 'paket/lisanslar/**/*')


def ozetler(kok, desenler=('**/*',)):
    return {y.relative_to(kok).as_posix(): hashlib.sha256(y.read_bytes()).hexdigest() for d in desenler for y in kok.glob(d) if y.is_file() and '__pycache__' not in y.parts}


def google(hedef):
    """Google Cloud'daki masaüstü istemcisini programın yanına yazar. MISOLA_GOOGLE_KIMLIK verilmediyse yazmaz, o pakette Drive seçeneği görünmez."""
    k = os.environ.get('MISOLA_GOOGLE_KIMLIK', '')
    print('Google Drive ile eşitleme:', 'var' if k else 'yok')
    if k:
        if not re.fullmatch(r'[\w-]+\.apps\.googleusercontent\.com', k):
            raise ValueError('MISOLA_GOOGLE_KIMLIK bir istemci kimliği değil')
        (hedef / 'google.json').write_text(json.dumps(dict(kimlik=k, sir=os.environ.get('MISOLA_GOOGLE_SIR', ''))), 'utf-8')
    return k


def lisanslar(hedef):
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    shutil.rmtree(hedef, ignore_errors=True)
    hedef.mkdir()
    for ad in ('LICENSE', 'LISANSLAR.md'):
        shutil.copy2(KOK / ad, hedef)
    (hedef / 'python').mkdir()
    y = next(y for y in (Path(sys.base_prefix) / 'LICENSE.txt', Path(os.__file__).parent / 'LICENSE.txt') if y.is_file())      # ikincisi Mac'te
    shutil.copy2(y, hedef / 'python')
    shutil.copy2(KOK / 'paket/lisanslar/python/PARCALAR.txt', hedef / 'python')      # Python'un içindeki kitaplıklar
    shutil.copytree(KOK / 'paket/lisanslar/modeller', hedef / 'modeller')
    onnx = Path(metadata.distribution('onnxruntime').locate_file('onnxruntime'))
    (hedef / 'onnxruntime').mkdir()
    for ad in ('LICENSE', 'ThirdPartyNotices.txt'):
        shutil.copy2(onnx / ad, hedef / 'onnxruntime')
    kalan = [q for q in (KOK / 'requirements.txt').read_text('utf-8').splitlines() if q and not q.startswith('#')]
    gorulen = set()
    while kalan:
        r = Requirement(kalan.pop())
        ad = canonicalize_name(r.name)
        if ad in gorulen or ad == 'av' or ad.startswith('nvidia-') or r.marker and not r.marker.evaluate({'extra': ''}):
            continue
        gorulen.add(ad)
        ek = KOK / 'paket/lisanslar' / ad               # kendi paketinde lisans metni olmayanlar
        if ek.is_dir():
            shutil.copytree(ek, hedef / ad)
        d = metadata.distribution(ad)
        kalan.extend(d.requires or ())
        for p in d.files or ():
            if (len(p.parts) < 2 or not p.parts[0].endswith('.dist-info') or '..' in p.parts
                    or not p.parts[1].lower().startswith(('license', 'licence', 'copying', 'notice', 'copyright'))):
                continue
            y = hedef.joinpath(ad, *p.parts[1:])
            y.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p.locate(), y)


def uygulama():
    q, kaynak = qt(), ozetler(KOK, KAYNAKLAR)
    GECICI.mkdir(parents=True, exist_ok=True)
    simge(GECICI / 'misola.ico')
    surum_dosyasi(GECICI / 'surum.txt')
    a = ['--noconfirm', '--clean', '--windowed', '--onedir', '--name', 'Misola', '--icon', GECICI / 'misola.ico', '--version-file', GECICI / 'surum.txt',
         '--distpath', GECICI / 'dist', '--workpath', GECICI / 'is', '--specpath', GECICI, '--paths', KOK, '--log-level', 'WARN', '--noupx',
         '--collect-data', 'faster_whisper', '--collect-binaries', 'ctranslate2', '--collect-binaries', '_soundfile_data',
         '--copy-metadata', 'onnxruntime', '--copy-metadata', 'tokenizers']
    for m in ('misola.sina', 'misola.arayuz.pencere', 'faster_whisper', 'ctranslate2', 'onnxruntime', 'tokenizers', 'soundfile', 'sounddevice', 'glob', 'zlib', 'winsound',
              'winrt.windows.applicationmodel.activation', 'winrt.windows.foundation.collections'):      # winrt parçaları birbirini koddan çağırır, PyInstaller göremez
        a += ['--hidden-import', m]
    for m in AT:
        a += ['--exclude-module', m]
    for d, h in (('anlam/konular.npz', 'anlam'), ('yazitipi', 'yazitipi'), ('ad-duyma/dinle.py', 'ad-duyma'),
                 ('ad-duyma/ozellik.py', 'ad-duyma'), ('ad-duyma/misola.npz', 'ad-duyma')):
        a += ['--add-data', f'{KOK / d}{os.pathsep}{h}']
    os.environ['PATH'] = os.pathsep.join([f"{os.environ['WINDIR']}\\System32", os.environ['WINDIR']])      # başka programların kitaplıkları karışmasın
    from PyInstaller.__main__ import run
    run([str(x) for x in [*a, KOK / 'misola' / '__main__.py']])
    ic = CIKAN / '_internal'
    for x in ('PySide6/translations', 'PySide6/plugins/imageformats', 'PySide6/plugins/iconengines', 'Qt6Pdf.dll', 'Qt6Svg.dll', 'PySide6/opengl32sw.dll'):      # kullanılmıyor
        y = ic / x
        shutil.rmtree(y) if y.is_dir() else y.unlink(missing_ok=True)
    ayni = {(y.name, y.stat().st_size) for a in ('ctranslate2', 'numpy.libs') for y in (ic / a).glob('*.dll')}
    for y in ic.glob('*.dll'):                          # aynı kitaplık kendi klasöründe de var
        if (y.name, y.stat().st_size) in ayni:
            y.unlink()
    m = ic / 'motor'
    m.mkdir(exist_ok=True)
    shutil.copy2(KOK / 'motor/duy.py', m)
    lisanslar(ic / 'lisanslar')
    google(ic)
    (GECICI / 'indirilecek.txt').write_bytes(indirme_listesi().encode())
    denetle(CIKAN)
    if kaynak != ozetler(KOK, KAYNAKLAR):
        raise ValueError('Derleme sürerken kaynak değişti, yeniden çalıştır')
    (GECICI / 'derleme.json').write_text(json.dumps(dict(kaynak=kaynak, cikan=ozetler(CIKAN)), indent=1), 'utf-8')
    L = [(y.stat().st_size, y.relative_to(CIKAN).as_posix()) for y in CIKAN.rglob('*') if y.is_file()]
    print(len(L), 'dosya', round(sum(n for n, _ in L) / 2 ** 20), 'MB')
    for n, y in sorted(L, reverse=True)[:22]:
        print(f'{n / 2 ** 20:8.1f}', y)


def yazilar():
    """Kurulum penceresindeki sözler, uygulamanın kendi yazı tipleriyle çizgiye çevrilir. Satır: ad, en, yol (100 px boyda)."""
    from PySide6.QtGui import QFontMetricsF, QPainterPath
    from misola.arayuz.ortak import tip, yazitipleri
    yazitipleri()
    L = []

    def ekle(ad, t, f):
        y = QPainterPath()
        y.addText(0, 0, f, t)
        o, i = [], 0
        while i < y.elementCount():
            e = y.elementAt(i)
            k = {0: 'M', 1: 'L', 2: 'C'}[e.type.value]
            n = [y.elementAt(i + j) for j in range(3 if k == 'C' else 1)]
            o.append(k + ' '.join(f'{a.x:.2f},{a.y:.2f}' for a in n))
            i += len(n)
        L.append(f"{ad}\t{QFontMetricsF(f).horizontalAdvance(t):.2f}\tF1 {''.join(o)}")
    for t in ('Misola', 'Hazır', 'Güncellendi', 'Kaldırıldı', 'Olmadı'):
        ekle('b:' + t, t, tip(100, 300, True))
    for t in ('Kur', 'Güncelle', 'Vazgeç', 'Aç', 'Kapat', 'Kaldır', 'Yeniden dene'):
        ekle('d:' + t, t, tip(100, 600))
    for t in ('Bilgisayar açılınca başlasın', 'Masaüstüne kısayol koy', 'Ayarları ve ses kayıtlarını da sil', 'İndiriliyor', 'Kuruluyor', 'Kaldırılıyor', 'Kaldırılsın mı? Notların silinmez.', 'Yazıya dönmemiş ses notların da silinir.',
              'Notların yerinde duruyor', 'Yazılı notların yerinde duruyor', 'Ctrl+Alt+M’ye bas, konuş', 'GB', 'GB indirir,', 'GB yer kaplar', *'0123456789%,/'):
        ekle(t, t, tip(100))
    return '\n'.join(L)


def derle(cikan, deneme=False, paket=False):
    """Windows'la gelen C# derleyicisi yeter."""
    w = CSC.parent / 'WPF'
    surum = GECICI / 'surum.cs'
    kaynak = KOK / 'paket/Kurulum.cs'
    bilgi = f"""using System.Reflection;
[assembly: AssemblyVersion("{SURUM}.0")]
[assembly: AssemblyFileVersion("{SURUM}.0")]
[assembly: AssemblyInformationalVersion("{SURUM}")]
"""
    if 'AssemblyProduct(' not in kaynak.read_text('utf-8'):
        bilgi += '[assembly: AssemblyProduct("Misola")]'
    surum.write_text(bilgi, 'utf-8')
    ek = [f'/resource:{GECICI / ad},{ad}' for ad in ('Misola.paket', 'indirilecek.txt')] if paket else []
    subprocess.run([str(CSC), '/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/codepage:65001', '/utf8output', f'/out:{cikan}', f"/win32icon:{GECICI / 'misola.ico'}", f"/win32manifest:{KOK / 'paket/Kurulum.manifest'}",
                    f"/resource:{GECICI / 'yazi.txt'},yazi.txt", f"/resource:{GECICI / 'misola.ico'},misola.ico", *(f"/reference:{w / d}.dll" for d in ('PresentationCore', 'PresentationFramework', 'WindowsBase')),
                    '/reference:System.Xaml.dll', '/reference:System.dll', '/reference:System.Core.dll', '/reference:System.IO.Compression.dll', *(['/define:DENEME'] if deneme else []), *ek, str(surum), str(kaynak)], check=True)


def resim():
    """Pencerenin her halini resme çizer: resim klasörü üçüncü sözdür."""
    q = qt()
    simge(GECICI / 'misola.ico')
    (GECICI / 'yazi.txt').write_text(yazilar(), 'utf-8')
    derle(GECICI / 'resim.exe', True)
    subprocess.run([str(GECICI / 'resim.exe'), '/resim', sys.argv[3]], check=True,
                   env=dict(os.environ, MISOLA_DENEME=str(GECICI)))


def kurulum():
    denetle(CIKAN)
    q = qt()
    L = sorted((y.relative_to(CIKAN).as_posix(), y) for y in CIKAN.rglob('*') if y.is_file() and y.name not in ('Kaldir.exe', 'dosyalar.txt'))
    (GECICI / 'yazi.txt').write_text(yazilar(), 'utf-8')
    kok = GECICI / 'Kaldir.exe'
    derle(kok)
    L.append(('Kaldir.exe', kok))
    d = Path(sys.argv[3]) if len(sys.argv) > 3 else KOK / 'Kurulum'
    d.mkdir(parents=True, exist_ok=True)
    g, t, liste = GECICI / 'Misola.tmp', time.perf_counter(), []
    with zipfile.ZipFile(g, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for ad, y in L:
            oz = hashlib.sha256()
            i = zipfile.ZipInfo(ad, (2026, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            i.file_size = y.stat().st_size
            with open(y, 'rb') as a, z.open(i, 'w') as b:
                while v := a.read(1 << 22):
                    oz.update(v)
                    b.write(v)
            liste.append(f'{ad}\t{i.file_size}\t{oz.hexdigest()}')
        toplam = sum(int(q.split('\t')[1]) for q in liste)
        z.writestr('dosyalar.txt', '\n'.join([f'{SURUM}\t{toplam}', *liste]) + '\n')
    g.replace(GECICI / 'Misola.paket')
    exe = d / 'Misola-Kurulum.exe'
    derle(exe, paket=True)
    print(exe, f"{exe.stat().st_size / 2 ** 20:.1f} MB, {len(liste)} dosya, {time.perf_counter() - t:.0f} sn")


if __name__ == '__main__':
    globals()[sys.argv[2]]()
