"""Klasör ve Drive için uçtan uca şifreli eşitleme. Ses cihazda kalır."""
import base64, hashlib, json, os, re, secrets, threading, time, zlib
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .ayar import gunluk, yaz
from .defter import SILINDI
from .sistem import koru, ac, bulutlar
from .yer import ALT, PAKET, YANIT, Bekle, Dolu, Giris, KlasorYeri, YanitKayip

SURUM, BAS = 1, b'MIS1'
KIMLIK, KASA = re.compile(r'[0-9a-f]{16,32}'), re.compile(r'[0-9a-f]{24}')
BOZUK = (InvalidTag, ValueError, KeyError, TypeError, zlib.error, RecursionError, OverflowError)
EN_BOY, PARTI_BOY, PARTI, TOPLA, SILME = 64 << 20, 16 << 20, 200, 100, 86400


class AnahtarYanlis(Exception):
    """Girilen anahtar bu klasördeki notları açmıyor."""


# ---- anahtar

def anahtar_yaz(b):
    """16 baytlık anahtarı, yazım hatasını yakalayan ekiyle, dörtlü gruplar hâlinde gösterir."""
    t = base64.b32encode(b + hashlib.sha256(b'misola' + b).digest()[:4]).decode()
    return '-'.join(t[i:i + 4] for i in range(0, 32, 4))


def anahtar_oku(t):
    t = re.sub(r'[\s-]', '', t).upper().replace('0', 'O').replace('1', 'I').replace('8', 'B')
    try:
        b = base64.b32decode(t)
    except ValueError:
        b = b''
    if len(b) != 20 or hashlib.sha256(b'misola' + b[:16]).digest()[:4] != b[16:]:
        raise AnahtarYanlis('Anahtar eksik ya da yanlış yazılmış.')
    return b[:16]


def bulut_klasoru():
    """Bilgisayarda bulunan ilk bulut klasörü; seçme penceresi orada açılsın."""
    for y in bulutlar():
        try:
            if y.is_dir():
                return str(y)
        except OSError:
            pass
    return str(Path.home())


def _surum(v):
    if not isinstance(v, dict) or not all(isinstance(k, str) and type(n) is int and 0 < n < 1 << 53 for k, n in v.items()):
        raise ValueError('sürüm')
    return v


def _temiz(u):
    """Gelen notun biçimi. Dosya adına ya da üst bilgiye karışacak her şey burada denetlenir."""
    for a in ('mv', 'yv', 'sg', *(['tv'] if 'tv' in u else [])):      # tv, ys ve dal 1.0.1 ile geldi
        _surum(u[a])
    if 'dal' in u:
        for a in u['dal']['L']:
            if not (isinstance(a['metin'], str) and a['metin'].strip() and type(a['mz']) is int and 0 <= a['mz'] < 1 << 53 and isinstance(a['mc'], str)):
                raise ValueError('dal')
        if not u['dal']['L'] and not (u['sil'] and u['metin'] == SILINDI):
            raise ValueError('dal')
        u = dict(u, dal=dict(L=[dict(metin=a['metin'], mv=_surum(a['mv']), mz=a['mz'], mc=a['mc'], yv=_surum(a['yv'])) for a in u['dal']['L']],
                             K=[(_surum(m), _surum(v)) for m, v in u['dal']['K']]))
    if not (KIMLIK.fullmatch(u['id']) and (u['cakisma'] is None or KIMLIK.fullmatch(u['cakisma'])) and isinstance(u['metin'], str) and u['metin'].strip() and isinstance(u['konu'], str)
            and all(type(u[a]) is int and 0 <= u[a] < 1 << 53 for a in ('mz', 'yz')) and all(isinstance(u[a], str) for a in ('mc', 'yc')) and u['sil'] in (0, 1) and u.get('ys', 0) in (0, 1)):
        raise ValueError('not')
    d = u.get('dalga')
    if d is not None and not (isinstance(d, list) and len(d) <= 512 and all(type(v) is int and 0 <= v <= 100 for v in d)):
        raise ValueError('dalga')
    return dict(u, tarih=datetime.fromisoformat(u['tarih']).isoformat(), sil=int(u['sil']))


