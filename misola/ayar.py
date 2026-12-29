"""Ayarlar. Her değişiklik diske bir kerede yazılır, yarım dosya kalmaz."""
import copy, json, os, sys, threading, traceback, uuid
from pathlib import Path

from . import sistem
from .sistem import belgeler, bellek, paket_ailesi

KOK = Path(__file__).resolve().parent.parent
KURULU = getattr(sys, 'frozen', False)                  # kurulum dosyasıyla ya da Microsoft Store'dan gelen sürüm


MAGAZA = KURULU and paket_ailesi()
if MAGAZA:                                              # geliştirme ayarı iki sürümü aynı veriye yöneltmesin
    for a in ('MISOLA_VERI', 'MISOLA_MOTOR', 'MISOLA_MODELLER'):
        os.environ.pop(a, None)


def veri_yeri(yerel, magaza=MAGAZA):
    """Mağaza sürümünde açık yol verilir: `%LOCALAPPDATA%\\Misola` istenirse Windows oraya kurulum dosyasıyla gelen Misola'nın verisini gösterir, iki program aynı dizine yazar."""
    return Path(yerel) / 'Packages' / magaza / 'LocalState' if magaza else Path(yerel) / 'Misola'


VERI = Path(os.environ.get('MISOLA_VERI') or (veri_yeri(sistem.yerel()) if KURULU else KOK / 'veri'))


def iki_surum(magaza=MAGAZA):
    """Mağaza sürümüyüz ama kurulum dosyasıyla gelen Misola da duruyor."""
    return bool(magaza) and (sistem.yerel() / 'Programs/Misola/Misola.exe').is_file()


def oteki_notlar(magaza=MAGAZA):
    """Öteki sürümün not klasörleri, daha kurulmadıysa kurulunca açacağı. İki ayrı dizin aynı klasörü yönetirse birinin sildiğini öteki geri yazar."""
    k = sistem.yerel()
    yield belgeler() / not_adi(not magaza)
    for y in [k / 'Misola/ayar.json'] if magaza else k.glob('Packages/*Misola*/LocalState/ayar.json'):
        try:
            yield Path(json.loads(y.read_text('utf-8'))['notlar'])
        except (OSError, ValueError, KeyError):
            pass


def not_adi(magaza):
    return 'Misola Notları (Store)' if magaza else 'Misola Notları'


def ic_ice(a, b):
    a, b = Path(a).resolve(), Path(b).resolve()
    return a == b or a in b.parents or b in a.parents


VARSAYILAN = dict(
    notlar=str(belgeler() / not_adi(MAGAZA)),      # öteki sürüm sonradan da kurulabilir, adları baştan ayrı
    dinle=False,                    # adını dinleme kapalı gelir, mikrofon ancak kayıtta açılır
    kisayol=sistem.KISAYOL, mikrofon='', son_mikrofon='', dil='tr',
    ses_sakla='30gun',              # '30gun' ya da 'hemen'
    serit=False,                    # şerit yalnız not alırken görünür; açılırsa hep altta durur
    nota=True, sozluk=[], duzelt={}, son_dosyalar=[], esit=dict(acik=False, klasor=''), cihaz='')


def hata_yaz():
    """Yakalanan hatayı günlüğe yazar. Dosya adı notun ilk sözlerini taşıdığı için hatanın yazısı yalnız geliştiriciye gösterilir."""
    if sys.stderr:
        tur, e, iz = sys.exc_info()
        gunluk(''.join(traceback.format_tb(iz)) + f"{tur.__name__} {e if sys.stderr.isatty() else ''}")


def gunluk(satir):
    try:
        print(satir, file=sys.stderr)
    except OSError:                                     # disk dolu: günlük yüzünden kayıt kurtarma ya da eşitleme yarıda kalmasın
        pass


def yaz(yol, veri):
    """Önce yanına yazar, sonra yerine koyar."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    g = yol.with_name(f'.{yol.name}.{uuid.uuid4().hex[:6]}.tmp')
    try:
        with open(g, 'wb') as f:
            f.write(veri.encode('utf-8') if isinstance(veri, str) else veri)
            f.flush()
            os.fsync(f.fileno())
        os.replace(g, yol)
    finally:
        g.unlink(missing_ok=True)


class Ayar:
    def __init__(s, veri=VERI):
        s.veri, s.yol, s.k, s.dinleyen = Path(veri), Path(veri) / 'ayar.json', threading.RLock(), []
        try:
            o = json.loads(s.yol.read_text('utf-8'))
        except FileNotFoundError:
            o = {}
        except ValueError:                              # bozuksa sakla, varsayılanla sür
            s.yol.replace(s.yol.with_suffix('.bozuk'))
            o = {}
        s.d = {**copy.deepcopy(VARSAYILAN), **{a: b for a, b in o.items() if a in VARSAYILAN}}
        if not s.d['cihaz']:
            s.koy(cihaz=uuid.uuid4().hex[:12])

    def __getitem__(s, a):
        with s.k:
            return copy.deepcopy(s.d[a])

    def koy(s, **yeni):
        with s.k:
            bilinmeyen = set(yeni) - set(VARSAYILAN)
            if bilinmeyen:
                raise KeyError(', '.join(bilinmeyen))
            degisen = [a for a, b in yeni.items() if s.d[a] != b]
            d = {**s.d, **copy.deepcopy(yeni)}
            yaz(s.yol, json.dumps(d, ensure_ascii=False, indent=2))      # diske yazılamayan ayar bellekte de değişmez
            s.d = d
        for f in list(s.dinleyen):
            f(degisen)


def acilista(ac=None):
    """Kurulu sürüm bilgisayarla birlikte açılıyor mu? ac verilirse açar ya da kapatır. Dönen: son hâli."""
    if MAGAZA:
        from . import magaza
        return magaza.acilista(ac)
    return sistem.acilista(ac)
