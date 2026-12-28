"""Ayarlar. Her değişiklik diske bir kerede yazılır, yarım dosya kalmaz."""
import copy, ctypes, json, os, sys, threading, uuid, winreg
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KURULU = getattr(sys, 'frozen', False)                  # kurulum dosyasıyla gelen sürüm
VERI = Path(os.environ.get('MISOLA_VERI') or (Path(os.environ['LOCALAPPDATA']) / 'Misola' if KURULU else KOK / 'veri'))


def belgeler():
    """Belgeler klasörü. OneDrive onu başka yere taşımış olabilir."""
    b = ctypes.create_unicode_buffer(260)
    return Path(b.value) if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 and b.value else Path.home() / 'Documents'


VARSAYILAN = dict(
    notlar=str(belgeler() / 'Misola Notları'),
    dinle=False,                    # adını dinleme kapalı gelir, mikrofon ancak kayıtta açılır
    kisayol='Ctrl+Alt+M', mikrofon='', son_mikrofon='', dil='tr',
    ses_sakla='30gun',              # '30gun' ya da 'hemen'
    serit=False,                    # şerit yalnız not alırken görünür; açılırsa hep altta durur
    nota=True, sozluk=[], duzelt={}, son_dosyalar=[], esit=dict(acik=False, klasor=''), cihaz='')


def bellek():
    """Bilgisayarın belleği, GB."""
    class Durum(ctypes.Structure):
        _fields_ = [('boy', ctypes.c_ulong), ('yuk', ctypes.c_ulong), *((a, ctypes.c_ulonglong) for a in ('top', 'bos', 'ptop', 'pbos', 'stop', 'sbos', 'ek'))]
    d = Durum()
    d.boy = ctypes.sizeof(d)
    return d.top / 2 ** 30 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(d)) else 0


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


ACILIS = r'Software\Microsoft\Windows\CurrentVersion\Run'
IZIN = r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'      # Görev Yöneticisi'nden kapatılanlar


def acilista(ac=None):
    """Kurulu sürüm Windows'la birlikte açılıyor mu? ac verilirse açar ya da kapatır."""
    def sil(yol):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, 'Misola')
        except FileNotFoundError:
            pass
    if ac is not None:
        sil(IZIN)
        if ac:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, ACILIS) as k:
                winreg.SetValueEx(k, 'Misola', 0, winreg.REG_SZ, f'"{sys.executable}" --arka')
        else:
            sil(ACILIS)
        return ac
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ACILIS) as k:
            winreg.QueryValueEx(k, 'Misola')
    except FileNotFoundError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, IZIN) as k:
            return not winreg.QueryValueEx(k, 'Misola')[0][0] & 1
    except (FileNotFoundError, IndexError):
        return True