def kod_a(ham):
    if len(ham) != 16:
        raise AnahtarYanlis
    return 'MISOLA:A:' + anahtar_yaz(ham).replace('-', '')


def kod_oku(yazi):
    if re.fullmatch('MISOLA:A:[A-Z2-7]{32}', yazi):
        return 'A', anahtar_oku(yazi[9:])
    if re.fullmatch('MISOLA:B:[A-Z2-7]{64}', yazi):
        b = base64.b32decode(yazi[9:])
        return 'B', b[:8], b[8:]
    raise AnahtarYanlis('Kod okunamadı.')


def cevapla(yer, kasa, ham, sid, k):
    if not KASA.fullmatch(kasa) or len(ham) != 16 or len(sid) != 8 or len(k) != 32:
        raise ValueError('kod')
    n = secrets.token_bytes(12)
    b = ChaCha20Poly1305(k).encrypt(n, ham, ('misola eslesme|' + kasa).encode())
    yer.yaz(f'es-{sid.hex()}.json', json.dumps(dict(surum=1, kasa=kasa, n=n.hex(), b=b.hex())).encode())


class KodB:
    def __init__(s):
        s.sid, s.k = secrets.token_bytes(8), secrets.token_bytes(32)
        s.yazi = 'MISOLA:B:' + base64.b32encode(s.sid + s.k).decode()
        s.son = time.monotonic() + 300
        s.dosya = None

    def dene(s, yer):
        if time.monotonic() >= s.son:
            return None
        for d in yer.liste():
            if d.ad != f'es-{s.sid.hex()}.json':
                continue
            try:
                o = json.loads(yer.oku(d, 4096))
                if o['surum'] != 1 or not KASA.fullmatch(o['kasa']):
                    continue
                ham = ChaCha20Poly1305(s.k).decrypt(bytes.fromhex(o['n']), bytes.fromhex(o['b']),
                                                    ('misola eslesme|' + o['kasa']).encode())
                if len(ham) == 16 and time.monotonic() < s.son:
                    s.dosya = d                         # katıl başarılı olunca çağıran siler
                    return ham
            except BOZUK:
                continue

    def bekle(s, yer, esit, iptal, nesil=None):
        """Kod ekrandayken arka planda çalışır. Süre biterse yeni kod gerekir."""
        nesil = esit.nesil if nesil is None else nesil
        while not iptal.is_set() and time.monotonic() < s.son:
            esit._bak(nesil)
            ham = s.dene(yer)
            if ham and not iptal.is_set():
                esit._bak(nesil)
                if not esit._katil(yer, ham, nesil, lambda: iptal.is_set() or time.monotonic() >= s.son):
                    return False
                try:
                    yer.sil(s.dosya)
                except OSError:                         # bağlandı bile; kalan yanıtı eşitleme bir saat sonra temizler
                    pass
                return True
            iptal.wait(min(2, max(0, s.son - time.monotonic())))
        return False


def _sifre(ham, kasa):
    return ChaCha20Poly1305(HKDF(hashes.SHA256(), 32, kasa.encode(), b'misola notlar').derive(ham))


def _kasalar(L):
    return sorted((d for d in L if d.ad == 'kasa.json'), key=lambda d: (d.an, d.kimlik))


def _dene(b, ham):
    o = json.loads(b)
    if o['surum'] != SURUM or not KASA.fullmatch(o['kasa']) or len(ham) != 16:
        raise ValueError('kasa')
    k, v = o['kasa'], bytes.fromhex(o['dene'])
    if _sifre(ham, k).decrypt(v[:12], v[12:], k.encode()) != b'misola':
        raise InvalidTag
    return k


def _acik(L):
    return json.dumps(dict(surum=SURUM, notlar=L), ensure_ascii=False).encode()


def _paket(ham, kasa, ad, L):
    n = secrets.token_bytes(12)
    ek = f'misola{SURUM}|{kasa}|{ad}'.encode()
    return BAS + n + _sifre(ham, kasa).encrypt(n, zlib.compress(_acik(L), 6), ek)


