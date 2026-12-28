"""Eşitleme. Sunucu yok: kullanıcının kendi bulut klasörüne (Google Drive, OneDrive, Dropbox...) şifreli dosya bırakılır, taşımayı o program yapar.

<klasör>/Misola Eşitleme/kasa.json                 kasanın kimliği ve anahtar denemesi
<klasör>/Misola Eşitleme/<cihaz>/<no>-<rastgele>.mis   o cihazın değişiklikleri; yazıldıktan sonra hiç değişmez

Her cihaz yalnız kendi klasörüne yazar, böylece iki cihaz aynı dosyayı ezemez. Dosyalar hangi sırayla gelirse gelsin sonuç aynıdır
(bkz. Defter.birles). Bağlantı yokken değişiklikler `sira` tablosunda bekler. Ses kayıtları gönderilmez."""
import base64, ctypes, hashlib, json, os, re, secrets, threading, time, zlib
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .ayar import yaz

ALT, SURUM, BAS = 'Misola Eşitleme', 1, b'MIS1'
CIHAZ, DOSYA, KIMLIK = re.compile(r'[0-9a-z][0-9a-z-]{0,39}'), re.compile(r'\d{8}-[0-9a-f]{12}\.mis'), re.compile(r'[0-9a-f]{16,32}')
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


class _VERI(ctypes.Structure):
    _fields_ = [('n', wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_char))]


def _windows(ad, b):
    """Anahtarı bu Windows kullanıcısına bağlar: dosya başka bilgisayara kopyalansa da açılmaz."""
    g, c = _VERI(len(b), ctypes.cast(ctypes.create_string_buffer(b, len(b)), ctypes.POINTER(ctypes.c_char))), _VERI()
    if not getattr(ctypes.windll.crypt32, ad)(ctypes.byref(g), None, None, None, None, 1, ctypes.byref(c)):
        raise OSError('Anahtar korunamadı.')
    try:
        return ctypes.string_at(c.p, c.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(c.p, ctypes.c_void_p))


koru, ac = lambda b: _windows('CryptProtectData', b), lambda b: _windows('CryptUnprotectData', b)


def bulut_klasoru():
    """Bilgisayarda bulunan ilk bulut klasörü; seçme penceresi orada açılsın."""
    aday = [Path(f'{h}:/{a}') for h in 'GHIJ' for a in ('My Drive', 'Drive’ım', "Drive'ım")] + [Path.home() / 'Google Drive', Path.home() / 'Dropbox'] + [Path(os.environ[a]) for a in ('OneDrive',) if os.environ.get(a)]
    for y in aday:
        try:
            if y.is_dir():
                return str(y)
        except OSError:
            pass
    return str(Path.home())


def _temiz(u):
    """Gelen notun biçimi. Dosya adına ya da üst bilgiye karışacak her şey burada denetlenir."""
    for a in ('mv', 'yv', 'sg'):
        if not isinstance(u[a], dict) or not all(isinstance(k, str) and type(v) is int and 0 < v < 1 << 53 for k, v in u[a].items()):
            raise ValueError(a)
    if not (KIMLIK.fullmatch(u['id']) and (u['cakisma'] is None or KIMLIK.fullmatch(u['cakisma'])) and isinstance(u['metin'], str) and u['metin'].strip() and isinstance(u['konu'], str)
            and all(type(u[a]) is int and 0 <= u[a] < 1 << 53 for a in ('mz', 'yz')) and all(isinstance(u[a], str) for a in ('mc', 'yc')) and u['sil'] in (0, 1)):
        raise ValueError('not')
    d = u.get('dalga')
    if d is not None and not (isinstance(d, list) and len(d) <= 512 and all(type(v) is int and 0 <= v <= 100 for v in d)):
        raise ValueError('dalga')
    return dict(u, tarih=datetime.fromisoformat(u['tarih']).isoformat(), sil=int(u['sil']))


