"""Mac'e bağlı işler. Ek paket istemez: sistemin kitaplıkları ctypes ile çağrılır. Ekranla ilgili olanlar ana ipte çağrılmalı."""
import ctypes, fcntl, os, plistlib, secrets, subprocess, sys
from contextlib import contextmanager
from ctypes import c_bool, c_char_p, c_double, c_int, c_int32, c_int64, c_uint32, c_uint64, c_void_p
from pathlib import Path

__all__ = ('AD', 'KISAYOL', 'yerel', 'bulutlar', 'belgeler', 'bellek', 'paket_ailesi', 'makine_no', 'koru', 'ac', 'degistir', 'tek_basina', 'paylas', 'acilista', 'goster', 'ses_ayari', 'mikrofon_ayari', 'acilis_ayari', 'mikrofon_izni',
           'kimlik', 'yeri_uygun', 'tam_ekran', 'canlandirma_kapali', 'acik_cubuk', 'pencere_boya', 'serit_kur', 'calisma_yeri', 'yeniden_acilinca', 'cal', 'ses_secenegi', 'SES_YOLU', 'disaridan')
AD, KISAYOL, PAKET = 'Mac', 'Ctrl+Alt+M', 'app.misola'
CATI = '/System/Library/Frameworks/{0}.framework/{0}'

# ---- Objective-C köprüsü

_o, _c = ctypes.CDLL('/usr/lib/libobjc.A.dylib'), ctypes.CDLL(None, use_errno=True)
_o.objc_getClass.restype = _o.sel_registerName.restype = _o.objc_autoreleasePoolPush.restype = c_void_p
_o.object_getClass.restype, _o.object_getClass.argtypes = c_void_p, [c_void_p]
_o.objc_getClass.argtypes = _o.sel_registerName.argtypes = [c_char_p]
_o.objc_autoreleasePoolPop.argtypes = [c_void_p]
_gonder = ctypes.cast(_o.objc_msgSend, c_void_p).value
_yuklu = {}


def _cati(ad):
    if ad not in _yuklu:
        _yuklu[ad] = ctypes.CDLL(CATI.format(ad))
    return _yuklu[ad]


def _sinif(ad):
    return _o.objc_getClass(ad.encode())


def _m(nesne, ad, *deger, tur=(), donen=c_void_p):
    """[nesne ad:deger ...]. `tur`: değerlerin C türleri."""
    return ctypes.CFUNCTYPE(donen, c_void_p, c_void_p, *tur)(_gonder)(nesne, _o.sel_registerName(ad.encode()), *deger)


@contextmanager
def _havuz():
    """Cocoa'nın geçici nesneleri iş bitince bırakılsın."""
    h = _o.objc_autoreleasePoolPush()
    try:
        yield
    finally:
        _o.objc_autoreleasePoolPop(h)


def _yazi(t):
    return _m(_sinif('NSString'), 'stringWithUTF8String:', t.encode(), tur=(c_char_p,))


def _adres(yol):
    return _m(_sinif('NSURL'), 'fileURLWithPath:', _yazi(str(yol)), tur=(c_void_p,))


# ---- yerler ve bilgisayar

def yerel():
    """Programların kendi verisini koyduğu klasör."""
    return Path.home() / 'Library/Application Support'


def bulutlar():
    """Bulut klasörünün durabileceği yerler, denenecek sırayla. iCloud Drive her Mac'te vardır, sona kalır."""
    e = Path.home()
    try:
        L = sorted((e / 'Library/CloudStorage').iterdir())
    except OSError:
        L = []
    drive = [y / a for y in L if y.name.startswith('GoogleDrive') for a in ('My Drive', 'Drive’ım', "Drive'ım")]
    return drive + [y for y in L if y.name.startswith(('OneDrive', 'Dropbox'))] + [e / 'Dropbox', e / 'Library/Mobile Documents/com~apple~CloudDocs']


def belgeler():
    """Notlar kullanıcının ana klasöründe durur. Belgeler olsaydı Mac ilk açılışta izin sorar, iCloud da dosyaları diskten çekip alabilirdi."""
    return Path.home()


def bellek():
    """Bilgisayarın belleği, GB."""
    return os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2 ** 30


def paket_ailesi(exe=None):
    return ''


def makine_no():
    """Bu bilgisayarın değişmeyen numarası."""
    b, sn = (ctypes.c_ubyte * 16)(), (ctypes.c_long * 2)(5, 0)
    return bytes(b).hex() if _c.gethostuuid(b, sn) == 0 else ''


