"""Kurulum dosyasını üretir. İnternete çıkmaz, bilgisayarda duran parçaları toplar.
Kullanım: ortam\\Scripts\\python.exe -X utf8 paket\\paketle.py <geçici klasör> uygulama|kurulum|resim [çıktı]
uygulama: Python istemeyen klasör (PyInstaller). kurulum: o klasörü Kurulum/ içine çevirir (küçük kurulum programı ve yanında Misola.paket)."""
import hashlib, os, shutil, struct, subprocess, sys, time, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
from misola import SURUM
from misola.yazi import MOTOR                           # sesi yazıya çeviren bölüm

GECICI = Path(sys.argv[1]).resolve() if __name__ == '__main__' else KOK / 'tmp'
CIKAN = GECICI / 'dist' / 'Misola'
CSC = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
AT = ['tkinter', 'sympy', 'mpmath', 'hf_xet', 'PIL', 'matplotlib', 'scipy', 'torch', 'pandas', 'IPython', 'setuptools', 'pkg_resources', 'pip', 'pytest', 'transformers', 'tensorflow',
      'mcp', 'aiohttp', 'uvicorn', 'starlette', 'fastapi', 'flask', 'werkzeug', 'pydantic', 'pydantic_core', 'websockets', 'watchfiles', 'jsonschema', 'clr', 'clr_loader', 'pythonnet',
      'winloop', 'httptools', 'jinja2', 'markupsafe', 'rpds', 'multidict', 'yarl', 'fsspec', 'gradio', 'numba', 'cv2', 'sklearn', 'PyQt5', 'PyQt6', 'PySide2', 'win32com', 'pythoncom', 'onnxruntime.quantization', 'onnxruntime.transformers', 'onnxruntime.tools', 'numpy.f2py', 'av.__main__']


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


def denetle(klasor):
    ic = klasor / '_internal'
    yollar = [klasor / 'Misola.exe', ic / 'motor/duy.py', ic / 'anlam/model_int8.onnx',
              ic / 'anlam/tokenizer.json', ic / 'anlam/konular.npz', ic / 'ad-duyma/dinle.py',
              ic / 'ad-duyma/ozellik.py', ic / 'ad-duyma/misola.npz']
    for d in ('whisper-turbo', 'whisper-small'):
        yollar.extend(ic / 'motor/modeller' / d / ad for ad in ('model.bin', 'config.json', 'tokenizer.json'))
    # Model ve yazı tipi dosyalarının tam adları sürüme göre değişebilir.
    for d, desen in [('ad-duyma/model', '*.onnx'), ('yazitipi', 'Geologica*.ttf'), ('yazitipi', 'Hanken*.ttf')]:
        adlar = {y.name for kok in (KOK, ic) for y in (kok / d).glob(desen) if y.is_file()}
        if not adlar:
            raise ValueError(f'Dosya eksik: {d}/{desen}')
        yollar.extend(ic / d / ad for ad in adlar)
    for y in yollar:
        if not y.is_file() or not y.stat().st_size:
            raise ValueError(f'Dosya eksik ya da boş: {y}')


def uygulama():
    q = qt()
    GECICI.mkdir(parents=True, exist_ok=True)
    simge(GECICI / 'misola.ico')
    surum_dosyasi(GECICI / 'surum.txt')
    a = ['--noconfirm', '--clean', '--windowed', '--onedir', '--name', 'Misola', '--icon', GECICI / 'misola.ico', '--version-file', GECICI / 'surum.txt',
         '--distpath', GECICI / 'dist', '--workpath', GECICI / 'is', '--specpath', GECICI, '--paths', KOK, '--log-level', 'WARN', '--noupx',
         '--collect-data', 'faster_whisper', '--collect-binaries', 'ctranslate2', '--copy-metadata', 'onnxruntime', '--copy-metadata', 'tokenizers']
    for m in ('misola.sina', 'misola.arayuz.pencere', 'faster_whisper', 'ctranslate2', 'onnxruntime', 'tokenizers', 'av', 'sounddevice', 'glob', 'zlib', 'winsound'):
        a += ['--hidden-import', m]
    for m in AT:
        a += ['--exclude-module', m]
    for d in ('anlam', 'yazitipi'):
        a += ['--add-data', f'{KOK / d}{os.pathsep}{d}']
    for d, h in (('dinle.py', ''), ('ozellik.py', ''), ('misola.npz', ''), ('model', '/model')):
        a += ['--add-data', f"{KOK / 'ad-duyma' / d}{os.pathsep}ad-duyma{h}"]
    os.environ['PATH'] = os.pathsep.join([f"{os.environ['WINDIR']}\\System32", os.environ['WINDIR']])      # başka programların kitaplıkları karışmasın
    from PyInstaller.__main__ import run
    run([str(x) for x in [*a, KOK / 'misola' / '__main__.py']])
    ic = CIKAN / '_internal'
    for x in ('PySide6/translations', 'PySide6/plugins/imageformats', 'PySide6/plugins/iconengines', 'Qt6Pdf.dll', 'Qt6Svg.dll', 'PySide6/opengl32sw.dll'):      # kullanılmıyor
        y = ic / x
        shutil.rmtree(y) if y.is_dir() else y.unlink(missing_ok=True)
    ayni = {(y.name, y.stat().st_size) for a in ('ctranslate2', 'av.libs', 'numpy.libs') for y in (ic / a).glob('*.dll')}
    for y in ic.glob('*.dll'):                          # aynı kitaplık kendi klasöründe de var
        if (y.name, y.stat().st_size) in ayni:
            y.unlink()
    m = ic / 'motor'
    (m / 'modeller').mkdir(parents=True)
    shutil.copy2(MOTOR / 'duy.py', m)
    for d in ('whisper-turbo', 'whisper-small'):
        shutil.copytree(MOTOR / 'modeller' / d, m / 'modeller' / d)
    (m / 'nvidia/cublas/bin').mkdir(parents=True)
    for d in ('cublas64_12.dll', 'cublasLt64_12.dll'):  # cudnn ve nvblas denendi: hiç yüklenmiyor, 726 MB yer tutuyordu
        shutil.copy2(Path(sys.prefix) / 'Lib/site-packages/nvidia/cublas/bin' / d, m / 'nvidia/cublas/bin')
    denetle(CIKAN)
    L = [(y.stat().st_size, y.relative_to(CIKAN).as_posix()) for y in CIKAN.rglob('*') if y.is_file()]
    print(len(L), 'dosya', round(sum(n for n, _ in L) / 2 ** 20), 'MB')
    for n, y in sorted(L, reverse=True)[:22]:
        print(f'{n / 2 ** 20:8.1f}', y)


