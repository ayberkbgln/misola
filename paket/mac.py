"""Mac kurulum dosyasını üretir: içinde Misola.app olan Misola.dmg. İnternete çıkmaz, bilgisayarda duran parçaları toplar. Apple işlemcili Mac'te çalışır.
Kullanım: ortam/bin/python paket/mac.py <geçici klasör> uygulama|kurulum [çıktı]
MISOLA_IMZA: codesign kimliği. Verilmezse program yalnız bu Mac'te açılır. Başka Mac'lerde uyarısız açılması için 'Developer ID Application' kimliği ve Apple onayı gerekir."""
import json, os, plistlib, re, shutil, subprocess, sys
from importlib import metadata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import indir
from misola import SURUM
from paketle import AT, KAYNAKLAR, KOK, google, lisanslar, ozetler, qt

KIMLIK, MODELLER = 'app.misola', Path(os.environ.get('MISOLA_MODEL_KOK') or KOK)
BILGI = dict(
    CFBundleIdentifier=KIMLIK, CFBundleName='Misola', CFBundleDisplayName='Misola', CFBundleShortVersionString=SURUM, CFBundleVersion=SURUM,
    CFBundleDevelopmentRegion='tr', CFBundleLocalizations=['tr'], LSApplicationCategoryType='public.app-category.productivity',
    LSUIElement=True,                                   # pencere kapalıyken yalnız menü çubuğunda durur
    NSHighResolutionCapable=True, NSRequiresAquaSystemAppearance=False, NSMicrophoneUsageDescription='Notunu söyleyebilmen için. Ses bu Mac’ten çıkmaz.',
    NSDocumentsFolderUsageDescription='Seçtiğin not klasörünü okuyup yazmak için.', NSDesktopFolderUsageDescription='Seçtiğin not klasörünü okuyup yazmak için.', NSRemovableVolumesUsageDescription='Seçtiğin not klasörünü okuyup yazmak için.')
YETKI = {'com.apple.security.device.audio-input': True}


def modeller():
    """Pakete girecek modeller. Büyük model ekran kartı ister, Mac'e konmaz."""
    for yer, _, sha, boy in indir.DOSYALAR:
        if '/whisper-turbo/' not in yer:
            yield yer, sha, boy


def calistir(*a, **k):
    return subprocess.run([str(x) for x in a], check=True, **k)


