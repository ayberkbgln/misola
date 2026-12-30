"""Windows'a bağlı işler."""
import ctypes, msvcrt, os, sys, winreg
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

__all__ = ('AD', 'KISAYOL', 'yerel', 'bulutlar', 'belgeler', 'bellek', 'paket_ailesi', 'makine_no', 'koru', 'ac', 'degistir', 'tek_basina', 'paylas', 'acilista', 'goster', 'ses_ayari', 'mikrofon_ayari', 'acilis_ayari', 'mikrofon_izni',
           'kimlik', 'yeri_uygun', 'tam_ekran', 'canlandirma_kapali', 'acik_cubuk', 'pencere_boya', 'serit_kur', 'calisma_yeri', 'yeniden_acilinca', 'cal', 'ses_secenegi', 'SES_YOLU', 'disaridan')
AD, KISAYOL = 'Windows', 'Ctrl+Alt+M'

# ---- yerler ve bilgisayar


def yerel():
    """Programların kendi verisini koyduğu klasör."""
    return Path(os.environ['LOCALAPPDATA'])


def bulutlar():
    """Bulut klasörünün durabileceği yerler, denenecek sırayla."""
    e = Path.home()
    return [Path(f'{h}:/{a}') for h in 'GHIJ' for a in ('My Drive', 'Drive’ım', "Drive'ım")] + [e / 'Google Drive', e / 'Dropbox', *(Path(y) for y in [os.environ.get('OneDrive')] if y)]


def belgeler():
    """Belgeler klasörü. OneDrive onu başka yere taşımış olabilir."""
    b = ctypes.create_unicode_buffer(260)
    return Path(b.value) if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 and b.value else Path.home() / 'Documents'


def bellek():
    """Bilgisayarın belleği, GB."""
    class Durum(ctypes.Structure):
        _fields_ = [('boy', ctypes.c_ulong), ('yuk', ctypes.c_ulong), *((a, ctypes.c_ulonglong) for a in ('top', 'bos', 'ptop', 'pbos', 'stop', 'sbos', 'ek'))]
    d = Durum()
    d.boy = ctypes.sizeof(d)
    return d.top / 2 ** 30 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(d)) else 0


def paket_ailesi(exe=sys.executable):
    """Microsoft Store paketinden çalışıyorsak paketin aile adı, yoksa boş.
    Paketli bir programın (Windows Terminal gibi) açtığı program da onun kimliğini taşır; bu yüzden exe'nin o paketin içinde durduğuna da bakılır."""
    def sor(ad):
        n, f = ctypes.c_uint32(0), getattr(ctypes.windll.kernel32, ad)
        if f(ctypes.byref(n), None) != 122:             # 122: yer yetmedi, yani paket var
            return ''
        b = ctypes.create_unicode_buffer(n.value)
        return b.value if f(ctypes.byref(n), b) == 0 else ''
    kok = sor('GetCurrentPackagePath')
    return sor('GetCurrentPackageFamilyName') if kok and Path(kok) in Path(exe).parents else ''


def makine_no():
    """Bu bilgisayarın değişmeyen numarası."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return winreg.QueryValueEx(k, 'MachineGuid')[0]
    except OSError:
        return ''


def kimlik():
    """pythonw ile açılınca görev çubuğu bizi Python sanmasın."""
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Misola')


def yeri_uygun():
    return True


# ---- eşitleme anahtarı

class _VERI(ctypes.Structure):
    _fields_ = [('n', wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_char))]


def _anahtar(ad, b):
    """Anahtarı bu Windows kullanıcısına bağlar: dosya başka bilgisayara kopyalansa da açılmaz."""
    g, c = _VERI(len(b), ctypes.cast(ctypes.create_string_buffer(b, len(b)), ctypes.POINTER(ctypes.c_char))), _VERI()
    if not getattr(ctypes.windll.crypt32, ad)(ctypes.byref(g), None, None, None, None, 1, ctypes.byref(c)):
        raise OSError('Anahtar korunamadı.')
    try:
        return ctypes.string_at(c.p, c.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(c.p, ctypes.c_void_p))


def koru(b):
    return _anahtar('CryptProtectData', b)


def ac(b):
    return _anahtar('CryptUnprotectData', b)


# ---- dosyalar

def degistir(y, g, yedek):
    """`y`nin yerine `g`yi tek adımda koyar, çıkan hâli `yedek`te kalır. Olmadıysa False."""
    return bool(ctypes.windll.kernel32.ReplaceFileW(str(y), str(g), str(yedek), 0, None, None))


@contextmanager
def tek_basina(yol):
    """Dosyayı tek başına açar: biz yazarken başka program araya giremez."""
    f = ctypes.windll.kernel32.CreateFileW
    f.restype, f.argtypes = wintypes.HANDLE, [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    h = f(str(yol), 0xC0000000, 0, None, 3, 0x80, None)
    if h in (None, wintypes.HANDLE(-1).value):
        raise ValueError('Dosya şu an başka bir programda açık.' if Path(yol).exists() else 'Dosya artık yerinde yok.')
    with os.fdopen(msvcrt.open_osfhandle(h, os.O_RDWR | os.O_BINARY), 'rb+') as f:
        yield f


class _BILGI(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('fMask', wintypes.ULONG), ('hwnd', wintypes.HWND), ('lpVerb', wintypes.LPCWSTR), ('lpFile', wintypes.LPCWSTR), ('lpParameters', wintypes.LPCWSTR), ('lpDirectory', wintypes.LPCWSTR), ('nShow', ctypes.c_int), ('hInstApp', wintypes.HINSTANCE),
                ('lpIDList', ctypes.c_void_p), ('lpClass', wintypes.LPCWSTR), ('hkeyClass', wintypes.HKEY), ('dwHotKey', wintypes.DWORD), ('hIcon', wintypes.HANDLE), ('hProcess', wintypes.HANDLE)]


def paylas(yol, pencere=0):
    """Dosyayı Windows'un paylaş penceresine verir. Dönen: pencere açıldı mı."""
    b = _BILGI(fMask=0xC, hwnd=pencere, lpVerb='Windows.ModernShare', lpFile=str(yol), nShow=1)
    b.cbSize = ctypes.sizeof(b)
    return bool(ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(b)))


