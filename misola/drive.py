"""Google Drive uygulama alanı ve masaüstü oturumu."""
import base64, hashlib, http.client, http.server, json, os, queue, random, secrets, ssl, sys, threading, time, webbrowser
from email.utils import parsedate_to_datetime
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from . import ayar
from .sistem import ac, koru
from .yer import Bekle, Dolu, Dosya, Giris, YanitKayip


def _istemci():
    """Google Cloud'daki masaüstü istemcisi. Paketlenirken ortamdan alınıp programın yanına yazılır; ikisi de yoksa Drive seçeneği görünmez."""
    if not ayar.KURULU:
        return os.environ.get('MISOLA_GOOGLE_KIMLIK', ''), os.environ.get('MISOLA_GOOGLE_SIR', '')
    try:
        o = json.loads((ayar.KOK / 'google.json').read_text('utf-8'))
        return o['kimlik'], o['sir']
    except (OSError, ValueError, KeyError, TypeError):
        return '', ''


KIMLIK, SIR = _istemci()
KAPSAM = 'https://www.googleapis.com/auth/drive.appdata'
API = 'https://www.googleapis.com'
DOSYA = API + '/drive/v3/files'
OAUTH = 'https://oauth2.googleapis.com'
ALAN = 'id,name,size,md5Checksum,createdTime'


def hazir():
    return bool(KIMLIK)


def istek(yontem, url, basliklar, govde, en=8 << 20):
    u = urlsplit(url)
    if u.scheme != 'https' or u.netloc not in ('www.googleapis.com', 'oauth2.googleapis.com'):
        raise OSError('Geçersiz adres.')
    sonuc = queue.Queue(1)
    son = time.monotonic() + 20

    def al():
        try:
            c = http.client.HTTPSConnection(u.netloc, timeout=20, context=ssl.create_default_context())
            try:
                c.connect()
                if time.monotonic() >= son:
                    return
                c.request(yontem, u.path + ('?' + u.query if u.query else ''), govde, basliklar)
                with c.getresponse() as r:
                    b = r.read((en if 200 <= r.status < 300 else 65536) + 1)
                    if r.length and len(b) <= en:
                        raise OSError
                    sonuc.put((r.status, dict(r.getheaders()), b))
            finally:
                c.close()
        except Exception:
            sonuc.put(None)

    # Soket zaman aşımı tek okumaya uygulanır. DNS ve yavaş akan yanıt da süreye dahildir.
    threading.Thread(target=al, daemon=True).start()
    try:
        v = sonuc.get(timeout=max(0, son - time.monotonic()))
    except queue.Empty:
        v = None
    if v is None:
        raise OSError('Bağlantı kurulamadı.')
    return v


def _json(b):
    try:
        o = json.loads(b)
        if isinstance(o, dict):
            return o
    except (ValueError, RecursionError):
        pass
    raise OSError('Yanıt okunamadı.')


def _dosya(o):
    try:
        d = Dosya(o['id'], o['name'], int(o['size']), o['createdTime'])
        if d.boy >= 0 and all(isinstance(x, str) and x for x in (d.ad, d.kimlik, d.an)):
            return d
    except (KeyError, TypeError, ValueError, OverflowError):
        pass
    raise OSError('Dosya bilgisi eksik.')