def kimlik():
    pass


def yeri_uygun():
    """Kurulum penceresinin içinden açılınca program salt okunur diskten çalışır, disk çıkarılınca da kapanır."""
    return not sys.executable.startswith('/Volumes/') and '/AppTranslocation/' not in sys.executable


# ---- eşitleme anahtarı

HESAP = 'eşitleme'                                      # paket denemesi kendi adını kullanır, sonra siler


def _anahtarlik(sil=False, yeni=True):
    """Bu Mac'in kendi anahtarı. Anahtarlık'ta durur; dosya başka bilgisayara kopyalansa da onsuz açılmaz."""
    g = _cati('Security')
    _cati('Foundation')
    g.SecItemCopyMatching.argtypes, g.SecItemAdd.argtypes, g.SecItemDelete.argtypes = [c_void_p, c_void_p], [c_void_p, c_void_p], [c_void_p]

    def ad(a):
        return c_void_p.in_dll(g, a).value

    def soz(L):
        a, b = zip(*L)
        t = c_void_p * len(L)
        return _m(_sinif('NSDictionary'), 'dictionaryWithObjects:forKeys:count:', t(*b), t(*a), len(L), tur=(c_void_p, c_void_p, c_uint64))
    with _havuz():
        kim = [(ad('kSecClass'), ad('kSecClassGenericPassword')), (ad('kSecAttrService'), _yazi('Misola')), (ad('kSecAttrAccount'), _yazi(HESAP))]
        if sil:
            return g.SecItemDelete(soz(kim))
        evet = _m(_sinif('NSNumber'), 'numberWithBool:', True, tur=(c_bool,))
        for _ in range(2):
            v = c_void_p()
            d = g.SecItemCopyMatching(soz([*kim, (ad('kSecReturnData'), evet)]), ctypes.byref(v))
            if d == 0:
                b = ctypes.string_at(_m(v, 'bytes'), _m(v, 'length', donen=c_uint64))
                _m(v, 'release')
                if len(b) != 32:
                    raise OSError('Anahtar korunamadı.')
                return b
            if d != -25300 or not yeni:                 # -25300: daha yok
                break
            b = secrets.token_bytes(32)
            d = g.SecItemAdd(soz([*kim, (ad('kSecAttrLabel'), _yazi('Misola')), (ad('kSecValueData'), _m(_sinif('NSData'), 'dataWithBytes:length:', b, 32, tur=(c_char_p, c_uint64)))]), None)
            if d not in (0, -25299):                    # -25299: o arada başkası ekledi
                break
    raise OSError(f'Anahtar korunamadı ({d}).')


def koru(b):
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    n = secrets.token_bytes(12)
    return n + ChaCha20Poly1305(_anahtarlik()).encrypt(n, b, b'misola')


def ac(b):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    try:
        return ChaCha20Poly1305(_anahtarlik(yeni=False)).decrypt(b[:12], b[12:], b'misola')
    except (InvalidTag, ValueError):
        raise OSError('Anahtar bu Mac’te açılmıyor.') from None


# ---- dosyalar

def degistir(y, g, yedek):
    """`y`nin yerine `g`yi tek adımda koyar, çıkan hâli `yedek`te kalır. Olmadıysa False."""
    if _c.renamex_np(os.fsencode(y), os.fsencode(g), c_uint32(2)):      # 2: iki dosya yer değiştirir
        return False
    try:
        os.replace(g, yedek)
    except OSError:                                     # eski hâli saklanamıyorsa hiç değiştirilmemiş olsun
        _c.renamex_np(os.fsencode(y), os.fsencode(g), c_uint32(2))
        return False
    return True


@contextmanager
def tek_basina(yol):
    """Dosyayı açar ve kilitler. Mac'te kilit başka programı durdurmaz; dosya o arada yenisiyle değiştirildiyse yazdığımız boşa gitmiş sayılır."""
    try:
        f = open(yol, 'rb+')
    except FileNotFoundError:
        raise ValueError('Dosya artık yerinde yok.') from None
    except OSError:
        raise ValueError('Bu dosyaya yazamıyorum.') from None
    with f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Dosya şu an başka bir programda açık.') from None
        except OSError:                                 # ağ diski kilit tanımıyor
            pass
        yield f
        f.flush()
        try:
            ayni = os.fstat(f.fileno()).st_ino == os.stat(yol).st_ino
        except FileNotFoundError:
            ayni = False
        if not ayni:
            raise ValueError('Dosya o arada değişti, yeniden dene.')


