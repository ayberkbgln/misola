"""Microsoft Store paketini (.msix) üretir. İnternete çıkmaz, imzalamaz; imzayı Store koyar.
Önce paketle.py ... uygulama çalışmış olmalı. Kullanım:
  ortam\\Scripts\\python.exe -X utf8 paket\\magaza.py <geçici klasör> hazirla     paketin içini bir klasöre dizer
  ortam\\Scripts\\python.exe -X utf8 paket\\magaza.py <geçici klasör> paket [çıktı klasörü]
Kimlik paket/magaza.json içinde durur: Partner Center'daki değerlerle harfi harfine aynı olmalı. Dosya yoksa deneme kimliği kullanılır, o paket mağazaya gönderilemez.
Modeller ve ekran kartı kitaplıkları kurulumda inmez, paketin içindedir: Store sürümü internete hiç bağlanmaz."""
import hashlib, json, os, re, shutil, subprocess, sys, sysconfig, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import indir
from misola import SURUM
from misola.magaza import GOREV
from paket import paketle

DENEME = dict(ad='Misola.Deneme', yayinci='CN=Misola Deneme', yayinci_adi='Misola (deneme)')
KIMLIK = KOK / 'paket/magaza.json'
SDK = Path(os.environ.get('ProgramFiles(x86)', '')) / 'Windows Kits/10/bin'
NVIDIA = Path(os.environ.get('MISOLA_NVIDIA') or paketle.MOTOR / 'nvidia/cublas/bin')
MODELLER = Path(os.environ.get('MISOLA_MODEL_KOK') or KOK)      # indir.py'nin indirdiği klasör
# ad: (en, boy, çizimin payı). Her biri 1, 1,5, 2 ve 4 kat boyda çizilir.
RESIMLER = dict(StoreLogo=(50, 50, .92), Kare44=(44, 44, .92), Kare71=(71, 71, .62), Kare150=(150, 150, .5), Genis310=(310, 150, .5))
KATLAR, HEDEFLER = (100, 125, 150, 200, 400), (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)
# Bunlar yoksa derleme mağaza desteğinden önce yapılmış ya da yarım kalmıştır
CALISMA = ('python3.dll', f'python{sys.version_info[0]}{sys.version_info[1]}.dll', 'PySide6/Qt6Core.dll', 'PySide6/Qt6Widgets.dll', 'PySide6/plugins/platforms/qwindows.dll', 'ctranslate2/ctranslate2.dll', 
           *(f"winrt/_winrt{a}{sysconfig.get_config_var('EXT_SUFFIX')}" for a in ('', '_windows_applicationmodel', '_windows_applicationmodel_activation', '_windows_foundation', '_windows_foundation_collections')))
EN_YOL = 160                                            # WindowsApps\<paket adı> öneki de eklenir, toplam 260'ı geçmesin


def arac(ad):
    """Windows SDK'daki en yeni araç."""
    L = sorted(SDK.glob(f'10.*/x64/{ad}'), key=lambda y: tuple(map(int, y.parts[-3].split('.'))))
    if not L:
        raise SystemExit(f'{ad} bulunamadı. Windows SDK gerekli.')
    return str(L[-1])


def kimlik():
    """Dönen: kimlik, gerçek mi."""
    if not KIMLIK.is_file():
        return DENEME, False
    k = json.loads(KIMLIK.read_text('utf-8'))
    if sorted(k) != sorted(DENEME) or not re.fullmatch(r'[A-Za-z0-9.-]*Misola[A-Za-z0-9.-]*', k['ad'], re.I) or len(k['ad']) > 50 or not k['yayinci'].startswith('CN=') or not k['yayinci_adi'].strip():
        raise ValueError('paket/magaza.json: ad (içinde Misola geçer, öteki sürüm klasörü ondan bulur), yayinci (CN=...) ve yayinci_adi Partner Center ile aynı olmalı')
    if any(k[a] == DENEME[a] for a in k):
        raise ValueError('paket/magaza.json deneme kimliğini taşıyor')
    return k, True


def bildirim(k, surum=SURUM):
    """AppxManifest.xml. Store dördüncü sayının 0 olmasını ister."""
    if not re.fullmatch(r'[1-9]\d*\.\d+\.\d+', surum):
        raise ValueError(f'Store sürümü 1.0.0 gibi olmalı: {surum}')
    t = (KOK / 'paket/AppxManifest.xml').read_text('utf-8')
    for a, b in dict(k, surum=surum + '.0').items():
        t = t.replace('{' + a + '}', escape(b, {'"': '&quot;'}))
    d = {'d': 'http://schemas.microsoft.com/appx/manifest/desktop/windows10'}
    if ET.fromstring(t.encode()).find('.//d:StartupTask', d).get('TaskId') != GOREV:
        raise ValueError('Başlangıç görevinin adı misola/magaza.py ile aynı değil')
    return t