def _coz(ham, kasa, ad, b):
    if b[:4] != BAS or not 32 <= len(b) <= EN_BOY:
        raise ValueError('biçim')
    ek = f'misola{SURUM}|{kasa}|{ad}'.encode()
    z = zlib.decompressobj()
    v = z.decompress(_sifre(ham, kasa).decrypt(b[4:16], b[16:], ek), EN_BOY)
    if z.unconsumed_tail or not z.eof or z.unused_data:
        raise ValueError('boy')
    o = json.loads(v)
    if o['surum'] != SURUM or not isinstance(o['notlar'], list) or not o['notlar']:
        raise ValueError('sürüm')
    return [_temiz(u) for u in o['notlar']]


class _Bitti(OSError): pass


class Esit:
    def __init__(s, defter, ayar, haber=lambda: None, bekle=6, drive=None):
        s.d, s.ayar, s.haber, s.bekle, s.drive = defter, ayar, haber, bekle, drive
        s.kilit, s.uyan, s.bitti, s.ip = threading.RLock(), threading.Event(), False, None
        s.hal, s.son, s.bozuk, s.kasa, s.ham = 'kapalı', None, {}, None, None
        s.nesil, s.calisiyor, s.tekrar, s.tarandi = 0, False, False, False
        s.sonra = s.degisim = 0
        with s.d.k:
            s.d.db.execute('create table if not exists esit(ad text primary key)')
        s.dosya, s.aday = (Path(ayar.veri) / a for a in ('esit.anahtar', 'esit.aday'))
        if s.dosya.exists():
            try:
                s._yukle()
            except (OSError, *BOZUK):
                s.hal = 'anahtar'

    @property
    def kok(s):
        return KlasorYeri(s.ayar['esit']['klasor']).kok

    @staticmethod
    def var_mi(klasor):
        return (KlasorYeri(klasor).kok / 'kasa.json').is_file()

    def kur(s, klasor, n=None):
        Path(klasor).mkdir(parents=True, exist_ok=True)
        return s.kur_yer(KlasorYeri(klasor), n)

    def katil(s, klasor, yazi):
        s.katil_yer(KlasorYeri(klasor), anahtar_oku(yazi))

    def _bak(s, nesil):
        if s.bitti or nesil != s.nesil:
            raise _Bitti

    def _adaylar(s):
        """Kasası yazılmış ama bağlanamadan kapanılmış olabilecek anahtarlar."""
        try:
            return json.loads(ac(s.aday.read_bytes()))
        except (OSError, *BOZUK):
            return []

    def _aday_yaz(s, L):
        if L:
            yaz(s.aday, koru(json.dumps(L).encode()))
        else:
            s.aday.unlink(missing_ok=True)

    def kur_yer(s, yer, n=None):
        """n: işin başladığı nesil. O arada başka yoldan bağlanıldıysa bu iş _Bitti ile düşer."""
        n = s.nesil if n is None else n
        s._bak(n)
        if L := _kasalar(yer.liste()):
            b = yer.oku(L[0], 4096)
            for o in s._adaylar():
                try:
                    ham = bytes.fromhex(o['ham'])
                    kasa = _dene(b, ham)
                except BOZUK:
                    continue
                s._bagla(n, yer, ham, kasa)
                return anahtar_yaz(ham)
            raise FileExistsError('Zaten bir kasa var.')
        ham, kasa, iv = secrets.token_bytes(16), secrets.token_hex(12), secrets.token_bytes(12)
        dene = iv + _sifre(ham, kasa).encrypt(iv, b'misola', kasa.encode())
        b = json.dumps(dict(surum=SURUM, kasa=kasa, dene=dene.hex())).encode()
        s._bak(n)
        once = s._adaylar()
        s._aday_yaz([*once, dict(kasa=kasa, ham=ham.hex())])      # anahtarı saklanamayan kasa hiç açılmaz
        try:
            d = yer.yaz('kasa.json', b)
        except YanitKayip:
            # Sunucu yazmış, yalnız yanıt kaybolmuş olabilir.
            s._bak(n)
            d = None
        for _ in range(3):
            s._bak(n)
            L = _kasalar(yer.liste())
            if d is None:
                for x in L:
                    s._bak(n)
                    if yer.oku(x, 4096) == b:
                        d = x
                        break
            if d and any(x.kimlik == d.kimlik for x in L):
                break
        else:
            raise OSError('Kasa listede yok.')
        s._bak(n)
        if L[0].kimlik != d.kimlik:
            yer.sil(d)
            s._aday_yaz(once)
            raise FileExistsError('Zaten bir kasa var.')
        if yer.oku(d, 4096) != b:
            raise OSError('Kasa doğrulanamadı.')
        s._bagla(n, yer, ham, kasa)
        return anahtar_yaz(ham)

    def katil_yer(s, yer, ham, n=None, iptal=lambda: False, ilk=False):
        """ilk: anahtar yalnız ilk kasanınsa bağlanır. İki kasa kalmışsa cihazlar ilkinde buluşur."""
        return s._katil(yer, ham, s.nesil if n is None else n, iptal, ilk)

    def _katil(s, yer, ham, n, iptal, ilk=False):
        s._bak(n)
        for d in _kasalar(yer.liste())[:1 if ilk else None]:
            s._bak(n)
            try:
                kasa = _dene(yer.oku(d, 4096), ham)
            except BOZUK:
                continue
            if iptal():
                return False
            s._bagla(n, yer, ham, kasa)
            return True
        raise AnahtarYanlis('Bu anahtar bu kasanın değil.')

    def _bagla(s, n, yer, ham, kasa):
        klasor = isinstance(yer, KlasorYeri)
        e = dict(acik=True, klasor=str(yer.klasor) if klasor else '', tur='klasor' if klasor else 'drive')
        with s.kilit:
            s._bak(n)
            # Ayar da yazılana dek anahtarda hedefi tut. Açılışta aynı işlem tekrarlanabilir.
            yaz(s.dosya, koru(json.dumps(dict(kasa=kasa, ham=ham.hex(), esit=e)).encode()))
            s.nesil += 1
            s.ayar.koy(esit=dict(s.ayar['esit'], kapandi=False))
            s.ham, s.kasa, s.bozuk, s.sonra, s.son = None, None, {}, 0, None
            s._yukle()
            try:
                s._aday_yaz([o for o in s._adaylar() if o['kasa'] != kasa])
            except OSError:                             # bağlandı bile
                pass
            s.hal = 'tamam'
        s.uyan.set()

    def _yukle(s):
        if s.ham is not None:
            return
        o = json.loads(ac(s.dosya.read_bytes()))
        ham, kasa = bytes.fromhex(o['ham']), o['kasa']
        if len(ham) != 16 or not KASA.fullmatch(kasa):
            raise ValueError('anahtar')
        if s.ayar['esit'].get('kapandi'):               # yarım kalmış bağlantı kapatılmış, o sırada bu dosyaya yazılamamış
            o.pop('esit', None)
        if 'esit' in o or s.ayar['esit']['acik']:
            with s.d._t():
                if s.d.bilgi('kasa') != kasa:
                    s.d.bilgi('esit_sil', '')
                    s.d.db.execute('delete from sira')
                    L = {r['id']: r['sil'] for r in s.d.db.execute('select id, sil from nt where dis=0').fetchall()}
                    if s.d.bilgi('kasa'):
                        s.d.bilgi('kasa:' + s.d.bilgi('kasa'), json.dumps(sorted(set(L).difference(json.loads(s.d.bilgi('esit_haric') or '[]')))))
                    # Önceki kasada silinenler tam kopyaya da girmesin. Bu kasaya geri dönülüyorsa onun bildiği notların silindiği haber verilir.
                    bilen = set(json.loads(s.d.bilgi('kasa:' + kasa) or '[]'))
                    s.d.bilgi('esit_haric', json.dumps([i for i, sil in L.items() if sil and i not in bilen]))
                    s.d.yazisiz_yap([i for i, sil in L.items() if sil and i in bilen])
                    for i, sil in L.items():
                        if not sil or i in bilen:
                            s.d._sirala(i)
                    s.d.bilgi('kasa', kasa)
        if 'esit' in o:
            s.ayar.koy(esit=o.pop('esit'))
            yaz(s.dosya, koru(json.dumps(o).encode()))
        s.ham, s.kasa = ham, kasa

    def birak(s):
        with s.kilit:
            s.nesil += 1
            try:                                        # yarım kalmış bağlantı sonraki açılışta sürdürülmesin
                o = json.loads(ac(s.dosya.read_bytes()))
                if o.pop('esit', None):
                    yaz(s.dosya, koru(json.dumps(o).encode()))
            except (OSError, *BOZUK):
                pass
            s.ayar.koy(esit=dict(s.ayar['esit'], acik=False, kapandi=True))
            s.hal, s.sonra = 'kapalı', 0
        s.haber()

    def sakli(s):
        """Bu bilgisayarda duran anahtar. Eşitleme kapalıyken de bilinir."""
        try:
            return bytes.fromhex(json.loads(ac(s.dosya.read_bytes()))['ham'])
        except (OSError, *BOZUK):
            return None

    def anahtar(s):
        with s.kilit:
            s._yukle()
            return anahtar_yaz(s.ham)

    def bekleyen(s):
        with s.kilit:
            if s.bitti:
                return 0
            with s.d.k:
                return s.d.db.execute('select count(*) from sira').fetchone()[0]

    def tur(s):
        with s.kilit:
            if s.bitti:
                return 'kapalı'
            if s.calisiyor:
                s.tekrar = True
                return s.hal
            s.calisiyor = True
        try:
            while True:
                s._tur()
                with s.kilit:
                    if s.bitti or not s.tekrar:
                        s.calisiyor = False
                        return s.hal
                    s.tekrar = False
        except BaseException:
            with s.kilit:
                s.calisiyor = False
            raise

    def _tur(s):
        with s.kilit:
            e = s.ayar['esit']
            if s.bitti or not e['acik']:
                s.hal = 'kapalı'
                return
            if time.monotonic() < s.sonra:
                return
            n, eski = s.nesil, (s.hal, s.bekleyen())
        sonra = 0
        try:
            with s.kilit:
                s._bak(n)
                s._yukle()
                t = _Tur(s, s.ayar['esit'])
            hal = t.calistir()
        except _Bitti:
            return
        except Bekle as hata:
            hal, sonra = 'bekle', time.monotonic() + hata.sn
        except Dolu:
            hal = 'dolu'
        except Giris:
            hal = 'giris'
        except AnahtarYanlis:
            hal = 'anahtar'
        except BOZUK:
            hal = 'kasa'
        except OSError:
            hal = 'yok'
        with s.kilit:
            if n != s.nesil or s.bitti:
                return
            s.hal, s.sonra = hal, sonra
            if hal in ('tamam', 'iki'):
                s.son = time.time()
            if eski != (hal, s.bekleyen()):
                s.haber()

    def basla(s):
        if s.ip:
            return
        s.d.dinleyen.append(s._degisti)
        s.ip = threading.Thread(target=s._don, daemon=True, name='esit')
        s.ip.start()

    def _degisti(s, o):
        if o.get('tur') != 'esit':
            s.degisim = time.monotonic() + 1.5
            s.uyan.set()

    def _don(s):
        while not s.bitti:
            try:
                s.tur()
            except Exception as e:
                gunluk(f'{datetime.now():%Y-%m-%d %H:%M:%S} eşitleme: {type(e).__name__}')
            sure = s.sonra - time.monotonic()
            s.uyan.wait(sure if sure > 0 else 60 if s.ayar['esit'].get('tur') == 'drive' else s.bekle)
            while not s.bitti:
                s.uyan.clear()
                kalan = s.degisim - time.monotonic()
                if kalan <= 0 or not s.uyan.wait(kalan):
                    break

    def dur(s):
        with s.kilit:
            s.bitti = True
            s.nesil += 1
            if s._degisti in s.d.dinleyen:
                s.d.dinleyen.remove(s._degisti)
            s.uyan.set()

    def yazi(s):
        n, drive = s.bekleyen(), s.ayar['esit'].get('tur') == 'drive'
        yer = 'Drive’a' if drive else 'Klasöre'
        return {'kapalı': 'Kapalı', 'yok': yer + ' ulaşılamıyor' + (f', {n} not sırada' if n else ''),
                'anahtar': 'Anahtar bu kasanın değil', 'kasa': 'Bu Google hesabında notların yok' if drive else 'Kasa dosyası okunamıyor',
                'iki': 'İki kasa var, bağlı kasayla eşitleniyor', 'giris': 'Drive’a yeniden giriş yap',
                'dolu': 'Drive’da yer yok', 'bekle': 'Drive bekletiyor, yeniden denenecek',
                'bozuk': 'Bazı notlar alınamadı, yeniden denenecek'}.get(s.hal) or (
                    f'{n} not sırada' if n else f'{datetime.fromtimestamp(s.son):%H.%M} itibarıyla tamam' if s.son else 'Başlıyor')