class _KUTU(ctypes.Structure):
    _fields_ = [(a, c_double) for a in ('x', 'y', 'en', 'boy')]


def paylas(yol, pencere=0):
    """Dosyayı Mac'in paylaş menüsüne verir. Dönen: menü açıldı mı."""
    if not pencere or _ekransiz():
        return False
    _cati('AppKit')
    with _havuz():
        L = _m(_sinif('NSArray'), 'arrayWithObject:', _adres(yol), tur=(c_void_p,))
        eski, _yuklu['paylas'] = _yuklu.get('paylas'), _m(_m(_sinif('NSSharingServicePicker'), 'alloc'), 'initWithItems:', L, tur=(c_void_p,))
        if eski:
            _m(eski, 'release')
        k = _KUTU(*_fare(pencere), 1, 1)
        _m(_yuklu['paylas'], 'showRelativeToRect:ofView:preferredEdge:', k, pencere, 1, tur=(_KUTU, c_void_p, c_uint64), donen=None)
    return True


class _NOKTA(ctypes.Structure):
    _fields_ = [('x', c_double), ('y', c_double)]


def _fare(gorunum):
    """Farenin görünümdeki yeri: menü oradan açılır."""
    n = _m(_m(gorunum, 'window'), 'mouseLocationOutsideOfEventStream', donen=_NOKTA)
    n = _m(gorunum, 'convertPoint:fromView:', n, None, tur=(_NOKTA, c_void_p), donen=_NOKTA)
    return n.x, n.y


# ---- ayarlar

def _gorev():
    return Path.home() / f'Library/LaunchAgents/{PAKET}.plist'


def acilista(ac=None):
    """Program oturumla birlikte açılıyor mu? ac verilirse açar ya da kapatır. Dönen: son hâli."""
    y, kim = _gorev(), f'gui/{os.getuid()}'

    def yaz():
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_bytes(plistlib.dumps(dict(Label=PAKET, ProgramArguments=[sys.executable, '--arka'], RunAtLoad=True, ProcessType='Interactive', LimitLoadToSessionType='Aqua', AssociatedBundleIdentifiers=[PAKET])))
    if ac is not None:
        if ac:
            yaz()
            subprocess.run(['/bin/launchctl', 'enable', f'{kim}/{PAKET}'], capture_output=True)      # Sistem Ayarları'ndan kapatılmış olabilir
        else:
            y.unlink(missing_ok=True)                   # `bootout` kullanılmaz: oturumla açıldıysak bizi de kapatır
        return ac
    try:
        if plistlib.loads(y.read_bytes())['ProgramArguments'][0] != sys.executable:
            yaz()                                       # program başka klasöre taşınmış. Sistem Ayarları'ndan kapatıldıysa kapalı kalır
    except (OSError, ValueError, KeyError, IndexError, plistlib.InvalidFileException):
        return False
    r = subprocess.run(['/bin/launchctl', 'print-disabled', kim], capture_output=True, text=True).stdout
    return not any(f'"{PAKET}"' in q and q.rstrip().endswith(('disabled', 'true')) for q in r.splitlines())


def goster(yol):
    subprocess.run(['/usr/bin/open', str(yol)], capture_output=True)


def ses_ayari():
    goster('x-apple.systempreferences:com.apple.Sound-Settings.extension?input')


def mikrofon_ayari():
    goster('x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone')


def acilis_ayari():
    goster('x-apple.systempreferences:com.apple.LoginItems-Settings.extension')


# ---- ekran

def tam_ekran():
    """Tam ekran program ayrı bir alanda durur, şerit oraya zaten çıkmaz."""
    return False


def canlandirma_kapali():
    _cati('AppKit')
    with _havuz():
        return bool(_m(_m(_sinif('NSWorkspace'), 'sharedWorkspace'), 'accessibilityDisplayShouldReduceMotion', donen=c_bool))


def acik_cubuk():
    """Menü çubuğundaki işareti Mac kendi boyar."""
    return None


def _ekransiz():
    """Testler ekransız koşar: orada pencere numarası Cocoa nesnesi değildir, çağırmak programı düşürür."""
    return os.environ.get('QT_QPA_PLATFORM') == 'offscreen'


def _pencere(no):
    _cati('AppKit')
    return None if _ekransiz() else _m(no, 'window')      # boş nesneye söylenen söz etkisizdir