def yazilar(gb):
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
    for t in ('Bilgisayar açılınca başlasın', 'Masaüstüne kısayol koy', 'Ayarları ve ses kayıtlarını da sil', 'Kuruluyor', 'Kaldırılıyor', 'Kaldırılsın mı? Notların silinmez.',
              'Notların yerinde duruyor', 'Ctrl+Alt+M’ye bas, konuş', '%', *'0123456789'):
        ekle(t, t, tip(100))
    ekle('yer', f'{gb:.1f} GB yer kaplar'.replace('.', ','), tip(100))
    return '\n'.join(L)


def derle(cikan, deneme=False):
    """Windows'la gelen C# derleyicisi yeter."""
    w = CSC.parent / 'WPF'
    subprocess.run([str(CSC), '/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/codepage:65001', '/utf8output', f'/out:{cikan}', f"/win32icon:{GECICI / 'misola.ico'}", f"/win32manifest:{KOK / 'paket/Kurulum.manifest'}",
                    f"/resource:{GECICI / 'yazi.txt'},yazi.txt", f"/resource:{GECICI / 'misola.ico'},misola.ico", *(f"/reference:{w / d}.dll" for d in ('PresentationCore', 'PresentationFramework', 'WindowsBase')),
                    '/reference:System.Xaml.dll', '/reference:System.dll', '/reference:System.Core.dll', '/reference:System.IO.Compression.dll', *(['/define:DENEME'] if deneme else []), str(KOK / 'paket/Kurulum.cs')], check=True)


def resim():
    """Pencerenin her halini resme çizer: resim klasörü üçüncü sözdür."""
    q = qt()
    simge(GECICI / 'misola.ico')
    (GECICI / 'yazi.txt').write_text(yazilar(3.2), 'utf-8')
    derle(GECICI / 'resim.exe', True)
    subprocess.run([str(GECICI / 'resim.exe'), '/resim', sys.argv[3]], check=True,
                   env=dict(os.environ, MISOLA_DENEME=str(GECICI)))


def kurulum():
    denetle(CIKAN)
    q = qt()
    L = sorted((y.relative_to(CIKAN).as_posix(), y) for y in CIKAN.rglob('*') if y.is_file() and y.name not in ('Kaldir.exe', 'dosyalar.txt'))
    (GECICI / 'yazi.txt').write_text(yazilar(sum(y.stat().st_size for _, y in L) / 2 ** 30), 'utf-8')
    kok = GECICI / 'kurucu.exe'
    derle(kok)
    L.append(('Kaldir.exe', kok))
    d = Path(sys.argv[3]) if len(sys.argv) > 3 else KOK / 'Kurulum'
    d.mkdir(parents=True, exist_ok=True)
    g, t, liste = d / 'Misola.tmp', time.perf_counter(), []
    with zipfile.ZipFile(g, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for ad, y in L:
            oz = hashlib.sha256()
            i = zipfile.ZipInfo(ad, (2026, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_STORED if y.suffix == '.bin' else zipfile.ZIP_DEFLATED      # ses modelleri sıkışmıyor
            i.file_size = y.stat().st_size
            with open(y, 'rb') as a, z.open(i, 'w') as b:
                while v := a.read(1 << 22):
                    oz.update(v)
                    b.write(v)
            liste.append(f'{ad}\t{i.file_size}\t{oz.hexdigest()}')
        toplam = sum(int(q.split('\t')[1]) for q in liste)
        z.writestr('dosyalar.txt', '\n'.join([f'{SURUM}\t{toplam}', *liste]) + '\n')
    os.replace(g, d / 'Misola.paket')
    shutil.copyfile(kok, d / 'Misola Kurulum.exe')
    print(d, f"{(d / 'Misola.paket').stat().st_size / 2 ** 30:.2f} GB, {len(liste)} dosya, {time.perf_counter() - t:.0f} sn")


if __name__ == '__main__':
    globals()[sys.argv[2]]()