def resim_adlari():
    """{ad: (en, boy, çizimin payı)}"""
    L = {f'{ad}.scale-{k}.png': ((en * k + 50) // 100, (boy * k + 50) // 100, pay) for ad, (en, boy, pay) in RESIMLER.items() for k in KATLAR}
    return L | {f'Kare44.targetsize-{n}{ek}.png': (n, n, 1) for n in HEDEFLER for ek in ('', '_altform-unplated', '_altform-lightunplated')}


def resimler(hedef):
    """Uygulamanın kendi işaretinden çizer. Kare44'ün görev çubuğu boyları kutusuz zeminde de kendi koyu kutusuyla durur."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainter, QPixmap
    from misola.uygulama import uygulama_simgesi
    hedef.mkdir(parents=True, exist_ok=True)
    s = uygulama_simgesi()

    def ciz(ad, en, boy, pay):
        g = QPixmap(en, boy)
        g.fill(Qt.GlobalColor.transparent)
        n = max(1, round(min(en, boy) * pay))
        p = QPainter(g)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap((en - n) // 2, (boy - n) // 2, s.pixmap(256, 256).scaled(n, n, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) if n > 256 or n not in (16, 20, 24, 32, 40, 48, 64, 128, 256) else s.pixmap(n, n))
        p.end()
        if not g.save(str(hedef / ad), 'PNG'):
            raise OSError(f'Resim yazılamadı: {ad}')
    for ad, olcu in resim_adlari().items():
        ciz(ad, *olcu)


def _koy(kaynak, hedef):
    """Aynı diskteyse yer kaplamadan bağlar, değilse kopyalar."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(kaynak, hedef)
    except OSError:
        shutil.copy2(kaynak, hedef)


def agirlar():
    """Pakete girecek model ve ekran kartı dosyaları: (paketteki yeri, kaynağı, boy, SHA-256)."""
    for yer, _, sha, boy in indir.DOSYALAR:
        yield '_internal/' + yer, MODELLER / yer, boy, sha
    for ad, boy, sha in indir.DLL:
        yield '_internal/motor/nvidia/cublas/bin/' + ad, NVIDIA / ad, boy, sha


def icerik(boylar):
    """Kurulum dosyasında yasak olan modeller burada tam boylarıyla bulunmalı; gerisi aynı kurala uyar."""
    agir = {yer: boy for yer, _, boy, _ in agirlar()}
    for yer, boy in agir.items():
        if boylar.get(yer) != boy:
            raise ValueError(f'Dosya eksik ya da boyu yanlış: {yer}')
    for ad in ('AppxManifest.xml', 'resources.pri', *('_internal/' + a for a in CALISMA), *('Resimler/' + a for a in resim_adlari())):
        if not boylar.get(ad):
            raise ValueError(f'Dosya eksik: {ad}')
    for ad in boylar:
        if ad.lower().endswith(('.exe', '.db', '.log', '.msix')) and ad != 'Misola.exe' or ad.startswith('Resimler/') and ad[9:] not in resim_adlari() or '/' not in ad and ad not in ('Misola.exe', 'AppxManifest.xml', 'resources.pri'):
            raise ValueError(f'Pakette yeri yok: {ad}')
        if ad.lower().endswith('.pri') and ad != 'resources.pri':
            raise ValueError(f'Simgeler tek dizinde olmalı: {ad}')
        if ad == '_internal/google.json':
            raise ValueError('Store sürümü internete bağlanmaz, MISOLA_GOOGLE_KIMLIK olmadan derle')
        if not ad.isascii():
            raise ValueError(f'Store bu dosya adını almaz: {ad}')
        if len(ad) > EN_YOL:
            raise ValueError(f'Yolu çok uzun: {ad}')
        if ad.lower().endswith(('kaldir.exe', 'indirilecek.txt', 'dosyalar.txt')):
            raise ValueError(f'Kurulum dosyasının parçası pakete girmemeli: {ad}')
    kalan = {ad: n for ad, n in boylar.items() if ad not in agir and not ad.startswith('Resimler/') and ad not in ('AppxManifest.xml', 'resources.pri')}
    paketle.icerik(kalan, paketle.indirme_listesi())


def boylar(klasor):
    return {y.relative_to(klasor).as_posix(): y.stat().st_size for y in klasor.rglob('*') if y.is_file()}


def taze(gecici):
    """Derlemeden sonra değişen kaynak varsa eski program pakete girer; sürüm sayısı aynı olduğu için bunu başka kimse fark etmez. Dönen: derlemenin çıkardığı dosyaların özetleri."""
    d = json.loads((gecici / 'derleme.json').read_text('utf-8'))
    for ad, eski, yeni in (('kaynak', d['kaynak'], paketle.ozetler(KOK, paketle.KAYNAKLAR)), ('çıkan dosya', d['cikan'], paketle.ozetler(gecici / 'dist/Misola'))):
        fark = sorted(y for y in eski.keys() | yeni.keys() if eski.get(y) != yeni.get(y))
        if fark:
            raise ValueError(f'Derlemeden sonra değişmiş {ad}, önce paketle.py uygulama: {fark[0]}')
    return d['cikan']


def _aynen(kayit, cikan):
    """Derlemenin çıkardığı her dosya pakette bayt bayt durmalı. hazirla'dan sonra yeniden derlendiyse de burada anlaşılır."""
    if any(kayit.get(y) != sha for y, sha in cikan.items() if y not in ('Kaldir.exe', 'dosyalar.txt')):
        raise ValueError('Paketin içi son derlemeyle aynı değil, hazirla adımını yeniden çalıştır')


def hazirla(gecici):
    paketle.GECICI, paketle.CIKAN = gecici, gecici / 'dist/Misola'
    cikan = taze(gecici)
    paketle.denetle(paketle.CIKAN)
    k, gercek = kimlik()
    d = gecici / 'magaza'
    shutil.rmtree(d, ignore_errors=True)
    for y in paketle.CIKAN.rglob('*'):
        if y.is_file() and y.name not in ('Kaldir.exe', 'dosyalar.txt'):
            _koy(y, d / y.relative_to(paketle.CIKAN))
    for yer, kaynak, boy, sha in agirlar():
        if not kaynak.is_file() or kaynak.stat().st_size != boy or indir.ozet(kaynak) != sha:
            raise ValueError(f'Eksik ya da beklenenle aynı değil: {kaynak}')
        _koy(kaynak, d / yer)
    q = paketle.qt()
    resimler(d / 'Resimler')
    (d / 'AppxManifest.xml').write_text(bildirim(k), 'utf-8')
    ayar = gecici / 'priconfig.xml'
    subprocess.run([arac('makepri.exe'), 'createconfig', '/cf', str(ayar), '/dq', 'tr-TR', '/pv', '10.0.0', '/o'], check=True, stdout=subprocess.DEVNULL)
    # Varsayılan ayar her ekran ölçeği için ayrı paket bekler; tek pakette hepsi resources.pri içinde durmalı
    t, n = re.subn(r'\s*<packaging>.*?</packaging>', '', ayar.read_text('utf-8-sig'), flags=re.S)
    if n != 1:
        raise ValueError('makepri ayarı beklenen biçimde değil')
    ayar.write_text(t, 'utf-8')
    # Yalnız resimler dizinlensin: makepri klasörün tamamını tararsa 3 GB modeli de dizine yazar
    r = gecici / 'pri'
    shutil.rmtree(r, ignore_errors=True)
    shutil.copytree(d / 'Resimler', r / 'Resimler')
    subprocess.run([arac('makepri.exe'), 'new', '/pr', str(r), '/cf', str(ayar), '/mn', str(d / 'AppxManifest.xml'), '/of', str(d / 'resources.pri'), '/o'], check=True, stdout=subprocess.DEVNULL)
    icerik(boylar(d))
    kayit = {y.relative_to(d).as_posix(): indir.ozet(y) for y in d.rglob('*') if y.is_file()}
    _aynen(kayit, cikan)
    (gecici / 'magaza-ozet.json').write_text(json.dumps(kayit, indent=1), 'utf-8')
    print('gerçek kimlik' if gercek else 'DENEME kimliği, mağazaya gönderilemez:', k['ad'], round(sum(boylar(d).values()) / 2 ** 30, 2), 'GB')
    return d


def ozetler(msix):
    """{paketteki yeri: SHA-256}"""
    from urllib.parse import unquote
    with zipfile.ZipFile(msix) as z:
        L = {}
        for i in z.infolist():
            if i.filename not in ('AppxBlockMap.xml', '[Content_Types].xml'):
                h = hashlib.sha256()
                with z.open(i) as f:
                    while b := f.read(1 << 22):
                        h.update(b)
                L[unquote(i.filename)] = h.hexdigest()
    return L


def paket(gecici, cikti=None):
    """Dönen: üretilen .msix. İçi yeniden okunur; her dosya hazirla'nın gördüğüyle bayt bayt aynı olmalı."""
    d = gecici / 'magaza'
    cikan = taze(gecici)
    icerik(boylar(d))
    if (d / 'AppxManifest.xml').read_text('utf-8') != bildirim(kimlik()[0]):
        raise ValueError('Kimlik ya da sürüm hazirla\'dan sonra değişmiş, onu yeniden çalıştır')
    beklenen = {yer: sha for yer, _, _, sha in agirlar()}
    beklenen = json.loads((gecici / 'magaza-ozet.json').read_text('utf-8')) | beklenen
    _aynen(beklenen, cikan)
    ad = 'Misola-Store.msix' if kimlik()[1] else 'Misola-Store-deneme.msix'
    hedef = Path(cikti or gecici) / ad
    hedef.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([arac('makeappx.exe'), 'pack', '/o', '/h', 'SHA256', '/d', str(d), '/p', str(hedef)], check=True, stdout=subprocess.DEVNULL)
    if ozetler(hedef) != beklenen:
        hedef.unlink()
        raise ValueError('Paketin içi klasörle aynı değil')
    print(hedef, f'{hedef.stat().st_size / 2 ** 30:.2f} GB')
    return hedef


if __name__ == '__main__':
    g = Path(sys.argv[1]).resolve()
    dict(hazirla=hazirla, paket=paket)[sys.argv[2]](g, *sys.argv[3:])