def pencere_boya(no):
    """Başlık çubuğu pencereyle aynı renkte."""
    with _havuz():
        w = _pencere(no)
        r = _m(_sinif('NSColor'), 'colorWithSRGBRed:green:blue:alpha:', 8 / 255, 9 / 255, 13 / 255, 1., tur=(c_double,) * 4)
        _m(w, 'setAppearance:', _m(_sinif('NSAppearance'), 'appearanceNamed:', _yazi('NSAppearanceNameDarkAqua'), tur=(c_void_p,)), tur=(c_void_p,), donen=None)
        _m(w, 'setTitlebarAppearsTransparent:', True, tur=(c_bool,), donen=None)
        _m(w, 'setBackgroundColor:', r, tur=(c_void_p,), donen=None)


def serit_kur(no):
    """Şerit başka bir program öndeyken de görünür ve her masaüstüne gelir."""
    with _havuz():
        w = _pencere(no)
        _m(w, 'setHidesOnDeactivate:', False, tur=(c_bool,), donen=None)
        _m(w, 'setCollectionBehavior:', 1 | 1 << 4 | 1 << 6, tur=(c_uint64,), donen=None)      # her alanda, yerinde sabit, pencere gezintisinde yok


def calisma_yeri(pencerede):
    """Pencere açıkken Dock'ta da durur, kapanınca yalnız menü çubuğunda kalır."""
    if _ekransiz():
        return
    _cati('AppKit')
    with _havuz():
        _m(_m(_sinif('NSApplication'), 'sharedApplication'), 'setActivationPolicy:', 0 if pencerede else 1, tur=(c_int64,), donen=c_bool)
        if pencerede:
            _m(_m(_sinif('NSApplication'), 'sharedApplication'), 'activateIgnoringOtherApps:', True, tur=(c_bool,), donen=None)


def yeniden_acilinca(f):
    """Program zaten çalışırken simgesine yeniden basılınca pencere gelsin. Olayı Qt'nin temsilcisi alıyor, yanıtı değiştirilir."""
    if _ekransiz():
        return
    T = ctypes.CFUNCTYPE(c_bool, c_void_p, c_void_p, c_void_p, c_bool)
    _yuklu['yeniden'] = i = T(lambda *_: (f(), False)[1])      # saklanır, yoksa Python siler
    _o.class_replaceMethod.argtypes = [c_void_p, c_void_p, T, c_char_p]
    _o.class_replaceMethod(_o.object_getClass(_m(_m(_sinif('NSApplication'), 'sharedApplication'), 'delegate')), _o.sel_registerName(b'applicationShouldHandleReopen:hasVisibleWindows:'), i, b'B@:@B')


# ---- ses

SES_YOLU = 'Core Audio'


def ses_secenegi(sd):
    return None                                         # 16 kHz'e çevirmeyi PortAudio yapar


def mikrofon_izni():
    """'var', 'yok' ya da 'sorulacak'. Sorulacaksa Mac, mikrofon ilk açılınca kendi penceresiyle sorar; o sırada ses yerine sıfır gelir."""
    _cati('AVFoundation')
    with _havuz():
        d = _m(_sinif('AVCaptureDevice'), 'authorizationStatusForMediaType:', _yazi('soun'), tur=(c_void_p,), donen=c_int64)
    return {0: 'sorulacak', 3: 'var'}.get(d, 'yok')


def cal(yol):
    s = _cati('AudioToolbox')
    no = _yuklu.get(('nota', str(yol)))
    if no is None:
        no = c_uint32()
        s.AudioServicesCreateSystemSoundID.argtypes = [c_void_p, c_void_p]
        with _havuz():
            if s.AudioServicesCreateSystemSoundID(_adres(yol), ctypes.byref(no)):
                return
        _yuklu[('nota', str(yol))] = no
    s.AudioServicesPlaySystemSound(no)


# ---- paket denemesi

def disaridan(kok):
    """Mac'in ve paketin dışından yüklenen kitaplıklar. Boş değilse paket başka bilgisayarda çalışmaz."""
    _c._dyld_get_image_name.restype = c_char_p
    ad = [os.path.realpath(_c._dyld_get_image_name(c_uint32(i)).decode()) for i in range(_c._dyld_image_count())]
    return [a for a in ad if not a.startswith((str(Path(kok).resolve()), '/System/', '/usr/lib/'))]
