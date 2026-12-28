"""Notu dışarı verir: kopyala, var olan dosyaya ekle, yeni dosya aç, paylaş. Asıl not yerinde kalır."""
import ctypes, msvcrt, os, time
from contextlib import contextmanager
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

from .ayar import yaz
from .defter import temiz_ad

AYLAR = 'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
GUNLER = 'Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar'.split()
UZANTI = ('.md', '.markdown', '.txt')


def tarih_yaz(t, saat=True):
    d = datetime.fromisoformat(t)
    return f'{d.day} {AYLAR[d.month - 1]} {d.year}' + (f' {d:%H.%M}' if saat else '')


def metin(notlar):
    """Tek not: konusu, tarihi, yazısı. Çok not: konu başlıkları altında, eskiden yeniye."""
    if len(notlar) == 1:
        n = notlar[0]
        return f"{n['konu']}, {tarih_yaz(n['tarih'])}\n\n{n['metin']}\n"
    o, konular = [], {}
    for n in sorted(notlar, key=lambda n: n['tarih']):
        konular.setdefault(n['konu'], []).append(n)
    for k, L in konular.items():
        o.append(f'## {k}\n\n' + '\n'.join(f"- {tarih_yaz(n['tarih'])}: " + n['metin'].replace('\n', '\n  ') for n in L) + '\n')
    return '\n'.join(o)


@contextmanager
def _tek(yol):
    """Dosyayı tek başına açar: biz yazarken başka program araya giremez."""
    ac = ctypes.windll.kernel32.CreateFileW
    ac.restype, ac.argtypes = wintypes.HANDLE, [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    h = ac(str(yol), 0xC0000000, 0, None, 3, 0x80, None)
    if h in (None, wintypes.HANDLE(-1).value):
        raise ValueError('Dosya şu an başka bir programda açık.' if Path(yol).exists() else 'Dosya artık yerinde yok.')
    with os.fdopen(msvcrt.open_osfhandle(h, os.O_RDWR | os.O_BINARY), 'rb+') as f:
        yield f


def dosyaya_ekle(yol, notlar):
    """Dosyanın sonuna ekler, içindekine dokunmaz. Dönen: geri almak için eklenen bölüm."""
    yol = Path(yol)
    if yol.suffix.lower() not in UZANTI:
        raise ValueError('Yalnız .md ve .txt dosyalarına eklenebilir.')
    with _tek(yol) as f:
        b = f.read()
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('Bu dosyanın yazı biçimi tanınmadı, dokunmadım.') from None
        satir = '\r\n' if '\r\n' in t else '\n'
        ara = '' if not t.strip() else '\n' if t.endswith('\n') else '\n\n'
        ek = (ara + metin(notlar)).replace('\n', satir).encode('utf-8')
        f.seek(0, 2)
        f.write(ek)
        f.flush()
        os.fsync(f.fileno())
    return str(yol), ek


def eklemeyi_geri_al(yol, ek):
    """Dosyanın sonu hâlâ eklenen bölümse çıkarır. Sonradan yazıldıysa dokunmaz."""
    with _tek(yol) as f:
        b = f.read()
        if not b.endswith(ek):
            return False
        f.truncate(len(b) - len(ek))
    return True


def yeni_dosya(yol, notlar):
    yaz(yol, metin(notlar))


def dosya_adi(notlar):
    return (temiz_ad(' '.join(notlar[0]['metin'].split()[:7]) if len(notlar) == 1 else notlar[0]['konu']) or 'Misola notu') + '.md'


class _BILGI(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('fMask', wintypes.ULONG), ('hwnd', wintypes.HWND), ('lpVerb', wintypes.LPCWSTR), ('lpFile', wintypes.LPCWSTR), ('lpParameters', wintypes.LPCWSTR), ('lpDirectory', wintypes.LPCWSTR), ('nShow', ctypes.c_int), ('hInstApp', wintypes.HINSTANCE),
                ('lpIDList', ctypes.c_void_p), ('lpClass', wintypes.LPCWSTR), ('hkeyClass', wintypes.HKEY), ('dwHotKey', wintypes.DWORD), ('hIcon', wintypes.HANDLE), ('hProcess', wintypes.HANDLE)]


def paylasim_sil(klasor, yas=86400):
    """Paylaşırken yazılan geçici kopyaları siler. Yenisini başka uygulama hâlâ okuyor olabilir, bir gün durur."""
    for y in Path(klasor).glob('*.md'):
        try:
            if time.time() - y.stat().st_mtime >= yas:
                y.unlink()
        except OSError:                                 # başka programda açık, sonraki bakımda silinir
            pass


def paylas(klasor, notlar, pencere=0):
    """Windows'un paylaş penceresini açar. Not, oraya geçici bir dosya olarak gider."""
    k = Path(klasor)
    k.mkdir(parents=True, exist_ok=True)
    paylasim_sil(k, 0)
    y = k / dosya_adi(notlar)
    yaz(y, metin(notlar))
    b = _BILGI(fMask=0xC, hwnd=pencere, lpVerb='Windows.ModernShare', lpFile=str(y), nShow=1)
    b.cbSize = ctypes.sizeof(b)
    acildi = bool(ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(b)))
    if not acildi:
        y.unlink(missing_ok=True)
    return acildi