class Esit:
    def __init__(s, defter, ayar, haber=lambda: None, bekle=6):
        s.d, s.ayar, s.haber, s.bekle = defter, ayar, haber, bekle
        s.kilit, s.uyan, s.bitti, s.ip = threading.RLock(), threading.Event(), False, None
        s.hal, s.son, s.bozuk, s.kasa, s.ham = 'kapalı', None, {}, None, None
        s.tarandi = False
        with s.d.k:
            s.d.db.execute('create table if not exists esit(ad text primary key)')
        s.dosya = Path(ayar.veri) / 'esit.anahtar'

    # ---- açma, kapama

    @property
    def kok(s):
        return Path(s.ayar['esit']['klasor']) / ALT

    @staticmethod
    def var_mi(klasor):
        return (Path(klasor) / ALT / 'kasa.json').is_file()

    def _sifre(s, ham, kasa):
        return ChaCha20Poly1305(HKDF(hashes.SHA256(), 32, kasa.encode(), b'misola notlar').derive(ham))

    def kur(s, klasor):
        """Klasörde yeni kasa açar. Dönen: kurtarma anahtarı."""
        with s.kilit:
            if s.var_mi(klasor):
                raise FileExistsError('Bu klasörde zaten bir kasa var.')
            ham, kasa, n = secrets.token_bytes(16), secrets.token_hex(12), secrets.token_bytes(12)
            dene = n + s._sifre(ham, kasa).encrypt(n, b'misola', kasa.encode())
            s._bagla(klasor, ham, kasa)
            yaz(Path(klasor) / ALT / 'kasa.json', json.dumps(dict(surum=SURUM, kasa=kasa, dene=dene.hex())))
        return anahtar_yaz(ham)

    def katil(s, klasor, yazi):
        """Başka cihazın açtığı kasaya anahtarla girer."""
        ham = anahtar_oku(yazi)
        s._bagla(klasor, ham, s._dene(Path(klasor) / ALT, ham))

    def _dene(s, kok, ham):
        o = json.loads((kok / 'kasa.json').read_text('utf-8'))
        if o.get('surum') != SURUM:
            raise ValueError('sürüm')
        b = bytes.fromhex(o['dene'])
        try:
            s._sifre(ham, o['kasa']).decrypt(b[:12], b[12:], o['kasa'].encode())
        except InvalidTag:
            raise AnahtarYanlis('Bu anahtar bu klasörün değil.') from None
        return o['kasa']

    def _bagla(s, klasor, ham, kasa):
        with s.kilit:
            yaz(s.dosya, koru(json.dumps(dict(kasa=kasa, ham=ham.hex())).encode()))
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
                    s.d.bilgi('esit_sade', json.dumps([i for i, sil in L.items() if sil and i in bilen]))
                    for i, sil in L.items():
                        if not sil or i in bilen:
                            s.d._sirala(i)
                    s.d.bilgi('kasa', kasa)
            s.ham, s.kasa, s.bozuk = ham, kasa, {}
            s.ayar.koy(esit=dict(acik=True, klasor=str(klasor)))
        s.uyan.set()

    def birak(s):
        """Eşitlemeyi durdurur. Notlar ve klasördeki dosyalar yerinde kalır."""
        with s.kilit:
            s.ayar.koy(esit=dict(s.ayar['esit'], acik=False))
            s.hal = 'kapalı'
        s.haber()

    def anahtar(s):
        s._yukle()
        return anahtar_yaz(s.ham)

    def _yukle(s):
        if s.ham is None:
            o = json.loads(ac(s.dosya.read_bytes()))
            s.ham, s.kasa = bytes.fromhex(o['ham']), o['kasa']

    def bekleyen(s):
        with s.d.k:
            return s.d.db.execute('select count(*) from sira').fetchone()[0]

    # ---- tur

    def tur(s):
        """Gelenleri alır, bekleyenleri bırakır. Dönen: durum."""
        with s.kilit:
            if not s.ayar['esit']['acik']:
                s.hal = 'kapalı'
                return s.hal
            eski, kok = (s.hal, s.bekleyen()), s.kok
            try:
                s._yukle()
                if s._dene(kok, s.ham) != s.kasa:
                    raise AnahtarYanlis
                if not s.tarandi:                       # dizin yeni kuruluyorsa önce klasördeki yazılar okunsun, buluttaki eski hâl öne geçmesin
                    s.d.tara()
                    s.tarandi = True
                s._al(kok)
                s._ver(kok)
                s._topla(kok)
                s.hal, s.son = 'bozuk' if any(time.time() - t > 120 for t in s.bozuk.values()) else 'tamam', time.time()
            except AnahtarYanlis:
                s.hal = 'anahtar'
            except ValueError:
                s.hal = 'kasa'
            except OSError:                             # klasör yok, disk çıkmış, bulut programı kapalı: sıra bekler
                s.hal = 'yok'
            if eski != (s.hal, s.bekleyen()):
                s.haber()
            return s.hal

    def _ek(s, ad):
        return f'misola{SURUM}|{s.kasa}|{ad}'.encode()

    def _yaz(s, kok, L):
        """Bir parti notu tek, değişmez dosyaya koyar."""
        no = int(s.d.bilgi('esit_no') or 0) + 1
        ad, n = f'{s.d.cihaz}/{no:08d}-{secrets.token_hex(6)}', secrets.token_bytes(12)
        b = BAS + n + s._sifre(s.ham, s.kasa).encrypt(n, zlib.compress(json.dumps(dict(surum=SURUM, notlar=L), ensure_ascii=False).encode(), 6), s._ek(ad))
        with s.d._t():                                  # önce adı ayrılır: arada kesilirse kendi dosyasını yabancı sanmaz
            s.d.bilgi('esit_no', str(no))
            s.d.db.execute('insert into esit values(?)', (f'{s.kasa}/{ad}',))
        y = kok / f'{ad}.mis'
        yaz(y, b)
        if y.read_bytes() != b or len(s._coz(y, ad)) != len(L):      # öteki cihazın okuyacağı yoldan denenir
            raise OSError('dosya yazılamadı')
        return ad

    def _paketle(s, idler):
        """Notları, okuyanın sınırını aşmayacak partilere böler. Tek başına sığmayan not gönderilmez, sırada görünür."""
        L, boy = [], 0
        for i in idler:
            with s.d.k:
                u = s.d.durum(i)
            n = len(json.dumps(u, ensure_ascii=False).encode())
            if n > PARTI_BOY:
                continue
            if L and (len(L) >= PARTI or boy + n > PARTI_BOY):
                yield L
                L, boy = [], 0
            L.append(u)
            boy += n
        if L:
            yield L

    def _coz(s, y, ad):
        if y.stat().st_size > EN_BOY:
            raise ValueError('boy')
        b = y.read_bytes()
        if b[:4] != BAS or len(b) < 32:
            raise ValueError('biçim')
        z = zlib.decompressobj()
        v = z.decompress(s._sifre(s.ham, s.kasa).decrypt(b[4:16], b[16:], s._ek(ad)), EN_BOY)
        if z.unconsumed_tail:
            raise ValueError('boy')
        o = json.loads(v)
        if o['surum'] != SURUM:
            raise ValueError('sürüm')
        return [_temiz(u) for u in o['notlar']]

    def _al(s, kok):
        with s.d.k:
            islenen = {r['ad'] for r in s.d.db.execute('select ad from esit').fetchall()}
        yeni, gorulen = [], set()
        for k in kok.iterdir():
            if k.is_dir() and CIHAZ.fullmatch(k.name):
                for y in k.iterdir():
                    if DOSYA.fullmatch(y.name):
                        ad = f'{k.name}/{y.stem}'
                        gorulen.add(ad)
                        if f'{s.kasa}/{ad}' not in islenen:
                            yeni.append((y.name, ad, y))
        degisen = 0
        for _, ad, y in sorted(yeni):
            try:
                L = s._coz(y, ad)
            except (InvalidTag, ValueError, KeyError, TypeError, zlib.error, OSError):     # yarım inmiş ya da bozulmuş: atlanır, sonra yeniden denenir
                s.bozuk.setdefault(ad, time.time())
                continue
            benim = ad.split('/')[0] in s.d.kimlikler
            if ad.split('/')[0] == s.d.cihaz:
                s.d.yeni_cihaz()                        # yazdığımızı hatırlamıyoruz: veri eski bir yedekten dönmüş
            for u in L:
                if benim:
                    s.d.ayir(u)
                degisen += s.d.birles(u)
                if s.bitti:
                    return
            with s.d.k:
                s.d.db.execute('insert or ignore into esit values(?)', (f'{s.kasa}/{ad}',))
            s.bozuk.pop(ad, None)
        for ad in set(s.bozuk) - gorulen:
            s.bozuk.pop(ad)
        if degisen:
            s.d._haber(tur='esit', sayi=degisen)

    def _ver(s, kok):
        with s.d.k:
            no = {r['id']: r['no'] for r in s.d.db.execute('select id, no from sira order by no').fetchall()}
        for L in s._paketle(no):
            if s.bitti:
                return
            s._yaz(kok, L)
            with s.d._t():                              # sıraya alındıktan sonra yeniden değişen not sırada kalır, bir daha gider
                s.d.db.executemany('delete from sira where id=? and no=?', [(u['id'], no[u['id']]) for u in L])
                eski = set(json.loads(s.d.bilgi('esit_haric') or '[]'))
                if eski.intersection(u['id'] for u in L):
                    s.d.bilgi('esit_haric', json.dumps(sorted(eski.difference(u['id'] for u in L))))

    def _topla(s, kok, simdi=None):
        """Dosyalar birikince hepsi yeni bir tam kopyada toplanır. Eskiler ancak bir gün sonra, tam kopya buluta çıkmışken silinir."""
        simdi, ben = simdi or time.time(), kok / s.d.cihaz
        var = {y.stem for y in ben.iterdir() if DOSYA.fullmatch(y.name)} if ben.is_dir() else set()
        bek = json.loads(s.d.bilgi('esit_sil') or 'null')
        if bek and bek['cihaz'] == s.d.cihaz:
            if simdi - bek['an'] > SILME:
                try:
                    saglam = all(s._coz(ben / f'{ad}.mis', f'{s.d.cihaz}/{ad}') for ad in bek['yeni'])
                except (InvalidTag, ValueError, KeyError, TypeError, zlib.error, OSError):
                    saglam = False
                if saglam:
                    for ad in bek['eski']:
                        (ben / f'{ad}.mis').unlink(missing_ok=True)
                s.d.bilgi('esit_sil', '')               # tam kopya okunamıyorsa eskiler durur, sonra yeniden toplanır
        elif len(var) > TOPLA:
            with s.d.k:
                eski = set(json.loads(s.d.bilgi('esit_haric') or '[]'))
                idler = [r['id'] for r in s.d.db.execute('select id from nt where dis=0') if r['id'] not in eski]
            paketler = list(s._paketle(idler))
            if sum(map(len, paketler)) < len(idler):    # sığmayan not var: onun eski hâli silinmesin
                return
            yeni = [s._yaz(kok, L).split('/')[1] for L in paketler]
            s.d.bilgi('esit_sil', json.dumps(dict(cihaz=s.d.cihaz, an=simdi, yeni=yeni, eski=sorted(var))))

    # ---- arka plan

    def basla(s):
        s.d.dinleyen.append(s._degisti)
        s.ip = threading.Thread(target=s._don, daemon=True, name='esit')
        s.ip.start()

    def _degisti(s, o):
        if o.get('tur') != 'esit':
            s.uyan.set()

    def _don(s):
        while not s.bitti:
            try:
                s.tur()
            except Exception as e:                      # not içeriği yazılmaz, yalnız hatanın türü
                import sys
                print(f'{datetime.now():%Y-%m-%d %H:%M:%S} eşitleme: {type(e).__name__}', file=sys.stderr)
            if s.uyan.wait(s.bekle):
                s.uyan.clear()
                if not s.bitti:
                    time.sleep(1.5)                     # art arda gelen değişiklikler tek dosyada toplansın

    def dur(s):
        s.bitti = True
        s.uyan.set()
        if s.ip:
            s.ip.join(5)

    def yazi(s):
        """Ayarlarda görünen durum."""
        n = s.bekleyen()
        return {'kapalı': 'Kapalı', 'yok': 'Klasöre ulaşılamıyor' + (f', {n} not sırada' if n else ''), 'anahtar': 'Anahtar bu klasörün değil', 'kasa': 'Kasa dosyası okunamıyor',
                'bozuk': f'{len(s.bozuk)} dosya okunamıyor'}.get(s.hal) or (f'{n} not sırada' if n else f'{datetime.fromtimestamp(s.son):%H.%M} itibarıyla tamam' if s.son else 'Başlıyor')
