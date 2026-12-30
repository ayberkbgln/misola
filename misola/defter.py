"""Notlar. Asıl olan klasördeki düz Markdown dosyalarıdır: her not bir dosya, her konu bir klasör.
SQLite yalnız dizindir; silinirse dosyalardan yeniden kurulur. Obsidian'da yapılan değişiklik `tara` ile görülür.

Eşitleme için her notun iki ayrı yazmacı var: 'metin' (yazı) ve 'yer' (konu, silinmişlik). İkisi ayrı ayrı sürümlenir,
böylece bir cihazda konu, ötekinde yazı değişirse ikisi de korunur."""
import hashlib, json, os, re, shutil, sqlite3, threading, time, unicodedata, uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from . import sistem
from .ayar import yaz

KUTU = 'Gelen Kutusu'
SILINDI = 'Silindi'                                    # geri alma süresi dolan notun yazısı yerine durur
NEDEN = "case when neden like '%\"tur\": \"anlasilmadi\"%' then neden end"      # konusu değişen notta neden o konuda olduğu silinir, neden anlaşılmadığı kalır
ANLAMADIM = 'Anlayamadım, sesi dinle'
SESTE = ('Yazıya çeviremedim, sesi dinle', ANLAMADIM)     # yazısı olmayan notlar: konu bulmada sayılmaz, sesleri silinmez. İlki 0.1.3'ten kalma
RENKLER = ['#7CE0B8', '#8FB8FF', '#FF9E8A', '#E8D27A', '#C9A9FF', '#7FD0E0', '#F2A7C6', '#B7D97F']
YASAK = {'con', 'prn', 'aux', 'nul', *(f'{a}{i}' for a in ('com', 'lpt') for i in range(1, 10))}
ON = re.compile(r'\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', re.S)
KIMLIK = re.compile(r'^misola:[ \t]*([0-9a-f]{16,32})[ \t]*$', re.M)
TARIH = re.compile(r'^tarih:[ \t]*(\S+)[ \t]*$', re.M)


class Degismis(Exception):
    """Not, ekranda açıkken başka yerden değişti."""


def kat(t):
    """Arama ve karşılaştırma için sade biçim: küçük harf, aksansız."""
    t = unicodedata.normalize('NFKD', t.lower().replace('ı', 'i').replace('ß', 'ss'))
    return ''.join(c for c in t if not unicodedata.combining(c))


def temiz_ad(t, en=60):
    """Dosya ve klasör adı olabilecek biçim."""
    t = re.sub(r'\s+', ' ', re.sub(r'[<>:"/\\|?*#^\[\]\x00-\x1f]', ' ', unicodedata.normalize('NFC', t))).strip(' .')
    t = t[:en].strip(' .')
    return t + '_' if t.split('.')[0].lower() in YASAK else t


def ozet(t):
    return hashlib.sha256(t.encode('utf-8')).hexdigest()[:24]


def birlesik(a, b):
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in {*a, *b}}


def kapsar(a, b):
    """a sürümü b'yi görmüş mü?"""
    return all(a.get(k, 0) >= v for k, v in b.items())


def _yazi(u):
    """Bir hâldeki yazı. yv: yazıyı canlı taşıyan hâllerin yer sürümü; silinmiş hâldeki yazıda boştur."""
    return dict(metin=u['metin'], mv=u['mv'], mz=u['mz'], mc=u['mc'], yv={} if u['sil'] else u['yv'])


def _sira(*V):
    return json.dumps([sorted(v.items()) for v in V], ensure_ascii=False, separators=(',', ':'))


def _birik(L):
    """Yan yana duran yazılar: başkasının eski hâli olan düşer, kazanan başta durur. Geliş sırası sonucu değiştirmez."""
    son = []
    for a in L:
        if any(kapsar(b['mv'], a['mv']) and not kapsar(a['mv'], b['mv']) for b in L):
            continue
        for i, b in enumerate(son):
            if b['metin'] == a['metin'] and kapsar(a['mv'], b['mv']) and kapsar(b['mv'], a['mv']):
                son[i] = dict(max(a, b, key=lambda x: (x['mz'], x['mc'])), yv=birlesik(a['yv'], b['yv']))
                break
        else:
            son.append(a)
    return sorted(son, key=lambda a: (a['mz'], a['mc'], ozet(a['metin']), _sira(a['mv'])), reverse=True)


def _olu(a, K):
    """Bu yazı silinmiş ve silmeyi gören biri geri almamış."""
    return any(kapsar(m, a['mv']) and not kapsar(a['yv'], v) for m, v in K)


def _silme(K, L):
    """Bilinen silmeler: (hangi yazı sürümüne kadar, hangi yer sürümünde). İki bakımdan da başkasının içinde kalan düşer; sildiği her şeyin
    yerini yaşayan bir yazı almışsa artık bir şey söylemez, o da düşer."""
    K = [k for i, k in enumerate(K) if k not in K[:i]]
    K = [a for a in K if not any(a != b and kapsar(b[0], a[0]) and kapsar(b[1], a[1]) for b in K)]
    return sorted((k for k in K if not any(kapsar(a['mv'], k[0]) and not _olu(a, [k]) for a in L)), key=lambda k: _sira(*k))


def _kopya_kimligi(u):
    return hashlib.sha256(f"{u['id']}|{u['metin']}".encode()).hexdigest()[:20]


def makine(veri):
    """Bu bilgisayar ve bu veri klasörü. Veri başka bilgisayara kopyalanırsa değişir."""
    return ozet(f'{sistem.makine_no()}|{Path(veri).resolve()}'.casefold())


SEMA = '''
create table if not exists nt(
  id text primary key, yol text, konu text not null, metin text not null, tarih text not null,
  mv text not null, mz integer not null, mc text not null,
  yv text not null, yz integer not null, yc text not null, sil integer not null default 0, sg text not null default '{}',
  oz text, mt integer, boy integer, dis integer not null default 0,
  dalga text, sure real, neden text, oner text, kaynak text, cakisma text, kusku text);
create index if not exists nt_yol on nt(yol);
create index if not exists nt_konu on nt(konu, tarih);
create table if not exists konu(anahtar text primary key, ad text not null, renk text not null, acilis real not null);
create table if not exists sira(id text primary key, no integer not null);
create table if not exists gecmis(no integer primary key autoincrement, an real not null, tur text not null, veri text not null);
create table if not exists bilgi(a text primary key, b text);
create table if not exists dal(id text primary key, veri text);
create virtual table if not exists ara using fts5(id unindexed, k, tokenize='unicode61');
'''