def _tarayici(iptal, acici):
    durum, dogrula = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    ozet = base64.urlsafe_b64encode(hashlib.sha256(dogrula.encode()).digest()).decode().rstrip('=')
    son = time.monotonic() + 300

    class Donus(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass

        def do_GET(s):
            u = urlsplit(s.path)
            q = parse_qs(u.query)
            if u.path == '/' and len(q.get('state', [])) == 1 and secrets.compare_digest(q['state'][0].encode(), durum.encode()):
                if 'error' not in q and len(q.get('code', [])) == 1:
                    s.server.kod = q['code'][0]
                s.server.bitti = True
            b = "<!doctype html><meta charset=utf-8><p>Misola'ya dönebilirsin.</p>".encode()
            s.send_response(200 if s.server.kod else 400)
            s.send_header('Content-Type', 'text/html; charset=utf-8')
            s.send_header('Cache-Control', 'no-store')
            s.send_header('Content-Security-Policy', "default-src 'none'")
            s.send_header('Content-Length', str(len(b)))
            s.end_headers()
            s.wfile.write(b)

    class Sunucu(http.server.HTTPServer):
        kod, bitti = None, False

        def handle_error(s, *a): pass

        def get_request(s):
            c, adres = super().get_request()
            c.settimeout(1)
            return c, adres

    with Sunucu(('127.0.0.1', 0), Donus) as h:
        don = f'http://127.0.0.1:{h.server_port}/'
        q = dict(client_id=KIMLIK, redirect_uri=don, response_type='code', scope=KAPSAM, state=durum,
                 code_challenge=ozet, code_challenge_method='S256', access_type='offline', prompt='select_account consent')
        url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(q)
        bitti = threading.Event()

        def dinle():
            try:
                h.timeout = .1
                while not (bitti.is_set() or h.bitti or iptal.is_set()) and time.monotonic() < son:
                    h.handle_request()
            except (ValueError, OSError):
                pass
            finally:
                bitti.set()

        def goster():
            try:
                if acici(url) is not False:
                    return
            except Exception:
                pass
            bitti.set()

        threading.Thread(target=dinle, daemon=True).start()
        threading.Thread(target=goster, daemon=True).start()
        while not bitti.wait(.1):
            if iptal.is_set() or time.monotonic() >= son:
                bitti.set()
                raise Giris
        if not h.kod or iptal.is_set() or time.monotonic() >= son:
            raise Giris
        return dict(grant_type='authorization_code', code=h.kod, redirect_uri=don, code_verifier=dogrula)


class DriveYeri:
    hazir = staticmethod(hazir)

    def __init__(s, ayarlar, istek=None):
        s.dosya = Path(getattr(ayarlar, 'veri', ayarlar)) / 'drive.anahtar'
        s.istek = istek
        s.erisim, s.son, s.gecikme = '', 0, 2
        s.iptal = threading.Event()
        s.nesil, s.son_hata = 0, None
        s.kilit = threading.Lock()

    def _iste(s, yontem, url, baslik, govde, en=8 << 20):
        try:
            if s.istek:
                durum, h, b = s.istek(yontem, url, baslik, govde)
            else:
                durum, h, b = istek(yontem, url, baslik, govde, en)
        except Exception:
            raise YanitKayip('Drive’a ulaşılamadı.') from None
        if 200 <= durum < 300 and len(b) > en:
            raise ValueError('boy')
        if durum == 403:
            try:
                neden = _json(b)['error']['errors'][0]['reason']
            except (KeyError, IndexError, TypeError, OSError):
                neden = ''
            if neden == 'storageQuotaExceeded':
                raise Dolu
            if neden not in ('rateLimitExceeded', 'userRateLimitExceeded'):
                raise Giris
        if durum in (403, 429) or 500 <= durum < 600:
            t = next((v for k, v in h.items() if k.lower() == 'retry-after'), '')
            try:
                sn = int(t)
            except (ValueError, TypeError):
                try:
                    sn = parsedate_to_datetime(t).timestamp() - time.time()
                except (ValueError, TypeError, OverflowError):
                    sn = s.gecikme + random.random()
            s.son_hata = yontem, url
            s.gecikme = min(300, 2 * s.gecikme)
            raise Bekle(max(1, min(300, sn)))
        return durum, b

    def _form(s, yol, o):
        return s._iste('POST', OAUTH + yol, {'Content-Type': 'application/x-www-form-urlencoded'}, urlencode(o).encode())

    def _belirtec(s, q, n):
        q['client_id'] = KIMLIK
        if SIR:
            q['client_secret'] = SIR
        durum, b = s._form('/token', q)
        if durum in (400, 401):
            raise Giris
        if durum != 200:
            raise OSError('Oturum açılamadı.')
        if s.son_hata == ('POST', OAUTH + '/token'):
            s.gecikme, s.son_hata = 2, None
        o = _json(b)
        a, r, sure = o.get('access_token'), o.get('refresh_token'), o.get('expires_in', 3600)
        if not isinstance(a, str) or not a or type(sure) is not int or o.get('scope', KAPSAM) != KAPSAM:
            raise Giris
        with s.kilit:
            if n != s.nesil or s.iptal.is_set():
                raise Giris
            yeni = q['grant_type'] == 'authorization_code'
            if yeni or r:
                if not isinstance(r, str) or not r:
                    raise Giris
                ayar.yaz(s.dosya, koru(r.encode()))
            if yeni:
                s.nesil += 1                            # eski oturumla süren iş yeni hesaba yazmasın
                s.iptal = threading.Event()             # pencerenin sonraki vazgeçişi açılan oturumu kesmesin
            s.erisim, s.son = a, time.monotonic() + sure - 60

    def giris(s, iptal=None, acici=None):
        if not hazir():
            raise Giris
        olay = iptal or threading.Event()
        with s.kilit:
            if olay.is_set():                           # geç kalan eski deneme yenisine dokunmaz
                raise Giris
            s.iptal.set()
            s.iptal = olay
            s.nesil += 1
            n = s.nesil
            s.erisim = ''
        s._belirtec(_tarayici(olay, acici or webbrowser.open), n)

    def oturum(s):
        """Bugünkü girişe bağlı Drive: arada başka hesaba girilirse süren iş ona yazmaz, Giris ile durur."""
        return SimpleNamespace(**{a: partial(getattr(s, a), n=s.nesil) for a in ('liste', 'oku', 'yaz', 'sil')})

    def _oku(s):
        try:
            return ac(s.dosya.read_bytes()).decode()
        except (OSError, ValueError):
            raise Giris from None

    def cik(s):
        """Yalnız bu bilgisayardaki belirteci siler. İzin geri çekilseydi Google onu bütün cihazlardan kaldırır, öteki cihazların eşitlemesi de dururdu."""
        with s.kilit:
            s.iptal.set()
            s.nesil += 1
            s.erisim = ''
            s.dosya.unlink(missing_ok=True)

    def _api(s, yontem, url, govde=None, tur=None, en=8 << 20, n=None):
        n = s.nesil if n is None else n
        for kez in range(2):
            if not hazir() or n != s.nesil or s.iptal.is_set():
                raise Giris
            if kez or not s.erisim or time.monotonic() >= s.son:
                s._belirtec(dict(grant_type='refresh_token', refresh_token=s._oku()), n)
            with s.kilit:
                if n != s.nesil or s.iptal.is_set():
                    raise Giris
                h = {'Authorization': 'Bearer ' + s.erisim}
            if tur:
                h['Content-Type'] = tur
            durum, b = s._iste(yontem, url, h, govde, en)
            if n != s.nesil:
                raise Giris
            if durum != 401:
                break
        if durum == 401:
            s.erisim = ''
            raise Giris
        if not (200 <= durum < 300 or yontem == 'DELETE' and durum == 404):
            raise OSError('Drive işlemi yapılamadı.')
        if s.son_hata == (yontem, url):
            s.gecikme, s.son_hata = 2, None
        return b

    def liste(s, n=None):
        q = dict(spaces='appDataFolder', pageSize=1000, fields=f'nextPageToken,files({ALAN})')
        L, gorulen = [], set()
        while True:
            o = _json(s._api('GET', DOSYA + '?' + urlencode(q), n=n))
            if not isinstance(o.get('files'), list) or o.get('incompleteSearch'):
                raise OSError('Liste eksik.')
            L.extend(_dosya(f) for f in o['files'])
            if 'nextPageToken' not in o:
                return L
            t = o['nextPageToken']
            if not isinstance(t, str) or not t or t in gorulen:
                raise OSError('Sayfa eksik.')
            gorulen.add(t)
            q['pageToken'] = t

    def oku(s, d, en, n=None):
        if d.boy > en:
            raise ValueError('boy')
        return s._api('GET', DOSYA + '/' + quote(d.kimlik, safe='') + '?alt=media', en=en, n=n)

    def yaz(s, ad, b, n=None):
        sinir = secrets.token_hex(24)
        bilgi = json.dumps(dict(name=ad, parents=['appDataFolder'])).encode()
        c = b'--' + sinir.encode()
        govde = (c + b'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + bilgi + b'\r\n' +
                 c + b'\r\nContent-Type: application/octet-stream\r\n\r\n' + b + b'\r\n' + c + b'--\r\n')
        if len(govde) > 5_000_000:
            raise ValueError('boy')
        url = API + '/upload/drive/v3/files?uploadType=multipart&fields=' + ALAN
        o = _json(s._api('POST', url, govde, 'multipart/related; boundary=' + sinir, n=n))
        d = _dosya(o)
        if d.ad != ad or d.boy != len(b) or o.get('md5Checksum') != hashlib.md5(b, usedforsecurity=False).hexdigest():
            raise OSError('Yükleme doğrulanamadı.')
        return d

    def sil(s, d, n=None):
        s._api('DELETE', DOSYA + '/' + quote(d.kimlik, safe=''), n=n)