class _Tur:
    """Ağdan dönünce yalnız başladığımız bağlantı hâlâ açıksa yerel işlem yapabiliriz."""
    def __init__(s, e, ayar):
        s.e, s.d, s.n, s.ayar = e, e.d, e.nesil, ayar
        s.ham, s.kasa, s.bozuk = e.ham, e.kasa, e.bozuk
        s.drive = ayar.get('tur', 'klasor') == 'drive'

    @contextmanager
    def _yerel(s):
        with s.e.kilit:
            s.e._bak(s.n)
            with s.d.k:
                yield

    def _ag(s, f, *a):
        s.e._bak(s.n)
        v = f(*a)
        s.e._bak(s.n)
        return v

    def calistir(s):
        if s.drive and not s.e.drive:
            raise Giris
        s.yer = s.e.drive().oturum() if s.drive else KlasorYeri(s.ayar['klasor'])
        L = s._ag(s.yer.liste)
        kasalar = _kasalar(L)
        for i, d in enumerate(kasalar):
            try:
                b = s._ag(s.yer.oku, d, 4096)
                if json.loads(b)['kasa'] != s.kasa:
                    continue
                _dene(b, s.ham)
                break
            except InvalidTag:
                raise AnahtarYanlis from None
            except BOZUK:
                continue
        else:
            return 'kasa'
        with s._yerel():
            if not s.e.tarandi:                         # dizin kaybında önce yerel Markdown okunmalı
                s.d.tara()
                s.e.tarandi = True
        dosyalar = [d for d in L if PAKET.fullmatch(d.ad)]
        ayri = s._al(dosyalar, len(kasalar) > 1)
        s._ver()
        if not s.bozuk and not ayri:
            s._topla(dosyalar)
            for d in L:
                if YANIT.fullmatch(d.ad):
                    try:
                        an = datetime.fromisoformat(d.an.replace('Z', '+00:00')).timestamp()
                    except (ValueError, OSError, OverflowError):
                        continue
                    if time.time() - an > 3600:
                        s._ag(s.yer.sil, d)
        if i:
            return 'iki'
        return 'bozuk' if any(time.time() - t > 120 for t in s.bozuk.values()) else 'tamam'

    def _yaz(s, L):
        with s._yerel(), s.d._t():
            no = int(s.d.bilgi('esit_no') or 0) + 1
            ad = f'{s.d.cihaz}/{no:08d}-{secrets.token_hex(6)}'
            s.d.bilgi('esit_no', str(no))
            s.d.db.execute('insert into esit values(?)', (f'{s.kasa}/{ad}',))
        b = _paket(s.ham, s.kasa, ad, L)
        _coz(s.ham, s.kasa, ad, b)
        s._ag(s.yer.yaz, ad + '.mis', b)
        return ad.split('/')[1]

    def _paketle(s, idler):
        sinir = 1 << 20 if s.drive else PARTI_BOY
        tek = 4 << 20 if s.drive else PARTI_BOY
        bos = len(_acik([]))
        L, boy = [], bos
        for i in idler:
            with s._yerel():
                u = s.d.durum(i)
            n = len(json.dumps(u, ensure_ascii=False).encode())
            if n + bos > tek:
                continue
            if L and (len(L) >= PARTI or boy + 2 + n > sinir):
                yield L
                L, boy = [], bos
            boy += n + (2 if L else 0)
            L.append(u)
        if L:
            yield L

    def _oku(s, d):
        return _coz(s.ham, s.kasa, d.ad[:-4], s._ag(s.yer.oku, d, EN_BOY))

    def _al(s, dosyalar, cok):
        ayri = False
        with s._yerel():
            islenen = {r['ad'] for r in s.d.db.execute('select ad from esit')}
        degisen, gorulen = 0, set()
        for d in sorted(dosyalar, key=lambda d: (d.ad.split('/')[1], d.ad, d.kimlik)):
            cihaz, ad = d.ad.split('/')[0], d.ad[:-4]
            ana = f'{s.kasa}/{ad}'
            k = ana + '#' + d.kimlik if s.drive else ana
            gorulen.add(k)
            if k in islenen or ana in islenen:
                continue
            try:
                L = s._oku(d)
            except BOZUK as hata:
                # MIS1 zarfında kasa adı yok. Öteki kasanın paketlerini bozuk sayma.
                if cok and isinstance(hata, InvalidTag):
                    ayri = True
                    s.bozuk.pop(k, None)
                    continue
                s.bozuk.setdefault(k, time.time())
                continue
            with s._yerel():
                benim, tamam = cihaz in s.d.kimlikler, True
                if cihaz == s.d.cihaz:
                    s.d.yeni_cihaz()                    # yedekten dönmüş cihaz
                for u in L:
                    try:
                        with s.d._t():
                            yeni = s._biliyor(u['id'])
                            if benim:
                                s.d.ayir(u)
                            degisen += s.d.birles(u)
                            if yeni and s.d._r(u['id'])['sil']:
                                s.d._sirala(u['id'])
                    except OSError:                     # dosyası yazılamayan not ötekileri bekletmez, paket yeniden denenir
                        tamam = False
                if not tamam:
                    s.bozuk.setdefault(k, time.time())
                    continue
                s.d.db.execute('insert or ignore into esit values(?)', (k,))
                s.bozuk.pop(k, None)
        with s._yerel():
            for k in set(s.bozuk) - gorulen:
                s.bozuk.pop(k)
            if degisen:
                s.d._haber(tur='esit', sayi=degisen)
        return ayri

    def _biliyor(s, i):
        """Dışlanan not bu kasada da varmış: artık dışlanmaz. Silindiği bildirilir ama başka kasada yazılanı gitmez."""
        haric = json.loads(s.d.bilgi('esit_haric') or '[]')
        if i not in haric:
            return False
        s.d.bilgi('esit_haric', json.dumps([x for x in haric if x != i]))
        s.d.yazisiz_yap([i], ekle=True)
        return True

    def _ver(s):
        with s._yerel():
            no = {r['id']: r['no'] for r in s.d.db.execute('select id, no from sira order by no')}
        for L in s._paketle(no):
            s._yaz(L)
            with s._yerel(), s.d._t():
                s.d.db.executemany('delete from sira where id=? and no=?', [(u['id'], no[u['id']]) for u in L])
                eski = set(json.loads(s.d.bilgi('esit_haric') or '[]'))
                if eski.intersection(u['id'] for u in L):
                    s.d.bilgi('esit_haric', json.dumps(sorted(eski.difference(u['id'] for u in L))))

    def _topla(s, dosyalar):
        with s._yerel():
            ben, simdi = s.d.cihaz, time.time()
            bek = json.loads(s.d.bilgi('esit_sil') or 'null')
        var = {d.ad.split('/')[1][:-4]: d for d in dosyalar if d.ad.startswith(ben + '/')}
        if bek and bek['cihaz'] == ben:
            if simdi - bek['an'] <= SILME * (7 if s.drive else 1):
                return
            if not bek['yeni'] or not set(bek['yeni']) <= var.keys():
                with s._yerel():
                    s.d.bilgi('esit_sil', '')           # tam kopya eksilmiş, sonra yenisi yazılır
                return
            # Listede önceden işlenen ama sonradan bozulmuş paket de olabilir.
            try:
                for d in dosyalar:
                    s._oku(d)
            except BOZUK:
                return
            for ad in bek['eski']:
                if ad in var:
                    s._ag(s.yer.sil, var[ad])
            with s._yerel():
                s.d.bilgi('esit_sil', '')
        elif len(var) > TOPLA:
            with s._yerel():
                eski = set(json.loads(s.d.bilgi('esit_haric') or '[]'))
                idler = [r['id'] for r in s.d.db.execute('select id from nt where dis=0') if r['id'] not in eski]
            paketler = list(s._paketle(idler))
            if not idler or sum(map(len, paketler)) < len(idler):
                return
            yeni = [s._yaz(L) for L in paketler]
            with s._yerel():
                s.d.bilgi('esit_sil', json.dumps(dict(cihaz=ben, an=simdi, yeni=yeni, eski=sorted(var))))