class Defter:
    def __init__(s, kok, veri, cihaz, saat=time.time):
        s.kok, s.veri, s.cihaz, s.saat = Path(kok), Path(veri), cihaz, saat
        s.veri.mkdir(parents=True, exist_ok=True)
        s.k, s.dinleyen, s.yok = threading.RLock(), [], {}
        s.eksik, s.kapali = True, False                 # son taramada: okunamayan yeni dosya vardı, girilemeyen yer vardı
        s.db = sqlite3.connect(s.veri / 'misola.db', check_same_thread=False, isolation_level=None)
        s.db.row_factory = sqlite3.Row
        s.db.executescript('pragma journal_mode=wal; pragma synchronous=full; pragma secure_delete=on;' + SEMA)
        if 'kusku' not in [r['name'] for r in s.db.execute('pragma table_info(nt)')]:      # 0.1.3 ve öncesinin dizini
            s.db.execute('alter table nt add column kusku text')
        s.surum = 0
        try:
            if not s.kok.is_dir():
                if s.db.execute('select 1 from nt where sil=0 and yol is not null').fetchone():
                    s.bilgi('kok_gitti', '1')           # klasör yeniden açılmadan önce yazılır: o an kapanılsa da notlar silinmiş sanılmasın
                s.kok.mkdir(parents=True, exist_ok=True)
        except OSError:
            s.db.close()
            raise
        s.cihaz = s.bilgi('cihaz') or s.bilgi('cihaz', f'{cihaz}-{uuid.uuid4().hex[:6]}')      # dizin yeniden kurulursa yeni kimlik: eski sürüm sayıları yeni yazıyı ezmesin
        s.kimlikler = json.loads(s.bilgi('kimlikler') or 'null') or [s.cihaz]
        s.kayip = json.loads(s.bilgi('kayip') or '[]')  # karar bekleyen toplu kaybolma; kapanıp açılınca unutulmaz
        m = makine(s.veri)
        if s.bilgi('makine') not in (None, m):
            s.yeni_cihaz()                              # veri kopyalanmış: iki bilgisayar aynı kimlikle yazmasın
        s.bilgi('makine', m)
        s.bilgi('kimlikler', json.dumps(s.kimlikler))
        s._adi_toparla()
        s._klasor_belli()

    def kapat(s):
        with s.k:
            s.db.close()

    # ---- ortak

    @contextmanager
    def _t(s):
        """Ya hepsi ya hiçbiri. Dosya, işlem bitmeden yazılır: arada kesilirse `tara` dosyadaki yeni hâli bulur, yazı kaybolmaz."""
        with s.k:
            ilk = not s.db.in_transaction
            if ilk:
                s.db.execute('begin immediate')
            try:
                yield
                if ilk:
                    s.db.execute('commit')
            except BaseException:
                if ilk and s.db.in_transaction:
                    s.db.execute('rollback')
                raise

    def _klasor_belli(s):
        """Not klasörü değiştiyse eski yerdeki dosyalar 'silinmiş' sayılmasın."""
        eski = s.bilgi('kok')
        if eski and Path(eski) != s.kok:
            s.db.execute('delete from nt where dis=1')
            s.db.execute('update nt set yol=null, oz=null where sil=0')
            orada = {}                                  # bu klasör eskiden kullanıldıysa notların dosyaları zaten burada
            for y in s.kok.rglob('*.md'):
                ic = s._oku(y)
                i = s._coz(ic)[0] if ic else None
                if i and not any(p.startswith('.') for p in y.relative_to(s.kok).parts):
                    orada.setdefault(i, (y, ic))
            eskiler = {(v['id'], v['eski']) for v in (json.loads(r['veri']) for r in s.db.execute("select veri from gecmis where tur='metin'").fetchall())}
            for r in s.db.execute('select * from nt where sil=0').fetchall():
                if r['id'] in orada:
                    y, ic = orada[r['id']]
                    s._damga(r['id'], y, ic)
                    m = s._coz(ic)[2]
                    if m != r['metin'] and (r['id'], m) not in eskiler:
                        s._ayrik(r, ic)
                s._dosyaya(r['id'])
        s.bilgi('kok', str(s.kok))

    def bilgi(s, a, b=None):
        with s.k:
            if b is not None:
                s.db.execute('insert into bilgi values(?,?) on conflict(a) do update set b=excluded.b', (a, b))
                return b
            r = s.db.execute('select b from bilgi where a=?', (a,)).fetchone()
            return r['b'] if r else None

    def _an(s):
        """Hep ilerleyen zaman (ms). Başka cihazın saati ileride olsa bile yerel değişiklik ondan sonra sayılır."""
        a = max(int(s.saat() * 1000), int(s.bilgi('an') or 0) + 1)
        s.bilgi('an', str(a))
        return a

    def _gordum(s, z):
        if z > int(s.bilgi('an') or 0):
            s.bilgi('an', str(z))

    def _haber(s, **o):
        s.surum += 1
        for f in list(s.dinleyen):
            f(o)

    def _sirala(s, i):
        no = int(s.bilgi('sira') or 0) + 1
        s.bilgi('sira', str(no))
        s.db.execute('insert into sira values(?,?) on conflict(id) do update set no=excluded.no', (i, no))

    def _r(s, i):
        r = s.db.execute('select * from nt where id=?', (i,)).fetchone()
        if not r:
            raise KeyError(i)
        return r

    def _bas(s, i, yazmac):
        """Yerel değişiklik: yazmacın sürümünü artırır ve eşitleme sırasına koyar."""
        r, a = s._r(i), s._an()
        v = json.loads(r['mv' if yazmac == 'metin' else 'yv'])
        v[s.cihaz] = v.get(s.cihaz, 0) + 1
        s.db.execute(f"update nt set {'mv=?, mz=?, mc=?' if yazmac == 'metin' else 'yv=?, yz=?, yc=?'} where id=?", (json.dumps(v), a, s.cihaz, i))
        s._dal_kes(i, yazmac)
        if not r['dis']:
            s._sirala(i)

    def _dal_kes(s, i, yazmac):
        """Burada yazılan yazı bildiğimiz bütün yazıların, yapılan taşıma da bildiğimiz silmelerin yerini alır."""
        r = s.db.execute('select veri from dal where id=?', (i,)).fetchone()
        if r:
            x = json.loads(r['veri'])
            if yazmac == 'metin':
                x.update(L=None, K=[])
            else:
                x['ys'], u = 0, s._r(i)
                x['L'] = x['L'] and [dict(a, yv=birlesik(a['yv'], json.loads(u['yv']))) if a['metin'] == u['metin'] else a for a in x['L']]
            if x['L'] is None and not x['ys']:
                s.db.execute('delete from dal where id=?', (i,))
            else:
                s.db.execute('update dal set veri=? where id=?', (json.dumps(x, ensure_ascii=False), i))

    def _dizin(s, i):
        s.db.execute('delete from ara where id=?', (i,))
        r = s._r(i)
        if not r['sil']:
            s.db.execute('insert into ara values(?,?)', (i, kat(r['metin'] + ' ' + r['konu'])))

    def _islem(s, tur, **veri):
        return s.db.execute('insert into gecmis(an, tur, veri) values(?,?,?)', (s.saat(), tur, json.dumps(veri, ensure_ascii=False))).lastrowid

    # ---- konu

    def konu_adi(s, ad, ac=True, renk=None):
        """Aynı konunun 'bahçe' ve 'Bahçe' diye iki kez açılmasını önler."""
        ad = temiz_ad(ad) or KUTU
        with s.k:
            a = kat(ad)
            if a == kat(KUTU):
                return KUTU
            r = s.db.execute('select ad from konu where anahtar=?', (a,)).fetchone()
            if r:
                return r['ad']
            if ac:
                say = {r['renk']: r['n'] for r in s.db.execute('select renk, count(*) n from konu group by renk')}
                s.db.execute('insert into konu values(?,?,?,?)', (a, ad, renk or min(RENKLER, key=lambda c: (say.get(c, 0), RENKLER.index(c))), s.saat()))
            return ad

    def konu_ac(s, ad):
        """Kullanıcının açtığı, henüz boş konu."""
        with s._t():
            ad = s.konu_adi(ad)
            (s.kok / ad).mkdir(exist_ok=True)
        s._haber(tur='konu')
        return ad

    def renk(s, ad):
        r = s.db.execute('select renk from konu where anahtar=?', (kat(ad),)).fetchone()
        return r['renk'] if r else '#A9C8FF'

    def konular(s, bugun=None):
        bugun = bugun or datetime.fromtimestamp(s.saat()).strftime('%Y-%m-%d')
        with s.k:
            o = []
            for r in s.db.execute('''select konu, count(*) n, sum(substr(tarih,1,10)=?) b, max(tarih) t from nt where sil=0 group by konu''', (bugun,)).fetchall():
                son = s.db.execute('select metin, dalga from nt where sil=0 and konu=? order by tarih desc limit 1', (r['konu'],)).fetchone()
                o.append(dict(ad=r['konu'], sayi=r['n'], bugun=r['b'], tarih=r['t'], son=son['metin'][:160], dalga=json.loads(son['dalga'] or 'null'), renk=s.renk(r['konu'])))
            var = {k['ad'] for k in o}
            o += [dict(ad=r['ad'], sayi=0, bugun=0, tarih='', son='', dalga=None, renk=r['renk']) for r in s.db.execute('select * from konu').fetchall() if r['ad'] not in var and (s.kok / r['ad']).is_dir()]
            return sorted(o, key=lambda k: (k['ad'] == KUTU, k['tarih'] == '', [-ord(c) for c in k['tarih']]))

    # ---- dosya

    def _govde(s, r, eski=''):
        """Dosyanın yeni içeriği. Kullanıcının üst bilgiye kendi eklediği satırlar olduğu gibi kalır."""
        m = ON.match(eski)
        ust = m.group(1) if m and KIMLIK.search(m.group(1)) else f"misola: {r['id']}\ntarih: {r['tarih']}" + (f"\nçakışma: {r['cakisma']}" if r['cakisma'] else '')
        return f"---\n{ust}\n---\n\n{r['metin']}\n"

    def _yeni_yol(s, r):
        t = datetime.fromisoformat(r['tarih'])
        ad = temiz_ad(f"{t:%Y-%m-%d %H.%M} " + ' '.join(re.sub(r'[*_`>#\[\]()]', '', r['metin']).split()[:7]), 80) or r['id']
        d = s.kok / r['konu']
        for n in range(1, 1000):
            y = d / f"{ad}{f' {n}' if n > 1 else ''}.md"
            if not y.exists():
                return y
        return d / f"{r['id']}.md"

    def _damga(s, i, y, icerik):
        st = y.stat()
        s.db.execute('update nt set yol=?, oz=?, mt=?, boy=? where id=?', (y.relative_to(s.kok).as_posix(), ozet(icerik), st.st_mtime_ns, st.st_size, i))

    def _oku(s, y):
        for _ in range(4):
            try:
                return y.read_bytes().decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')      # satır sonu farkı değişiklik sayılmaz
            except UnicodeDecodeError:
                return None
            except FileNotFoundError:
                return None
            except OSError:                             # başka program o an yazıyor
                time.sleep(.05)
        return None

    def _coz(s, icerik):
        """Dosyadan (kimlik, tarih, metin)."""
        m = ON.match(icerik)
        ust, metin = (m.group(1), icerik[m.end():]) if m else ('', icerik.lstrip('\ufeff'))
        i, t = KIMLIK.search(ust), TARIH.search(ust)
        try:
            t = datetime.fromisoformat(t.group(1)).isoformat() if t else None
        except ValueError:
            t = None
        return i.group(1) if i else None, t, metin.replace('\r\n', '\n').strip()

    def _serbest(s, idler):
        """Dosyalardan biri başka programda açıksa hiçbirine dokunmadan vazgeçilir: yarısı taşınmış bir işlem kalmasın."""
        for i in idler:
            r = s.db.execute('select yol from nt where id=? and dis=0', (i,)).fetchone()
            y = s.kok / r['yol'] if r and r['yol'] else None
            if y and y.exists():
                os.rename(y, y)                         # adı değişmez; açık dosyada Windows burada hata verir

    def _dosyaya(s, i):
        """Dizindeki hâli dosyaya geçirir: yazar, taşır ya da çöpe koyar."""
        r = s._r(i)
        y = s.kok / r['yol'] if r['yol'] else None
        cop = s.veri / 'cop' / f'{i}.md'
        if not s.kok.is_dir():
            s.bilgi('kok_gitti', '1')                   # yazınca klasör yeniden açılır, ötekiler silinmiş sanılmasın
        if r['sil']:
            if y and y.exists():
                cop.parent.mkdir(exist_ok=True)
                os.utime(y, None)
                shutil.move(str(y), str(cop))
                son = s._oku(cop)
                if son is None:                         # içi görülemedi: geri alınırken üstüne yazılmasın
                    s._yedek(cop, f'Okunamayan yedek {i}')
                elif r['oz'] and ozet(son) != r['oz']:
                    s._ayrik(r, son)                    # silinirken dışarıda yazılmış
                s._bos_klasor(y.parent)
            s.db.execute('update nt set yol=null, oz=null where id=?', (i,))
            return
        eski = s._oku(y) if y and y.exists() else None
        if eski is None and y and y.exists():           # okunamayan dosyanın üstüne yazılmaz, not kendine yeni dosya açar
            y = None
        if eski is not None and r['oz'] and ozet(eski) != r['oz']:
            s._ayrik(r, eski)                           # tam bu sırada dışarıda değişmiş
        if y is None or not y.exists() or y.relative_to(s.kok).parts[0].casefold() != r['konu'].casefold():
            yeni = s._yeni_yol(r) if y is None else s.kok / r['konu'] / y.name
            if y is not None and yeni.exists():
                yeni = s._yeni_yol(r)
        else:
            yeni = y
        geri = y is None and cop.is_file()
        ust = s._oku(cop) if geri else eski
        icerik = s._govde(r, ust or '')
        if eski != icerik or yeni != y:
            if eski is None:
                yaz(yeni, icerik)
            else:
                g = y.with_name(f'.{uuid.uuid4().hex[:8]}.yedek')
                if yeni == y:
                    s._yerine(y, icerik, g)
                else:
                    s._serbest([i])
                    yaz(yeni, icerik)
                    try:
                        os.replace(y, g)
                    except OSError:                     # eskisi başka programda açık: not iki dosya olmasın
                        yeni.unlink(missing_ok=True)
                        s._bos_klasor(yeni.parent)
                        raise
                son = s._oku(g)
                if son is None:
                    s._yedek(g, f'Okunamayan yedek {i}')
                else:
                    if son != eski:
                        s._ayrik(r, son)
                    try:
                        g.unlink()
                    except OSError:                     # tarayıcı tutuyor olabilir: gizli yedek kalsın, not yazılmış sayılsın
                        pass
                if yeni != y:
                    s._bos_klasor(y.parent)
        s._damga(i, yeni, icerik)
        if geri and ust is not None:
            if s._coz(ust)[2] == r['metin']:
                cop.unlink(missing_ok=True)
            else:                                       # geri dönen yazı çöptekinden farklı: o da kaybolmasın
                s._yedek(cop, f'Önceki yazı {i}')

    def _yedek(s, y, ad):
        """Kaybolmaması gereken dosyayı çöpe kaldırır. Çöpe girdiği an adında durur: dosyanın kendi tarihi eskiyse ilk bakım silerdi."""
        k = s.veri / 'cop'
        k.mkdir(exist_ok=True)
        shutil.move(str(y), str(k / f'{ad} {uuid.uuid4().hex[:8]} {int(time.time())}.yedek'))

    def _yerine(s, y, icerik, yedek):
        """Dosyayı tek adımda değiştirir, yerinden çıkan hâli yedekte bırakır."""
        g = y.with_name(f'.{uuid.uuid4().hex[:8]}.tmp')
        yaz(g, icerik)
        if not sistem.degistir(y, g, yedek):
            if y.exists():
                os.replace(y, yedek)
            try:
                os.replace(g, y)
            except OSError:
                if yedek.exists():
                    os.replace(yedek, y)
                raise

    def _ayrik(s, r, icerik):
        """Aynı anda dışarıda yazılmış söz ayrı bir not olur, ezilmez."""
        _, _, m = s._coz(icerik)
        if m and m != r['metin']:
            s._kopya(dict(id=r['id'], tarih=r['tarih'], metin=m, mz=r['mz'], mc=r['mc']), dict(konu=r['konu']))

    def _sahip(s, r, icerik):
        """Bu yoldaki dosya hâlâ o not mu? Kimliği silinmiş ama yazısı duruyorsa evet; yerine başka bir dosya konmuşsa hayır."""
        i, _, m = s._coz(icerik)
        if r['dis'] or i == r['id']:
            return True
        a, b = (set(re.findall(r'\w+', kat(t))) for t in (m, s._r(r['id'])['metin']))
        return i is None and 2 * len(a & b) >= len(b)

    def _birak(s, i):
        """Dosya artık kullanıcının başka bir yazısı: ona dokunmayız, not kendi dosyasını yeniden açar."""
        s.db.execute('update nt set yol=null, oz=null where id=?', (i,))

    def _bos_klasor(s, d):
        """Son notu da giden konunun boş klasörünü bırakmaz."""
        try:
            if d != s.kok and d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass

    def _tazele(s, i):
        """Yazmadan önce: dosya dışarıda değiştiyse önce o değişikliği alır."""
        r = s._r(i)
        y = s.kok / r['yol'] if r['yol'] else None
        if y and y.exists():
            ic = s._oku(y)
            if ic is not None and ozet(ic) != r['oz']:
                s._disaridan(i, y, ic) if s._sahip(r, ic) else s._birak(i)

    def _disaridan(s, i, y, icerik):
        r = s._r(i)
        _, _, metin = s._coz(icerik)
        konu = s._konusu(y)
        if metin != r['metin'] and metin:
            if not r['dis']:
                s._islem('metin', id=i, eski=r['metin'], yeni=ozet(metin))
            s.db.execute('update nt set metin=?, kusku=null where id=?', (metin, i))
            s._bas(i, 'metin')
        if kat(konu) != kat(r['konu']):
            s.db.execute(f'update nt set konu=?, neden={NEDEN}, oner=null where id=?', (konu, i))
            s._bas(i, 'yer')
        s._damga(i, y, icerik)
        s._dizin(i)

    def _konusu(s, y):
        p = y.relative_to(s.kok).parts
        return s.konu_adi(p[0]) if len(p) > 1 else KUTU

    # ---- kullanıcı işlemleri

    def ekle(s, metin, konu=None, tarih=None, kimlik=None, **ek):
        metin = metin.strip()
        if not metin:
            raise ValueError('boş not')
        with s._t():
            i = kimlik or uuid.uuid4().hex[:20]
            konu = s.konu_adi(konu or KUTU)
            t = tarih or datetime.fromtimestamp(s.saat()).astimezone().isoformat(timespec='seconds')
            a = s._an()
            v = json.dumps({s.cihaz: 1})
            s.db.execute('insert into nt(id, konu, metin, tarih, mv, mz, mc, yv, yz, yc, dalga, sure, neden, oner, kaynak, kusku) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                         (i, konu, metin, t, v, a, s.cihaz, v, a, s.cihaz, json.dumps(ek.get('dalga')), ek.get('sure'), json.dumps(ek.get('neden'), ensure_ascii=False), json.dumps(ek.get('oner'), ensure_ascii=False), ek.get('kaynak'), json.dumps(ek['kusku'], ensure_ascii=False) if ek.get('kusku') else None))
            s._sirala(i)
            s._dizin(i)
            s._dosyaya(i)
        s._haber(tur='eklendi', id=i)
        return i

    def duzenle(s, i, metin, onceki=None):
        metin = metin.strip()
        if not metin:
            raise ValueError('boş not')
        with s.k:
            with s._t():                                # dışarıdaki değişiklik, aşağıda vazgeçilse de kaydedilmiş olsun
                s._tazele(i)
            r = s._r(i)
            if r['sil']:
                raise Degismis(i)
            if r['dis']:
                raise PermissionError('Bu dosyayı Misola yazmadı, burada değiştirilmez.')
            if onceki is not None and onceki.strip() != r['metin']:
                raise Degismis(i)
            if metin == r['metin']:
                return None
            with s._t():
                no = s._islem('metin', id=i, eski=r['metin'], yeni=ozet(metin))
                s.db.execute('update nt set metin=? where id=?', (metin, i))
                s._bas(i, 'metin')
                s._dizin(i)
                s._dosyaya(i)
        s._haber(tur='degisti', id=i)
        return no

    def tasi(s, idler, konu, tur='yer', oner=None, secilen=None, acan=None):
        """secilen: kullanıcının kendi seçtikleri; ötekiler, hâlâ kutudaysa yanlarında gider. acan: konuyu açmış, zaten orada duran not; geri alınca o da kutuya döner."""
        idler = [idler] if isinstance(idler, str) else list(idler)
        with s._t():
            s._serbest(i for i in idler if not secilen or i in secilen)
            konu, eski = s.konu_adi(konu), [[acan, KUTU, None]] if acan else []
            for i in idler:
                s._tazele(i)
                r = s._r(i)
                if r['dis'] or r['sil'] or r['konu'] == konu or secilen and i not in secilen and r['konu'] != KUTU:
                    continue
                s.db.execute('savepoint tek')
                try:
                    s.db.execute(f'update nt set konu=?, neden={NEDEN}, oner=? where id=?', (konu, json.dumps(oner, ensure_ascii=False), i))
                    s._bas(i, 'yer')
                    s._dizin(i)
                    s._dosyaya(i)
                except OSError:
                    if not secilen or i in secilen:
                        raise
                    s.db.execute('rollback to tek')     # yanında giden notun dosyası başka programda açık: o kutuda kalır, ötekiler gider
                    continue
                finally:
                    s.db.execute('release tek')
                eski.append([i, r['konu'], json.loads(r['neden'] or 'null')])
            no = s._islem(tur, eski=eski, yeni=konu, **({'secilen': secilen} if secilen else {})) if eski else None
        s._haber(tur='tasindi', id=idler[0] if idler else None)
        return no

    def bekleyen(s):
        """Gelen Kutusu'ndaki notlar, yenisi önce: (not, yazı, öneriler)."""
        with s.k:
            return [(r['id'], r['metin'], json.loads(r['oner'] or 'null') or []) for r in s.db.execute('select id, metin, oner from nt where konu=? and sil=0 and dis=0 order by tarih desc', (KUTU,)).fetchall()]

    def islem(s, no=None):
        """Verilen ya da son işlem, geri alınmadan önce bakmak için: tür ve ayrıntısı."""
        with s.k:
            r = s.db.execute('select * from gecmis where no=?' if no else 'select * from gecmis order by no desc limit 1', (no,) if no else ()).fetchone()
            return dict(json.loads(r['veri']), tur=r['tur']) if r else {}

    def oner_koy(s, oneriler):
        """{not: öneriler}. Öneri yalnız ekranda durur; dosyaya ve eşitlemeye girmez."""
        with s._t():
            n = sum(s.db.execute('update nt set oner=? where id=? and konu=? and sil=0', (json.dumps(o, ensure_ascii=False), i, KUTU)).rowcount for i, o in oneriler.items())
        if n:
            s._haber(tur='oneri')
        return n

    def kusku_koy(s, i, L):
        """Doğru duyulduğundan emin olunmayan sözler: [[söz, öbür seçenek]]. Yalnız ekranda durur; dosyaya ve eşitlemeye girmez."""
        with s._t():
            s.db.execute('update nt set kusku=? where id=?', (json.dumps(L, ensure_ascii=False) if L else None, i))
        s._haber(tur='oneri')

    def konu_var(s, ad):
        with s.k:
            return ad == KUTU or s.db.execute('select 1 from konu where anahtar=?', (kat(ad),)).fetchone() is not None and (s.kok / s.konu_adi(ad, False)).is_dir()

    def sil(s, idler, metin=None):
        """metin: yalnız yazısı hâlâ buysa sil."""
        idler = [idler] if isinstance(idler, str) else list(idler)
        with s._t():
            s._serbest(idler)
            giden = []
            for i in idler:
                s._tazele(i)
                r = s._r(i)
                if r['dis'] or r['sil'] or metin is not None and r['metin'] != metin:
                    continue
                giden.append(i)
                s.db.execute('update nt set sil=1, sg=mv where id=?', (i,))
                s.db.execute('delete from dal where id=?', (i,))
                s._bas(i, 'yer')
                s._dizin(i)
                s._dosyaya(i)
            no = s._islem('sil', idler=giden) if giden else None
        s._haber(tur='silindi', id=idler[0] if idler else None)
        return no

    def birlestir(s, kaynak, hedef):
        """İki konuyu birleştirir. Tek adımda geri alınır."""
        with s._t():
            kaynak, hedef = s.konu_adi(kaynak, False), s.konu_adi(hedef)
            if kat(kaynak) == kat(hedef):
                return None
            idler = [r['id'] for r in s.db.execute('select id from nt where konu=? and sil=0 and dis=0', (kaynak,))]
            no = s.tasi(idler, hedef, 'birlestir')
            if not s.db.execute('select 1 from nt where konu=? and sil=0', (kaynak,)).fetchone():
                r = s.db.execute('select * from konu where anahtar=?', (kat(kaynak),)).fetchone()
                if r and no:
                    v = json.loads(s.db.execute('select veri from gecmis where no=?', (no,)).fetchone()['veri'])
                    s.db.execute('update gecmis set veri=? where no=?', (json.dumps(dict(v, konu=list(r)), ensure_ascii=False), no))
                s.db.execute('delete from konu where anahtar=?', (kat(kaynak),))
            return no

    def _adi_toparla(s):
        """Taşıma bitmeden kapanmışsak dizindeki eski ada dön."""
        iz = s.bilgi('ad_degisimi')
        if not iz:
            return
        kok, eski, ara, yeni, kim = json.loads(iz)
        if Path(kok) != s.kok:
            return
        for y in s.kok.iterdir():
            if y.name in (ara, yeni) and y.stat().st_ino == kim:
                y.rename(s.kok / eski)
                break
        s.bilgi('ad_degisimi', '')

    def adlandir(s, eski, yeni):
        yeni = temiz_ad(yeni)
        with s.k:
            s._adi_toparla()
            if not yeni or kat(yeni) == kat(KUTU) or kat(eski) == kat(KUTU):
                raise ValueError('Bu ad kullanılamaz.')
            eski = s.konu_adi(eski, False)
            d, h = s.kok / eski, s.kok / yeni
            if h.exists() and (not d.exists() or not d.samefile(h)):
                raise ValueError('Bu adda bir klasör var.')
            var = kat(yeni) != kat(eski) and s.db.execute('select ad from konu where anahtar=?', (kat(yeni),)).fetchone()
            if var and ((s.kok / var['ad']).is_dir() or s.db.execute('select 1 from nt where konu=? and sil=0', (var['ad'],)).fetchone()):
                raise ValueError('Bu adda bir konu var. İstersen ikisini birleştir.')
            if kat(yeni) == kat(eski):                  # yalnız büyük küçük harf ya da aksan: klasörün adı değişir
                g = s.kok / f'.{uuid.uuid4().hex[:8]}' if d.is_dir() and eski != yeni else None
                if g:
                    s.bilgi('ad_degisimi', json.dumps([str(s.kok), eski, g.name, yeni, d.stat().st_ino]))
                try:
                    with s._t():
                        s.db.execute('update konu set ad=? where anahtar=?', (yeni, kat(eski)))
                        for r in s.db.execute('select id, yol from nt where konu=? and sil=0', (eski,)).fetchall():
                            yol = yeni + r['yol'][len(eski):] if r['yol'] else None
                            s.db.execute('update nt set konu=?, yol=? where id=?', (yeni, yol, r['id']))
                            s._bas(r['id'], 'yer')
                            s._dizin(r['id'])
                        if g:
                            d.rename(g)
                            g.rename(h)
                            s.bilgi('ad_degisimi', '')
                except OSError:
                    s._adi_toparla()
                    raise
                no = None
            else:
                with s._t():
                    renk = s.renk(eski)
                    if var:                             # geri alınmış bir ad değişiminden kalan boş kayıt
                        s.db.execute('delete from konu where anahtar=?', (kat(yeni),))
                    s.konu_adi(yeni)
                    s.db.execute('update konu set renk=? where anahtar=?', (renk, kat(yeni)))
                    no = s.birlestir(eski, yeni)
        s._haber(tur='konu')
        return no

    def geri_al(s, no=None):
        """Verilen (yoksa son) işlemi geri alır. Dönen: geri alınan işlemin türü; not sonradan değiştiyse 'degismis'."""
        with s._t():
            r = s.db.execute('select * from gecmis where no=?' if no else 'select * from gecmis order by no desc limit 1', (no,) if no else ()).fetchone()
            if not r:
                return None
            v = json.loads(r['veri'])
            idler = [v['id']] if 'id' in v else v['idler'] if 'idler' in v else [e[0] for e in v['eski']]
            s._serbest(idler)
            for i in idler:
                s._tazele(i)                            # önce dışarıda yazılanlar alınsın
            iz = [r['no']]
            if r['tur'] == 'metin':
                n = s._r(v['id'])
                try:
                    if n['sil'] or n['dis'] or ozet(n['metin']) != v.get('yeni', ozet(n['metin'])):
                        raise Degismis(v['id'])         # sonradan yazılanın üstüne eski yazı konmaz
                    iz.append(s.duzenle(v['id'], v['eski'], onceki=n['metin']))
                except Degismis:
                    if not no:                          # sıradaki geri almanın önünü tıkamasın
                        s.db.execute('delete from gecmis where no=?', (r['no'],))
                    return 'degismis'
            elif r['tur'] in ('yer', 'birlestir'):
                if v.get('konu'):
                    s.db.execute('insert or ignore into konu values(?,?,?,?)', v['konu'])
                for i, konu, neden in v['eski']:
                    if kat(s._r(i)['konu']) == kat(v['yeni']) and not s._r(i)['sil']:      # sonradan başka yere taşındıysa dokunma
                        iz.append(s.tasi(i, konu))
                        s.db.execute('update nt set neden=? where id=?', (json.dumps(neden, ensure_ascii=False), i))
            elif r['tur'] == 'sil':
                for i in v['idler']:
                    if s._r(i)['sil']:
                        s.db.execute('update nt set sil=0 where id=?', (i,))
                        s.db.execute('delete from dal where id=?', (i,))
                        s._bas(i, 'yer')
                        s._dizin(i)
                        s._dosyaya(i)
            s.db.executemany('delete from gecmis where no=?', [(n,) for n in iz])
        s._haber(tur='geri')
        return r['tur']

    # ---- okuma

    def _d(s, r):
        return dict(id=r['id'], konu=r['konu'], renk=s.renk(r['konu']), metin=r['metin'], tarih=r['tarih'], dalga=json.loads(r['dalga'] or 'null'), sure=r['sure'], neden=json.loads(r['neden'] or 'null'),
                    oner=json.loads(r['oner'] or 'null'), kusku=json.loads(r['kusku'] or '[]'), kaynak=r['kaynak'], dis=bool(r['dis']), cakisma=r['cakisma'], yol=r['yol'], sil=bool(r['sil']), ses=(s.veri / 'ses' / f"{r['id']}.opus").exists())

    def not_(s, i):
        with s.k:
            return s._d(s._r(i))

    def notlar(s, konu=None, gun=None, ara=None, en=200):
        with s.k:
            if ara is not None:
                p = re.findall(r'\w+', kat(ara))
                if not p:
                    return []
                return [s._d(r) for r in s.db.execute('select nt.* from ara join nt on nt.id=ara.id where ara match ? and nt.sil=0 order by nt.tarih desc limit ?', (' '.join(f'"{x}"*' for x in p), en)).fetchall()]
            k, a = ['sil=0'], []
            if konu:
                k.append('konu=?')
                a.append(s.konu_adi(konu, False))
            if gun:
                k.append('substr(tarih,1,10)=?')
                a.append(gun)
            return [s._d(r) for r in s.db.execute(f"select * from nt where {' and '.join(k)} order by tarih desc limit ?", (*a, en)).fetchall()]

    def hepsi(s):
        with s.k:
            return [(r['id'], r['konu'], r['metin']) for r in s.db.execute('select id, konu, metin from nt where sil=0').fetchall()]

    def sesler(s, idler):
        """(silinmeyecek sesler, notu bilinmeyen sesler). Yazısı olmayan notun bütün içeriği sesidir; çöpte duran ya da sonradan yazılıp geri alınabilecek olan da öyle."""
        with s.k:
            L = s.db.execute('select id, sil from nt where metin in (?,?)', SESTE).fetchall()
            geri = [(r['tur'], json.loads(r['veri'])) for r in s.db.execute("select tur, veri from gecmis where tur in ('metin', 'sil')")]
            bilinen = {r['id'] for r in s.db.execute('select id from nt')}
        silinen = {i for t, v in geri if t == 'sil' for i in v['idler']}
        kalsin = {r['id'] for r in L if not r['sil'] or r['id'] in silinen or (s.veri / 'cop' / f"{r['id']}.md").exists()}
        return kalsin | {v['id'] for t, v in geri if t == 'metin' and v['eski'] in SESTE}, set(idler) - bilinen

    # ---- dışarıdaki değişiklik

    def _dosyalar(s):
        """Klasördeki .md dosyaları. Giremediği alt klasörü sessizce geçmez, taramayı eksik sayar."""
        def hata(e):
            s.eksik = s.kapali = True
        for k, alt, adlar in os.walk(s.kok, onerror=hata):
            alt[:] = [a for a in alt if not a.startswith('.')]
            yield from (Path(k) / a for a in adlar if a.lower().endswith('.md') and not a.startswith('.'))

    def tara(s, bekleme=2.0):
        """Klasöre bakar. Dönen: değişen not sayısı. Toplu kaybolma (disk çıkması, klasör taşınması) silme sayılmaz."""
        with s._t():
            if not s.kok.is_dir():
                s.bilgi('kok_gitti', '1')
                return 0
            s._adi_toparla()
            bilinen = {r['yol']: r for r in s.db.execute('select id, yol, oz, mt, boy, dis from nt where sil=0 and yol is not null').fetchall()}
            kimlikler, gorulen, degisen, simdi = {r['id']: r for r in bilinen.values()}, set(), 0, time.monotonic()
            s.eksik = s.kapali = False
            yeniler = []
            for y in s._dosyalar():
                g = y.relative_to(s.kok).as_posix()
                gorulen.add(g)
                try:
                    st = y.stat()
                except OSError:
                    s.eksik = s.kapali = True
                    continue
                r = bilinen.get(g)
                if r and (r['mt'], r['boy']) == (st.st_mtime_ns, st.st_size):
                    continue
                ic = s._oku(y)
                if ic is None:
                    if not r:
                        s.eksik = True
                        try:
                            y.read_bytes()
                        except OSError:                 # yazısı bozuk değil, dosya kilitli: taşınmış bir not olabilir
                            s.kapali = True
                    continue
                if not r:
                    yeniler.append((g, y, ic))
                elif ozet(ic) == r['oz']:
                    s._damga(r['id'], y, ic)
                elif not s._coz(ic)[2]:                 # düzenleyici dosyayı boşaltıp yeniden yazıyor olabilir
                    if simdi - s.yok.setdefault(g, simdi) >= bekleme:
                        s.yok.pop(g)
                        s._damga(r['id'], y, ic)
                elif not s._sahip(r, ic):               # yerine kullanıcının başka bir dosyası konmuş
                    s._birak(r['id'])
                    s._dosyaya(r['id'])
                    yeniler.append((g, y, ic))
                    gorulen.add(s._r(r['id'])['yol'])
                    kimlikler[r['id']] = s._r(r['id'])
                else:
                    s.yok.pop(g, None)
                    s._disaridan(r['id'], y, ic)
                    degisen += 1
            for g, y, ic in yeniler:
                i, t, metin = s._coz(ic)
                r = kimlikler.get(i)
                if r and r['yol'] not in gorulen:       # taşınmış ya da adı değişmiş
                    s.yok.pop(i, None)
                    s._disaridan(i, y, ic)
                    kimlikler.pop(i)
                    gorulen.add(r['yol'])
                    degisen += 1
                    continue
                if not metin:
                    continue
                silinmis = i and s.db.execute('select 1 from nt where id=? and sil=1', (i,)).fetchone()
                if i and not r and not silinmis:        # dizin yeniden kuruluyor
                    kendi, dis = i, 0
                else:                                   # kullanıcının kendi dosyası ya da kopyası: okunur, değiştirilmez, eşitlenmez
                    kendi, dis = hashlib.sha256(g.encode()).hexdigest()[:20], 1
                t = t or datetime.fromtimestamp(y.stat().st_mtime).astimezone().isoformat(timespec='seconds')
                a, v = s._an(), json.dumps({s.cihaz: 1})
                s.db.execute('insert or replace into nt(id, konu, metin, tarih, mv, mz, mc, yv, yz, yc, dis) values(?,?,?,?,?,?,?,?,?,?,?)', (kendi, s._konusu(y), metin, t, v, a, s.cihaz, v, a, s.cihaz, dis))
                s._damga(kendi, y, ic)
                s._dizin(kendi)
                if not dis:
                    s._sirala(kendi)
                    kimlikler[kendi] = s._r(kendi)      # aynı kimlikli ikinci dosya bunun üstüne yazılmasın
                degisen += 1
            eksik = []
            for g, r in bilinen.items():
                if g in gorulen or s._r(r['id'])['yol'] != g:
                    continue
                try:
                    (s.kok / g).stat()
                except FileNotFoundError:
                    eksik.append(r)
                except OSError:
                    continue
            if s.kapali:                                # kaybolan not giremediğimiz yere taşınmış olabilir, silinmiş sayılmaz
                s.yok.update({r['id']: simdi for r in eksik})
                eksik = []
            for i in [i for i in s.yok if not s.kapali and '/' not in i and i not in {r['id'] for r in eksik}]:
                s.yok.pop(i)
            kesin = [r for r in eksik if simdi - s.yok.setdefault(r['id'], simdi) >= bekleme]
            gitti = s.bilgi('kok_gitti')
            if gitti and not eksik and not s.kapali:
                s.bilgi('kok_gitti', '')                # hepsi yerinde
            if s.kayip or gitti or len(kesin) > max(5, .3 * len(bilinen)) or 1 < len(kesin) == len(bilinen):      # bir kez sorulduysa, dosyaların bir kısmı dönse de kalanı kendiliğinden silinmez
                yok = {r['id'] for r in eksik}
                L = [i for i in s.kayip if i in yok]
                L += [r['id'] for r in kesin if r['id'] not in L]
                if L != s.kayip:
                    s.kayip = L
                    s.bilgi('kayip', json.dumps(L))
                    s._haber(tur='kayip', sayi=len(L))
            else:
                for r in kesin:
                    s.yok.pop(r['id'], None)
                    if r['dis']:
                        s.db.execute('delete from nt where id=?', (r['id'],))
                        s.db.execute('delete from ara where id=?', (r['id'],))
                    else:
                        s._cope(r['id'])
                        s.db.execute('update nt set sil=1, sg=mv, yol=null, oz=null where id=?', (r['id'],))
                        s.db.execute('delete from dal where id=?', (r['id'],))
                        s._bas(r['id'], 'yer')
                        s._dizin(r['id'])
                        s._islem('sil', idler=[r['id']])
                    degisen += 1
        if degisen:
            s._haber(tur='disaridan', sayi=degisen)
        return degisen

    def _cope(s, i):
        """Dosyası dışarıda silinen notun yazısı 30 gün çöpte durur."""
        c, icerik = s.veri / 'cop' / f'{i}.md', s._govde(s._r(i))
        if c.exists() and s._oku(c) != icerik:          # yarım kalmış bir silmeden kalan yazı ezilmez
            s._yedek(c, f'Önceki yazı {i}')
        yaz(c, icerik)

    def kayip_karar(s, geri):
        """Toplu kaybolan notlar için kullanıcının kararı: dosyaları yeniden yaz ya da silinmiş say."""
        with s._t():
            for i in s.kayip:
                s.yok.pop(i, None)
                if s._r(i)['yol'] and (s.kok / s._r(i)['yol']).exists():
                    continue                            # bu arada kendiliğinden dönmüş
                if geri:
                    s.db.execute('update nt set yol=null, oz=null where id=? and dis=0', (i,))
                    if not s._r(i)['dis']:
                        s._dosyaya(i)
                elif s._r(i)['dis']:
                    s.db.execute('delete from nt where id=?', (i,))
                else:
                    s._cope(i)
                    s.db.execute('update nt set yol=null where id=?', (i,))
                    s.sil(i)
            s.kayip = []
            s.bilgi('kayip', '[]')
            s.bilgi('kok_gitti', '')
        s._haber(tur='kayip', sayi=0)

    def bakim(s, gun=30):
        """Çöpü ve geri alma geçmişini eskiyince boşaltır. Geri getirilemeyecek notun yazısı dizinden de silinir, yalnız silindiği bilinir."""
        sinir = time.time() - gun * 86400
        with s._t():
            for y in [*(s.veri / 'cop').glob('*.md'), *(s.veri / 'cop').glob('*.yedek')]:
                an = re.search(r' (\d{10})$', y.stem) if y.suffix == '.yedek' else None
                if (int(an[1]) if an else y.stat().st_mtime) < sinir:
                    y.unlink(missing_ok=True)
            s.db.execute('delete from gecmis where an<?', (s.saat() - gun * 86400,))
            dursun = {y.stem for y in (s.veri / 'cop').glob('*.md')} | {i for r in s.db.execute("select veri from gecmis where tur='sil'") for i in json.loads(r['veri'])['idler']}
            L = [r['id'] for r in s.db.execute("select id from nt where sil=1 and yz<? and metin<>?", ((s.saat() - gun * 86400) * 1000, SILINDI)) if r['id'] not in dursun]
            for i in L:                                 # sürümü durur: eski bir paket yazıyı geri getiremez
                s.db.execute("update nt set metin=?, konu=?, dalga=null, sure=null, neden=null, oner=null, kusku=null where id=?", (SILINDI, KUTU, i))
                s.db.execute("update dal set veri=json_set(veri, '$.L', json('[]')) where id=?", (i,))
            for r in s.db.execute('select id, veri from dal').fetchall():      # yaşayan notun yanında kalmış silinmiş yazılar
                x = json.loads(r['veri'])
                kalan = [a for a in x['L'] or [] if a['mz'] >= (s.saat() - gun * 86400) * 1000 or not _olu(a, x['K'])]
                if x['L'] and kalan and len(kalan) < len(x['L']):
                    s.db.execute('update dal set veri=? where id=?', (json.dumps(dict(x, L=kalan), ensure_ascii=False), r['id']))
            if L:
                s.db.execute("insert into ara(ara) values('optimize')")     # arama dizini silinen sözleri birleşene kadar tutar

    # ---- eşitleme yazmaçları

    def yeni_cihaz(s):
        """Bu kimlikle başka yerde de yazılmış: bundan sonra yeni kimlikle yazar."""
        with s._t():
            s.cihaz = s.bilgi('cihaz', f"{s.cihaz.split('-')[0]}-{uuid.uuid4().hex[:6]}")
            s.kimlikler.append(s.cihaz)
            s.bilgi('kimlikler', json.dumps(s.kimlikler))

    def ayir(s, u):
        """Veri eski bir yedekten dönmüş; `u`, unuttuğumuz kendi geçmişimizden geliyor. Sürüm sayıları burada karşılaştırılamaz.
        Buradaki yazı daha yeniyse yedekten sonra yazılmıştır: o kalır, `u` yazısı da ayrı not olur.
        Buradaki silinmişse `u` yalnız aynı sayıyı taşıyorsa ayrılır: silen onu hiç görmemiştir. Sayısı küçükse zaten bildiğimiz eski hâl olabilir."""
        with s._t():
            if not s.db.execute('select 1 from nt where id=?', (u['id'],)).fetchone():
                return
            s._tazele(u['id'])
            r, yeni = s._r(u['id']), []
            if not r['sil'] and r['mz'] > u['mz'] and r['metin'] != u['metin']:
                if u['mv'] and not u['sil']:
                    s._kopya(u, dict(konu=r['konu']))
                yeni.append('mv')
            elif r['sil'] and not u['sil'] and r['mz'] > u['mz'] and r['metin'] != u['metin'] and any(c in s.kimlikler and json.loads(r['mv']).get(c) == n for c, n in u['mv'].items()):
                s._kopya(u, u)
            if r['yz'] > u['yz'] and (r['konu'], r['sil']) != (u['konu'], u['sil']):
                yeni.append('yv')
            for a in yeni:
                v = json.loads(r[a])
                v[s.cihaz] = v.get(s.cihaz, 0) + 1
                s.db.execute(f'update nt set {a}=? where id=?', (json.dumps(v), r['id']))
                if r['sil']:
                    s.db.execute('delete from dal where id=?', (r['id'],))
                else:
                    s._dal_kes(r['id'], 'metin' if a == 'mv' else 'yer')
            if yeni:
                s._sirala(r['id'])

    def durum(s, i):
        """Bir notun başka cihaza gidecek tam hâli."""
        u, r = s._hal(i), s.db.execute('select veri from dal where id=?', (i,)).fetchone()
        x = json.loads(r['veri']) if r else {}
        if s._yazisiz(u):                               # öteki cihaz yalnız silindiğini ve hangi sürüme kadar (tv) silindiğini öğrenir
            u.update(metin=SILINDI, tv=u['mv'], mv={}, konu=KUTU, renk=None, dalga=None, sure=None)
            if len(x.get('K') or []) > 1:               # ayrı ayrı silinmiş: tek silme sayılırsa birinin geri alınması boşa gider
                u['dal'] = dict(L=[], K=x['K'])
        else:
            if x.get('L'):                              # yan yana duran yazılar ve bilinen silmeler de gider: alan da aynı kararı verir
                u['dal'] = dict(L=x['L'], K=x['K'])
            if x.get('ys') and not u['sil']:
                u['ys'] = 1                             # yazısı yaşıyor ama yerin son sözü silmekti
        return u

    def _hal(s, i):
        r = s._r(i)
        return dict(id=i, tarih=r['tarih'], cakisma=r['cakisma'], metin=r['metin'], mv=json.loads(r['mv']), mz=r['mz'], mc=r['mc'], konu=r['konu'], renk=s.renk(r['konu']), sil=r['sil'], sg=json.loads(r['sg']), yv=json.loads(r['yv']), yz=r['yz'], yc=r['yc'],
                    dalga=json.loads(r['dalga'] or 'null'), sure=r['sure'], kaynak=r['kaynak'])

    def birles(s, u):
        """Başka cihazdan gelen hâli birleştirir. Sıradan bağımsızdır: her cihaz aynı sonuca varır. Dönen: değişti mi."""
        with s._t():
            s._gordum(max(u['mz'], u['yz']))
            renk = u.get('renk') if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(u.get('renk'))) else None
            if renk:                                    # iki cihaz aynı konuyu ayrı renkle açmışsa ikisi de aynı renge varır
                s.konu_adi(u['konu'], renk=renk)
                s.db.execute('update konu set renk=min(renk, ?) where anahtar=?', (renk, kat(temiz_ad(u['konu']))))
            e = None
            if s.db.execute('select 1 from nt where id=?', (u['id'],)).fetchone():
                s._tazele(u['id'])
                e = s._hal(u['id'])
            bos, silik = e is not None and s._yazisiz(e), bool(u['sil']) and u['metin'] == SILINDI
            L, K, ys = s._dal(e, bos) if e else ([], [], u['sil'])
            once, bilinen, uy, x = L, K, int(u.get('ys') or u['sil']), u.get('dal')
            gelen = [tuple(k) for k in x['K']] if x else [(u.get('tv') or u['mv'] or u['sg'], u['yv'])] if u['sil'] else []      # 1.0.0 yazısı olmayan silmede tv yerine yalnız sg gönderir
            L = _birik([*L, *(x['L'] if x else [] if silik else [_yazi(u)])])
            K = _silme([*K, *gelen], L)
            y = dict(u if e is None else e)
            for v in (u['mv'], *(a['mv'] for a in L), *(m for m, _ in gelen)):
                y['mv'] = birlesik(y['mv'], v)
            if e is not None:
                ileri, geri = kapsar(u['yv'], e['yv']), kapsar(e['yv'], u['yv'])
                if ileri and not geri or ileri == geri and (u['yz'], u['yc'], u['konu'], uy) > (e['yz'], e['yc'], e['konu'], ys):      # sürümler eşitken de: iki cihaz aynı kopyayı ayrı konularda açmış olabilir
                    y.update({a: u[a] for a in ('konu', 'renk', 'sg', 'yz', 'yc')})
                    ys = uy
                y['yv'] = birlesik(u['yv'], e['yv'])
            else:
                ys = uy
            diri = [a for a in L if not _olu(a, K)]
            ys = ys if L else 1
            y['sil'] = int(bool(ys) and not diri)           # silmeyi görmeden değiştirilen yazı yaşar
            if e is not None:
                y.update({a: e[a] if e[a] is not None else u.get(a) for a in (('kaynak',) if bos and y['sil'] else ('dalga', 'sure', 'kaynak'))})
            if y['sil']:
                y['sg'] = y['mv']
                if bos:                                 # yazısı burada temizlenmiş: silindiği bilinen eski yazı geri gelmez
                    L = [a for a in L if a in once or not any(kapsar(k, a['mv']) for k, _ in bilinen)]
                son = []
            else:
                son = diri or L[:1]
                y['metin'], y['mz'], y['mc'] = (son[0][a] for a in ('metin', 'mz', 'mc'))
            if L and y['sil'] and not bos:
                y['metin'], y['mz'], y['mc'] = (L[0][a] for a in ('metin', 'mz', 'mc'))
            if e is not None and kapsar(u['mv'], y['mv']) and kapsar(u['yv'], y['yv']) and all(u.get(a) == y[a] for a in ('metin', 'dalga', 'sure', 'kaynak')):
                s.db.execute('delete from sira where id=?', (u['id'],))      # gelen, bizdekinin aynısı ya da yenisi: göndereceğimiz kalmadı
            s._kopyalar(e or u, once, y, son)
            tam = K == [(y['mv'], y['yv'])] and (not L if bos or e is None and silik else len(L) == 1 and L[0]['mv'] == y['mv']) if y['sil'] else len(L) == 1 and L[0]['mv'] == y['mv'] and bool(diri)
            if tam and ys == y['sil']:                  # satırın kendisi her şeyi anlatıyor
                s.db.execute('delete from dal where id=?', (y['id'],))
            else:
                s.db.execute('insert or replace into dal values(?,?)', (y['id'], json.dumps(dict(L=L, K=K, ys=ys), ensure_ascii=False)))
            if e is not None and {a: y[a] for a in e if a != 'renk'} == {a: e[a] for a in e if a != 'renk'}:
                return False
            konu = s.konu_adi(y['konu'])
            deger = (konu, y['metin'], y['tarih'], json.dumps(y['mv']), y['mz'], y['mc'], json.dumps(y['yv']), y['yz'], y['yc'], y['sil'], json.dumps(y['sg']), y.get('cakisma'), json.dumps(y.get('dalga')), y.get('sure'), y.get('kaynak'))
            if e is None:
                s.db.execute('insert into nt(konu, metin, tarih, mv, mz, mc, yv, yz, yc, sil, sg, cakisma, dalga, sure, kaynak, id) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (*deger, y['id']))
            else:
                if konu != e['konu']:
                    s.db.execute(f'update nt set neden={NEDEN}, oner=null where id=?', (y['id'],))
                if y['metin'] != e['metin']:
                    s.db.execute('update nt set kusku=null where id=?', (y['id'],))
                s.db.execute('update nt set konu=?, metin=?, tarih=?, mv=?, mz=?, mc=?, yv=?, yz=?, yc=?, sil=?, sg=?, cakisma=?, dalga=?, sure=?, kaynak=? where id=?', (*deger, y['id']))
            s._dizin(y['id'])
            s._dosyaya(y['id'])
            return True

    def _yazisiz(s, e):
        """Silinmiş ve bu kasada yazısı yok: ya temizlenmiş ya da başka kasadayken silinmiş (orada yazılan burada geri gelmez)."""
        return bool(e['sil']) and (e['metin'] == SILINDI or e['id'] in json.loads(s.bilgi('esit_sade') or '[]'))

    def yazisiz_yap(s, idler, ekle=False):
        """Başka kasadayken silinmiş notlar: bu kasaya yalnız silindikleri gider. Kasa değişince (ekle=False) öteki kasada notların yanında kalmış yazılar da unutulur."""
        s.bilgi('esit_sade', json.dumps([*(json.loads(s.bilgi('esit_sade') or '[]') if ekle else []), *idler]))
        if ekle:
            s.db.executemany('delete from dal where id=?', [(i,) for i in idler])
        else:
            s.db.execute('delete from dal')

    def _dal(s, e, bos):
        """Bir notun birleştirme hâli: L yan yana duran yazılar, K bilinen silmeler, ys yerin son sözü silmek mi. Satırdaki sayaç hepsinin
        toplamıdır; hangi yazının hangisini geçersiz kıldığını tek başına söylemez. Satır yetiyorsa `dal` tablosunda kaydı olmaz."""
        r = s.db.execute('select veri from dal where id=?', (e['id'],)).fetchone()
        x = json.loads(r['veri']) if r else {}
        if x.get('L') is not None:
            return x['L'], [tuple(k) for k in x['K']], x['ys']
        return [] if bos else [_yazi(e)], [(e['mv'], e['yv'])] if e['sil'] else [], x.get('ys', e['sil'])

    def _kopyalar(s, e, once, y, son):
        """İki cihaz aynı yazıyı ayrı ayrı değiştirmişse ikisi de kalır: yenisi notta, öteki aynı konuda bir kopyada. Yerini yeni yazıya bırakan ve daha
        hiçbir yere gönderilmemiş kopya kalkar."""
        ayri = [a for a in son if a['metin'] != y['metin']]
        for a in once:
            if a['metin'] == e['metin'] or e['konu'] == y['konu'] and any(b['metin'] == a['metin'] for b in ayri):
                continue
            i = _kopya_kimligi(dict(a, id=e['id']))
            k = s.db.execute('select * from nt where id=? and id in (select id from sira)', (i,)).fetchone()
            if k and k['cakisma'] == e['id'] and k['metin'] == a['metin'] and json.loads(k['mv']) == json.loads(k['yv']) == {'çakışma': 1}:
                s.db.execute('update nt set sil=1 where id=?', (i,))
                s._dosyaya(i)
                for t in ('sira', 'ara', 'nt'):
                    s.db.execute(f'delete from {t} where id=?', (i,))
        for a in ayri:
            s._kopya(dict(a, id=e['id'], tarih=e['tarih']), y)

    def _kopya(s, eski, y):
        """Çakışmada geride kalan yazı ayrı bir not olur. Kimliği içeriğinden türediği için her cihazda aynı çıkar."""
        i = _kopya_kimligi(eski)
        r = s.db.execute('select sil, yz from nt where id=?', (i,)).fetchone()
        if r and r['sil'] and eski['mz'] > r['yz']:     # kopyası silindikten sonra aynı yazı yeniden yazılmış
            i = _kopya_kimligi(dict(eski, id=f"{eski['id']}|{eski['mz']}"))
            r = s.db.execute('select 1 from nt where id=?', (i,)).fetchone()
        if r:
            return
        v = {'çakışma': 1}
        s.birles(dict(id=i, tarih=eski['tarih'], cakisma=eski['id'], metin=eski['metin'], mv=v, mz=eski['mz'], mc=eski['mc'], konu=y['konu'], renk=y.get('renk'), sil=0, sg={}, yv=v, yz=eski['mz'], yc=eski['mc']))
        s._sirala(i)                                    # asıl yazıyı hiç görmemiş cihaza da ulaşsın