def ikili(y):
    return y.is_file() and not y.is_symlink() and open(y, 'rb').read(4) in (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe')


def en_dusuk(app):
    """Programın açılabileceği en eski macOS. Derlemede kullanılan Python yeni macOS için yapılmışsa program da eskisinde açılmaz: python-build-standalone eskilerde de çalışır, Homebrew'unki çalışmaz.
    Her dosya en düşük sürümünü içinde taşır, paketler ayrıca adında yazar. En yükseği geçerlidir."""
    ic, V = app / 'Contents/Frameworks', [(13, 0)]
    for d in metadata.distributions():
        if (ic / re.sub(r'[-.]+', '_', d.metadata['Name'])).is_dir() or d.metadata['Name'].startswith('PySide6'):
            V += sorted((int(a), int(b)) for a, b in re.findall(r'macosx_(\d+)_(\d+)_(?:arm64|universal2)', d.read_text('WHEEL') or ''))[:1]
    L = [str(y) for y in app.rglob('*') if ikili(y)]
    t = subprocess.run(['/usr/bin/otool', '-arch', 'arm64', '-l', *L], check=True, capture_output=True, text=True).stdout
    V += [(int(a), int(b)) for a, b in re.findall(r'(?:minos|LC_VERSION_MIN_MACOSX\n +cmdsize \d+\n +version) (\d+)\.(\d+)', t)]
    return '{}.{}'.format(*max(V))


def simge(gecici):
    """Mac simgesinde kutu, kenarlardan 1024'te 100 içeride durur."""
    from misola.uygulama import uygulama_resmi
    k = gecici / 'misola.iconset'
    k.mkdir(parents=True, exist_ok=True)
    for n in (16, 32, 128, 256, 512):
        for kat in (1, 2):
            b = n * kat
            if not uygulama_resmi(b, round(b * 100 / 1024)).save(str(k / f"icon_{n}x{n}{'@2x' if kat == 2 else ''}.png"), 'PNG'):
                raise OSError('Simge yazılamadı')
    calistir('/usr/bin/iconutil', '-c', 'icns', '-o', gecici / 'misola.icns', k)


def imzala(app, gecici):
    """İçeriden dışarıya imzalar. Developer ID ile Apple'ın onayı için gereken koruma da açılır."""
    kim, y = os.environ.get('MISOLA_IMZA') or '-', gecici / 'yetki.plist'
    y.write_bytes(plistlib.dumps(YETKI))
    ek = [] if kim == '-' else ['--options', 'runtime', '--timestamp' if kim.startswith('Developer ID') else '--timestamp=none']
    imza = ['/usr/bin/codesign', '--force', '--sign', kim, *ek]
    ic = app / 'Contents'
    L = [a for a in ic.rglob('*') if ikili(a) and (a.suffix in ('.so', '.dylib') or '.framework/' in str(a))]
    for i in range(0, len(L), 60):
        calistir(*imza, *L[i:i + 60], capture_output=True)
    for a in sorted((a for a in ic.rglob('*.framework') if a.is_dir() and not a.is_symlink()), key=lambda a: -len(a.parts)):
        calistir(*imza, a, capture_output=True)
    calistir(*imza, '--entitlements', y, app)
    calistir('/usr/bin/codesign', '--verify', '--deep', '--strict', app)


def denetle(app):
    ic = app / 'Contents/Frameworks'                    # programın kendi klasörü; veriler Resources'ta durur, burada bağı vardır
    for ad, _, boy in modeller():
        if not (ic / ad).is_file() or (ic / ad).stat().st_size != boy:
            raise ValueError(f'Model eksik ya da boyu yanlış: {ad}')
    for ad in ('motor/duy.py', 'anlam/konular.npz', 'ad-duyma/dinle.py', 'ad-duyma/ozellik.py', 'ad-duyma/misola.npz', 'faster_whisper/assets/silero_vad_v6.onnx', 'lisanslar/LICENSE', 'lisanslar/LISANSLAR.md',
               'lisanslar/modeller/MIT.txt', 'lisanslar/soundfile/LICENSE', 'lisanslar/pyside6-essentials/LGPL-3.0.txt', 'lisanslar/pyside6-essentials/GPL-3.0.txt', '_soundfile_data/COPYING',
               'yazitipi/Geologica-OFL.txt', 'yazitipi/HankenGrotesk-OFL.txt', *('yazitipi/' + y.name for y in (KOK / 'yazitipi').glob('*.ttf'))):
        if not (ic / ad).is_file() or not (ic / ad).stat().st_size:
            raise ValueError(f'Dosya eksik ya da boş: {ad}')
    for y in app.rglob('*'):
        if y.name.endswith(('.db', '.log')) or re.search(r'(^|/)(av|nvidia|winrt)(/|$)', y.relative_to(app).as_posix()):
            raise ValueError(f'Pakete girmemeli: {y.relative_to(app)}')
    b = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    if any(b.get(a) != d for a, d in BILGI.items()) or b.get('LSMinimumSystemVersion') != en_dusuk(app):
        raise ValueError('Info.plist eksik')


def uygulama(gecici):
    for yer, sha, boy in modeller():
        if not (MODELLER / yer).is_file() or (MODELLER / yer).stat().st_size != boy or indir.ozet(MODELLER / yer) != sha:
            raise ValueError(f'Model yok ya da bozuk: {yer}. Önce indir.py')
    q, kaynak = qt(), ozetler(KOK, KAYNAKLAR)
    gecici.mkdir(parents=True, exist_ok=True)
    simge(gecici)
    a = ['--noconfirm', '--clean', '--windowed', '--onedir', '--name', 'Misola', '--icon', gecici / 'misola.icns', '--osx-bundle-identifier', KIMLIK, '--target-arch', 'arm64',
         '--distpath', gecici / 'dist', '--workpath', gecici / 'is', '--specpath', gecici, '--paths', KOK, '--log-level', 'WARN', '--noupx',
         '--collect-data', 'faster_whisper', '--collect-binaries', 'ctranslate2', '--collect-binaries', '_soundfile_data', '--copy-metadata', 'onnxruntime', '--copy-metadata', 'tokenizers']
    for m in ('misola.sina', 'misola.arayuz.pencere', 'faster_whisper', 'ctranslate2', 'onnxruntime', 'tokenizers', 'soundfile', 'sounddevice', 'glob', 'zlib'):
        a += ['--hidden-import', m]
    for m in [*AT, 'winrt', 'winsound', 'misola.sistem.windows']:
        a += ['--exclude-module', m]
    for d, h in (('anlam/konular.npz', 'anlam'), ('yazitipi', 'yazitipi'), ('ad-duyma/dinle.py', 'ad-duyma'), ('ad-duyma/ozellik.py', 'ad-duyma'), ('ad-duyma/misola.npz', 'ad-duyma'), ('motor/duy.py', 'motor')):
        a += ['--add-data', f'{KOK / d}{os.pathsep}{h}']
    lisanslar(gecici / 'lisanslar')
    a += ['--add-data', f"{gecici / 'lisanslar'}{os.pathsep}lisanslar"]
    if google(gecici):
        a += ['--add-data', f"{gecici / 'google.json'}{os.pathsep}."]
    from PyInstaller.__main__ import run
    run([str(x) for x in [*a, KOK / 'misola' / '__main__.py']])
    app = gecici / 'dist/Misola.app'
    ic, veri = app / 'Contents/Frameworks', app / 'Contents/Resources'
    for x in ('PySide6/Qt/translations', 'PySide6/Qt/plugins/imageformats', 'PySide6/Qt/plugins/iconengines'):      # kullanılmıyor
        for y in (ic / x, veri / x):
            y.unlink() if y.is_symlink() else shutil.rmtree(y, ignore_errors=True)
    for yer, _, _ in modeller():
        y = veri / yer
        y.parent.mkdir(parents=True, exist_ok=True)
        calistir('/bin/cp', '-c', MODELLER / yer, y)    # -c: aynı diskte yer kaplamaz
        b = ic / yer
        if not b.exists():
            b.parent.mkdir(parents=True, exist_ok=True)
            b.symlink_to(os.path.relpath(y, b.parent.resolve()))
    for b in [b for b in app.rglob('*') if b.is_symlink() and not b.exists()]:      # silinenlere bakan bağlar
        b.unlink()
    p = app / 'Contents/Info.plist'
    p.write_bytes(plistlib.dumps(plistlib.loads(p.read_bytes()) | BILGI | dict(LSMinimumSystemVersion=en_dusuk(app))))
    calistir('/usr/bin/xattr', '-cr', app)
    imzala(app, gecici)
    denetle(app)
    if kaynak != ozetler(KOK, KAYNAKLAR):
        raise ValueError('Derleme sürerken kaynak değişti, yeniden çalıştır')
    shutil.rmtree(gecici / 'dist/Misola', ignore_errors=True)
    L = [(y.stat().st_size, y.relative_to(app).as_posix()) for y in app.rglob('*') if y.is_file() and not y.is_symlink()]
    print(len(L), 'dosya', round(sum(n for n, _ in L) / 2 ** 20), 'MB, en düşük macOS', en_dusuk(app))
    for n, y in sorted(L, reverse=True)[:18]:
        print(f'{n / 2 ** 20:8.1f}', y)


def kurulum(gecici, cikti):
    """Açılınca Misola ve yanında Uygulamalar klasörü görünür: birini ötekine sürükle, kuruldu."""
    app, d = gecici / 'dist/Misola.app', gecici / 'disk'
    denetle(app)
    calistir('/usr/bin/codesign', '--verify', '--deep', '--strict', app)
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    calistir('/bin/cp', '-cR', app, d / 'Misola.app')
    (d / 'Applications').symlink_to('/Applications')
    cikti.mkdir(parents=True, exist_ok=True)
    y = cikti / f'Misola-{SURUM}.dmg'
    calistir('/usr/bin/hdiutil', 'create', '-volname', 'Misola', '-srcfolder', d, '-fs', 'HFS+', '-format', 'ULFO', '-ov', y, stdout=subprocess.DEVNULL)
    shutil.rmtree(d)
    if kim := os.environ.get('MISOLA_IMZA'):
        calistir('/usr/bin/codesign', '--force', '--sign', kim, y)
    if kayit := os.environ.get('MISOLA_ONAY'):          # `xcrun notarytool store-credentials` ile Anahtarlık'a konan kaydın adı
        calistir('/usr/bin/xcrun', 'notarytool', 'submit', y, '--keychain-profile', kayit, '--wait')
        calistir('/usr/bin/xcrun', 'stapler', 'staple', y)      # Apple onaylamadıysa burada durur
    print(y, f'{y.stat().st_size / 2 ** 20:.0f} MB', indir.ozet(y))


if __name__ == '__main__':
    g = Path(sys.argv[1]).resolve()
    uygulama(g) if sys.argv[2] == 'uygulama' else kurulum(g, Path(sys.argv[3]) if len(sys.argv) > 3 else KOK / 'Kurulum')