# ---- ayarlar

ACILIS = r'Software\Microsoft\Windows\CurrentVersion\Run'
IZIN = r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'      # Görev Yöneticisi'nden kapatılanlar


def acilista(ac=None):
    """Program Windows'la birlikte açılıyor mu? ac verilirse açar ya da kapatır. Dönen: son hâli."""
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


def goster(yol):
    os.startfile(yol)


def ses_ayari():
    os.startfile('ms-settings:sound')


def mikrofon_ayari():
    os.startfile('ms-settings:privacy-microphone')


def acilis_ayari():
    os.startfile('ms-settings:startupapps')


# ---- ekran

def tam_ekran():
    """Oyun, film ya da sunum tam ekransa şerit çekilir."""
    d = ctypes.c_int()
    return ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(d)) == 0 and d.value in (2, 3, 4)


def canlandirma_kapali():
    d = wintypes.BOOL(True)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(d), 0)
    return not d.value


def acik_cubuk():
    """Görev çubuğu açık renkli mi? Tepsideki işaret ona göre koyulaşır."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
            return bool(winreg.QueryValueEx(k, 'SystemUsesLightTheme')[0])
    except OSError:
        return False


def pencere_boya(no):
    """Başlık çubuğu pencereyle aynı renkte."""
    try:
        for k, v in ((20, 1), (35, 0x000D0908), (34, 0x00221A17)):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(no, k, ctypes.byref(ctypes.c_int(v)), 4)
    except OSError:
        pass


def serit_kur(no):
    pass


def yeniden_acilinca(f):
    """İkinci açılışı `calistir` kendisi haber veriyor."""


def calisma_yeri(pencerede):
    """Windows'ta görev çubuğu simgesi pencereyle birlikte gelir ve gider."""


# ---- ses

SES_YOLU = 'Windows WASAPI'
MIK_IZIN = r'SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone'


def ses_secenegi(sd):
    return sd.WasapiSettings(auto_convert=True)


def mikrofon_izni():
    """'var', 'yok' ya da 'sorulacak'. İzin kapalıysa aygıt açılmaz ya da hiç ses vermez. Üç yerden kapatılabilir: bütün bilgisayar, bu kullanıcı, bu program.
    Windows yalnız Store sürümüne sorar, mikrofon ilk açılınca."""
    d = ''
    for kok, alt in ((winreg.HKEY_LOCAL_MACHINE, ''), (winreg.HKEY_CURRENT_USER, ''), (winreg.HKEY_CURRENT_USER, '\\' + (paket_ailesi() or 'NonPackaged'))):
        try:
            with winreg.OpenKey(kok, MIK_IZIN + alt) as k:
                d = winreg.QueryValueEx(k, 'Value')[0]
        except OSError:
            d = ''
        if d == 'Deny':
            return 'yok'
    return 'sorulacak' if d == 'Prompt' and paket_ailesi() else 'var'


def cal(yol):
    import winsound
    try:
        winsound.PlaySound(str(yol), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except RuntimeError:
        pass


# ---- paket denemesi

def disaridan(kok):
    """Windows'un ve paketin dışından yüklenen kitaplıklar. Boş değilse paket başka bilgisayarda çalışmaz."""
    k, p = ctypes.WinDLL('kernel32'), ctypes.WinDLL('psapi')
    k.GetCurrentProcess.restype = wintypes.HANDLE
    m, g, b = (wintypes.HMODULE * 2048)(), wintypes.DWORD(), ctypes.create_unicode_buffer(1024)
    p.EnumProcessModules(wintypes.HANDLE(k.GetCurrentProcess()), m, ctypes.sizeof(m), ctypes.byref(g))
    o = []
    for h in m[:g.value // ctypes.sizeof(wintypes.HMODULE)]:
        k.GetModuleFileNameW(wintypes.HMODULE(h), b, 1024)
        if not b.value.lower().startswith((str(kok).lower(), os.environ['WINDIR'].lower())):
            o.append(b.value)
    return o
