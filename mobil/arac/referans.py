"""Telefon sürümünün Windows sürümüyle aynı davrandığını sınamak için örnekler ve telefonun kullandığı ikili dosyalar.
Her şey Windows kodunun kendisinden üretilir; yazılar testler/veri içindeki uydurma notlar ve buradaki örneklerdir.
Kullanım: ortam\\Scripts\\python.exe -X utf8 mobil\\arac\\referans.py [parca ...]      (parça adı verilmezse hepsi)
MISOLA_MODEL_KOK: modellerin durduğu klasör (indir.py'nin indirdiği), yoksa depo."""
import base64, hashlib, json, math, os, random, re, struct, sys, tempfile, time, unicodedata, zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
import numpy as np
from misola import SURUM, konu, ses, yazi
from misola.anlam import Anlam, oz
from misola.defter import KUTU, Defter, birlesik, kapsar, kat, ozet, temiz_ad
from misola.esit import _temiz
from misola.hazir import KONU, SAY, Hazir, izler
from misola.konu import Yer, acik_soz, ozellik

ANLAM = Path(os.environ.get('MISOLA_MODEL_KOK') or KOK) / 'anlam'
VERI, REF = KOK / 'mobil/veri', KOK / 'mobil/cekirdek/testler/referans'
SINAV = KOK / 'testler/veri'
DILLER = ('tr', 'en', 'de', 'es', 'fr')
SIRA = 'alisveris ev araba saglik okul para yemek seyahat aile bahce spor kultur hayvan teknoloji is fikir yok'.split()
oku = lambda ad: json.loads((SINAV / f'konu_{ad}.json').read_text('utf-8'))


def yaz(ad, ornekler, **ek):
    y = REF / ad
    y.parent.mkdir(parents=True, exist_ok=True)
    y.write_bytes(json.dumps(dict(surum=1, **ek, **({'ornekler': ornekler} if ornekler is not None else {})), ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode())
    print(ad, len(ornekler) if ornekler is not None else '', y.stat().st_size)


def ornek(ad, girdi, beklenen):
    return dict(ad=ad, girdi=girdi, beklenen=beklenen)


def utf16(t, i):
    """Kod noktası sırasını JavaScript'in dizin sayısına çevirir."""
    return len(t[:i].encode('utf-16-le', 'surrogatepass')) // 2


# ---- telefona giren ikili dosyalar

def u32(*a):
    return struct.pack(f'<{len(a)}I', *a)


def konular_bin():
    z = np.load(KOK / 'anlam/konular.npz')
    if [str(a) for a in z['ad']] != SIRA:
        raise SystemExit('konular.npz sınıf sırası değişmiş')
    g = b''.join(np.ascontiguousarray(z[a]).astype('<f4').tobytes() for a in ('W', 'b', 'orta', 'K'))
    b = b'MISOKON1' + u32(1, 384, 17, SAY, 32 + len(g), zlib.crc32(g)) + g
    if len(b) != 584804:
        raise SystemExit(f'konular.bin boyu yanlış: {len(b)}')
    VERI.mkdir(parents=True, exist_ok=True)
    (VERI / 'konular.bin').write_bytes(b)
    print('konular.bin', len(b))


def parca_bin():
    import tokenizers
    j = json.loads((ANLAM / 'tokenizer.json').read_text('utf-8'))
    m, ek = j['model'], {a['content']: a['id'] for a in j['added_tokens']}
    if m['type'] != 'Unigram' or m.get('byte_fallback'):
        raise SystemExit('Beklenmeyen ayırıcı')
    P = [p.encode('utf-8') for p, _ in m['vocab']]
    konum = [0]
    for p in P:
        konum.append(konum[-1] + len(p))
    harita = []

    def sadele(x):
        if isinstance(x, dict):
            return {a: (harita.append(base64.b64decode(b)) or '$binary') if a == 'precompiled_charsmap' else sadele(b) for a, b in x.items()}
        return [sadele(q) for q in x] if isinstance(x, list) else x
    ayar = dict(model='Unigram', tokenizersVersion=tokenizers.__version__, byteFallback=False, normalizer=sadele(j['normalizer']), preTokenizer=j['pre_tokenizer'],
                postProcessor=j['post_processor'], addedTokens=j['added_tokens'], truncation=dict(maxLength=256, direction='Right'))
    if len(harita) != 1:
        raise SystemExit('Tek charsmap bekleniyordu')
    bolum, g, yer = [struct.pack(f'<{len(konum)}I', *konum), np.array([p for _, p in m['vocab']], '<f8').tobytes(), b''.join(P), harita[0], json.dumps(ayar, ensure_ascii=False, separators=(',', ':')).encode()], b'', []
    for b in bolum:
        yer.append((80 + len(g), len(b)))
        g += b + b'\0' * (-len(b) % 8)
    bas = b'MISOTOK1' + u32(1, 80 + len(g), len(P), 256, m['unk_id'], ek['<s>'], ek['</s>'], ek['<pad>'], yer[0][0], yer[1][0], *yer[2], *yer[3], *yer[4], zlib.crc32(g), 0)
    if len(bas) != 80:
        raise SystemExit('Başlık boyu yanlış')
    VERI.mkdir(parents=True, exist_ok=True)
    (VERI / 'parca.bin').write_bytes(bas + g)
    print('parca.bin', 80 + len(g))


def harf_ts():
    """Python'un \\w, \\d ve birleşik işaret tanımları. JavaScript motorlarının \\w'si yalnız ASCII, Hermes'te \\p{...} yok."""
    def aralik(f):
        o, bas = [], None
        for c in range(0x110000 + 1):
            v = c < 0x110000 and not 0xD800 <= c < 0xE000 and f(chr(c))
            if v and bas is None:
                bas = c
            elif not v and bas is not None:
                o += [bas, c - bas]
                bas = None
        fark, son = [], 0                               # başlangıçlar bir öncekine göre, dosya küçük kalsın
        for b, n in zip(o[::2], o[1::2]):
            fark += [b - son, n]
            son = b
        return ','.join(map(str, fark))
    W, D, B = re.compile(r'\w'), re.compile(r'\d'), re.compile(r'\s')
    t = f'''// mobil/arac/referans.py üretir, elle değiştirme. Unicode {unicodedata.unidata_version}.
// Çiftler: [önceki başlangıca uzaklık, uzunluk]. SOZ: Python \\w (alt çizgi dahil), RAKAM: \\d, BIRLESIK: unicodedata.combining, BOSLUK: \\s
export const SOZ: readonly number[] = [{aralik(W.match)}]
export const RAKAM: readonly number[] = [{aralik(D.match)}]
export const BIRLESIK: readonly number[] = [{aralik(lambda c: unicodedata.combining(c))}]
export const BOSLUK: readonly number[] = [{aralik(B.match)}]
'''
    (KOK / 'mobil/cekirdek/harf.ts').write_text(t, 'utf-8', newline='\n')
    print('harf.ts', len(t))


# ---- yazılar

TUHAF = ['İIıi', 'ISPARTA ılık IĞDIR', 'Straße', 'STRASSE groß', 'École', 'mañana', 'Žižek', 'Ångström', 'cafe\u0301', 'cafés', 'I\u0307stanbul', 'naïve façade', 'œuvre', 'Æsir', 'ﬁlm ﬂüt', '①②③ ½ ¾', 'Ⅳ. bölüm', '２０２６ ｙｅｎｉ', 'km² m³',
         'Yeni ev’e ekle', "Yeni ev'e ekle", '“tırnaklı” söz', '«guillemets»', '…', '--- — – -', '😀', 'pasta 🎂 al', '👨‍👩‍👧‍👦 aile', '🇹🇷 bayrak', '👍🏽', '1️⃣ önce', '日本語のメモ', '中文筆記', '한국어 메모', 'Привет мир', 'Γειά σου Κόσμε', 'ΟΔΟΣ', 'مرحبا بالعالم', 'שלום', 'हिन्दी में नोट', 'ไทย',
         'a\u00a0b', 'a\u200bb', 'a\u200db', 'a\u2028b', 'sekme\tvar', 'satır\nsonu', 'satır\r\nsonu', '  baştaki boşluk', 'sondaki boşluk  ', 'çok    boşluk', '\ufeffbom', '\u0001denetim', 'e\u0301e\u0301', 'ñ', 'n\u0303', 'ǅ', 'ŉ', 'ſ', 'K', 'Å', '𝔘𝔫𝔦𝔠𝔬𝔡𝔢', '𐐀𐐨', '\u0130', '\u0131', 'ẞ', 'ß',
         'x_y_z', 'snake_case_ad', 'e-posta', '3,5 kg', '%50', '#etiket', '@kisi', 'http://ornek.com/a?b=c', 'C++', 'a/b\\c', '1.000,50 TL', "O'Brien", 'l’eau', 'd’Artagnan', '', ' ', '\n', '.', ',', '▁', '▁▁a', 'a▁b', '<s>', '</s>', '<unk>', '<mask>', 'a <mask> b', '<pad>x', '<s>merhaba</s>', '<S>', '< s >',
         'query: süt', 'query: query: süt', 'ا\u064bب', 'ก\u0e33', '\u1100\u1161', '각', '\ufdfa', '㍿', '㌔', '…devam', '¿Qué?', '¡Hola!', '№ 5', '™ © ®', '∑∫√', '→ ←', '\U0001F9D1\u200d\U0001F680', '\U000E0041', '\uffff', 'zzzzzzzzzz' * 5, 'a' * 300, 'ağ ' * 200]


def gunluk():
    """Beş dilde uydurma notlar: {dil: [yazı]}"""
    L = {d: [] for d in DILLER}
    for f in ('sinav', 'sozlu', 'son', 'kor', 'urun', 'hayat', 'hayat2', 'egitim'):
        for n in oku(f):
            if n.get('d') in L:
                L[n['d']].append(n['m'])
    return {d: list(dict.fromkeys(x)) for d, x in L.items()}


def metinler(n, tohum=1):
    r, G = random.Random(tohum), gunluk()
    o = [m for d in DILLER for m in r.sample(G[d], min(len(G[d]), math.ceil(n / 5)))]
    r.shuffle(o)
    return o[:n]


# ---- işlev örnekleri

def temel():
    o = []
    for k, t in enumerate(list(dict.fromkeys([*TUHAF[:-1], 'CON', 'con.txt', 'NUL.txt', 'com1', 'LPT9.md', 'Conta', ' ad . ', '...', 'a' * 59 + ' bcd', 'a' * 61, 'Ev: işler?', '[[köşe]]', 'x|y*z', 'Arabanın camını değiştireceğim', 'elma alıcam sütü almayı unutma bakmalıyım',
                                                 'sula sulama sulamayı sulayacağım', 'yapı olta bitki sorun yazar bulut gelir', '12 kilo 3 elma 2026', *metinler(120)]))):
        h, y = konu._iz(t)
        o.append(ornek(f't{k}', dict(t=t, en=[60, 80, 12][k % 3]), dict(kat=kat(t), iz=h, konum=[utf16(t, i) for c, i in zip(h, y) for _ in range(1 + (ord(c) > 0xffff))] + [utf16(t, y[-1])],
                       temizAd=temiz_ad(t, [60, 80, 12][k % 3]), ozellik=ozellik(t), oz=oz(t).hex(), ozet=ozet(t), crc32=zlib.crc32(t.encode()))))
    yaz('temel.json', o)


def acik():
    K = ['Bahçe', 'Yeni ev', 'Kısa film', 'Ev', 'Garden', 'Araba']
    T = ['Bahçeye ekle, damlama borusunu 16’lık alayım', 'Bahçe: fideleri al', 'bunu yeni eve yaz: salonun boyası kırık beyaz', 'Salonun boyası kırık beyaz olsun, bunu Yeni ev’e ekle.', 'Filmin son sahnesi yağmurda geçsin. Bunu kısa filme not et',
         'Add to garden: buy tomato seeds', 'Buy tomato seeds, add this to garden.', 'Araba, lastiğe baktır', 'Bahçeye gidince fideleri ekle', 'Eve ekmek al', 'Araba lastiğine baktır', 'Yeni eve taşınınca yazacağım çok şey var', 'Ev, araba, kredi derken yoruldum', 'Bahçe',
         'Ev yazın çok sıcak oluyor', 'Ev yaz gelmeden boyansın', 'Eve yaz gelmeden klima al', 'Ev eklentisi için ustayı ara', 'Araba yaz lastiğine geçsin', 'Arabaya koy şemsiyeyi, ıslanmasın', 'Araba, bahçe, kredi derken yoruldum', 'Araba, yeni ev, kredi derken yoruldum',
         'Şemsiye ıslak, onu arabaya koy', 'Add garden hose to the list', 'Save garden waste for compost', 'Put garden gloves away', 'Bahçeye eklenecek fideleri say', 'Bahçe eklemeyi unutma', 'Add to gardening budget', 'Eve ekle: ampul al', 'Arabaya yaz: yağ değişecek',
         'Bahçe konusuna yaz fideleri al', 'Bahçe listesine koy hortum ve çapa', 'Yeni ev notlarına ekle, perde ölçüsü 240', 'Arabaya ekler misin, sileceği değiştir', 'Lastiği değiştir, bunu arabaya yaz', 'Bahçeye kaydet damlama hortumu 20 metre', 'Garden hinzufügen: Tomaten kaufen',
         'Bahçeye ekle fideleri al', 'bahçe’ye ekle 🌱 fide al', "Bahçe'ye not al: İğde dik", 'BAHÇEYE EKLE ILIK SU', 'bunu bahçeye ekle: ot yol', 'şunu eve kaydet, priz bozuk', 'ot yol bunları bahçeye ekle', 'ot yol, şunu bahçeye yaz!', 'Ev: al', 'Ev: süt al', 'Ev, süt al',
         'Bahçeyi ekle, Damlama hortumu al', 'Arabayı ekle. Sileceği değiştir', 'Yeni evi ekle: perde ölçüsü 240', 'Bahçeyi ekle, havuzu çıkar, bunu eve yaz', 'Bahçeyi ekle listeye', 'Bahçeyi ekledim, sıra evde', 'Bahçeyi sula, sonra arabayı yıka', 'Evi ekle']
    H = [[KONU[a][d] for a in KONU] for d in DILLER]
    o = [ornek(f'tr{k}', dict(t=t, konular=K, hazir=[], dil='tr'), dict(sonuc=acik_soz(t, K))) for k, t in enumerate(T)]
    o += [ornek(f'bos{k}', dict(t=t, konular=[], hazir=H[0], dil='tr'), dict(sonuc=acik_soz(t, [], H[0]))) for k, t in enumerate([*T[:12], 'Alışverişe ekle, süt ve ekmek', 'Okul, spor, alışveriş derken yoruldum', 'Spor, koşu ayakkabısı', 'Spor: koşu ayakkabısı', 'İşe ekle toplantı saatini sor', 'Aile ve arkadaşlara ekle: annemi ara'])]
    for d, L in dict(en=['Add to {a}: call them', 'Add this to my {a} buy one', '{a}: call them', '{a}, call them', 'Call them, add it to {a}', 'Save under {a} the blue one', 'I love {a} and rain', '{a} is over'], de=['{a}: morgen anrufen', 'Zu {a} hinzufügen: anrufen', 'in {a} eintragen, blau', 'Blau nehmen, das in {a} eintragen', '{a} ist vorbei', '{a}, morgen anrufen'],
                       es=['Añade a {a}: llamar', 'apunta esto en {a} llamar', '{a}: llamar mañana', 'guarda en la {a} una azul', 'me gusta {a}'], fr=['Ajoute à {a}: appeler', 'ajoute ceci dans ma {a} une bleue', '{a}: appeler demain', 'note en {a} une bleue', 'j’aime {a}']).items():
        h = H[DILLER.index(d)]
        for k, t in enumerate(L):
            for ek, kon, haz in ((f'{d}{k}a', [h[k % 16], h[(k + 5) % 16]], []), (f'{d}{k}h', [], h)):
                m = t.format(a=h[k % 16])
                o.append(ornek(ek, dict(t=m, konular=kon, hazir=haz, dil=d), dict(sonuc=acik_soz(m, kon, haz))))
    yaz('acik_soz.json', o)


def yazi_():
    T = ['', 'süt al.', 'süt al. Ekmek al.', '  ... iğne al', 'istanbul', 'Altyazı M.K.', 'altyazı m.k', 'İzlediğiniz için teşekkürler.', 'İzlediğiniz için teşekkür ederim. Abone olmayı unutmayın.', 'Abone olmayı unutmayın', 'Ablam izlediğiniz için teşekkürler dedi', 'Thank you for watching!', 'Thanks for watching.', 'Untertitel der Amara.org-Community',
         'Sous-titres réalisés par la communauté d’Amara.org', 'Subtítulos realizados por la comunidad de Amara.org', 'marketten süt al marketten süt al marketten süt al', 'çok çok çok iyi', 'Yarın annemi ara. Yarın annemi ara. Yarın annemi ara. Sonra çık.', 'Misola süt al', 'Misola, süt al', 'Misola’ya ekle süt', "Misola'ya bak", 'Missola süt al', 'Mi sola süt al',
         'misal süt al', 'Mesela süt al', 'Misola', 'Misola Misola süt al', 'Hey Misola süt al', 'mola ver', 'Sola dön', 'misolar süt', 'Visual studyo aç', 'visual studyo ve Visual Studyo', 'python python’u sil', 'ığdır yolu', 'i', 'İ', 'ı', 'éclair acheter', 'ñu ver', 'ß', 'ﬁlm', '😀 gül', '1. süt', '?!', '.', 'a.', 'Dr. Ali gelsin.']
    D = {'Visual studyo': 'Visual Studio', 'python': 'Python', 'süt': 'Süt', 'ğ': 'g', 'C++': 'C artı artı', 'annemi ara': 'annemi arayacağım'}
    o = []
    for k, t in enumerate([*T, *metinler(150, 2)]):
        dil, du = ('tr', *DILLER)[k % 6], D if k % 2 == 0 or k < len(T) else {}
        o.append(ornek(f'y{k}', dict(t=t, dil=dil, duzeltme=[[a, b] for a, b in du.items()]), dict(kalip=yazi.kalip(t), duzelt=yazi.Yazi.duzelt(SimpleNamespace(ayar={'duzelt': du}), t, dil), basHarf=yazi.bas_harf(t, dil), adAt=yazi.ad_at(t, dil))))
    yaz('yazi.json', o)
    C = [('süt al', 'süt al'), ('damlama borusu al', 'damlama boruyu al'), ('Tuna hanımı ara', 'Tülay hanımı ara'), ('visual studyo aç', 'Visual Studio aç'), ('a b c d', 'x y z q'), ('bir iki üç', 'bir üç'), ('bir üç', 'bir iki üç'), ('mirket al', 'market al'), ('mirket, al', 'market, al'), ('pithon kur dejango kur', 'python kur django kur'),
         ('bir yanlis iki yanlis uc yanlis', 'bir yanlış iki yanliz uç yanlıs'), ('', 'süt'), ('süt', ''), ('İzmir yolu', 'izmir yolu'), ('Kemal beye sor', 'Kemâl beye sor'), ('sahne beş', 'sahne altı'), ('kara deniz turu', 'Karadeniz turu'), ('ab cd', 'abcd'), ('“tırnak” içi', '“tırnaq” içi')]
    r = random.Random(3)
    for t in metinler(60, 4):
        w = t.split()
        i = r.randrange(len(w))
        x = list(w[i])
        x[r.randrange(len(x))] = r.choice('aeiouklmn')
        C.append((t, ' '.join([*w[:i], ''.join(x), *w[i + 1:]])))
    yaz('kelime_farki.json', [ornek(f'k{i}', dict(eski=a, yeni=b), dict(ciftler=yazi.kelime_farki(a, b))) for i, (a, b) in enumerate(C)])


def parca():
    from tokenizers import Tokenizer
    T = Tokenizer.from_file(str(ANLAM / 'tokenizer.json'))
    T.no_padding()
    G, r = gunluk(), random.Random(5)
    L = [('gun', m) for d in DILLER for m in r.sample(G[d], min(len(G[d]), 110))]
    L += [('uni', t) for t in TUHAF]
    L += [('uni', unicodedata.normalize(f, t)) for f in ('NFD', 'NFKD', 'NFC') for t in TUHAF[:40]]
    for _ in range(100):                                # noktalama, boşluk, satır sonu
        w = r.choice(G[r.choice(DILLER)]).split()
        L.append(('nok', ''.join(a + r.choice(['  ', '\n', '\t', '. ', ', ', '... ', '?! ', ' - ', '; ', ' ']) for a in w)))
    alan = [(0x1F300, 0x1FAFF), (0x4E00, 0x9FFF), (0x20, 0x24F), (0x370, 0x5FF), (0x2000, 0x2BFF), (0xAC00, 0xD7A3), (0x10000, 0x1056F), (0xFB00, 0xFFEF), (0x300, 0x36F), (0x900, 0xDFF)]
    for k in range(150):                                # rastgele kod noktaları
        a = alan[k % len(alan)]
        L.append(('ras', ''.join(chr(r.randint(*(a if r.random() < .6 else (0x61, 0x7a)))) for _ in range(r.randint(1, 24)))))
    uzun = ' '.join(G['tr'])
    k = 200
    while len(T.encode(uzun[:k]).ids) < 258:            # 254-257 parça sınırı
        k += 1
        if len(T.encode(uzun[:k]).ids) >= 250:
            L.append(('sin', uzun[:k]))
    L += [('uzn', uzun[a:a + 3000]) for a in range(0, 40000, 2000)]
    E = Tokenizer.from_file(str(ANLAM / 'tokenizer.json'))
    E.no_padding()
    E.enable_truncation(256)
    yaz('parca.json', [ornek(f'{g}{i}', dict(t=t), dict(normal=E.normalizer.normalize_str(t), ids=E.encode(t).ids, sorguIds=E.encode('query: ' + t).ids)) for i, (g, t) in enumerate(dict.fromkeys(L)) if not any(0xD800 <= ord(c) < 0xE000 for c in t)])


def sesler():
    r, o = np.random.default_rng(6), []
    for k in range(80):
        n = [512, 512, 1600, 4096, 95, 96, 97, 8000][k % 8]
        t, g = np.arange(n) / 16000, 10 ** (-r.uniform(0, 4))
        x = (np.sin(2 * np.pi * r.uniform(80, 900) * t) * .7 + r.normal(0, .3, n)) * g * (np.sin(np.pi * t * r.uniform(1, 9)) ** 2 if k % 3 else 1)
        p = (np.clip(x, -1, 1) * 32767).astype('<i2') if k % 16 else np.zeros(n, '<i2')
        f = p.astype(np.float32) / 32768
        o.append(ornek(f's{k}', dict(pcm=base64.b64encode(p.tobytes()).decode(), hiz=16000, kanal=1), dict(db=ses.db(f), gurluk=ses.gurluk(f), dalga=ses.dalga(f))))
    yaz('ses.json', o)
    o = []
    for k in range(60):
        L = [(float(r.uniform(-90, -5)), float(r.choice([0., .02, .049, .05, .3, .59, .6, .8, 1.]))) for _ in range([0, 3, 8, 30, 120][k % 5])]
        s, od = ses.duzey(L)
        o.append(ornek(f'd{k}', dict(olcumler=L), dict(soz=s, oda=od, yorum=ses.yorum(s, od))))
    for k, (s, od) in enumerate([(None, None), (None, -60), (-54.9, None), (-55, None), (-55.1, None), (-48, -58), (-48.1, -58), (-50, -60.1), (-30, -38), (-30, -37.9), (-30, None), (-20, -80)]):
        o.append(ornek(f'yorum{k}', dict(soz=s, oda=od), dict(yorum=ses.yorum(s, od))))
    yaz('duzey.json', o)


# ---- konu

class Model:
    """Anlam'ın yerine: yönler önceden hesaplanmış, model yüklenmez."""
    def __init__(s, yonler=None):
        s.y, s.surum, s.hepsi = {}, 0, yonler or {}

    def bul(s, t, bekle=True):
        return s.hepsi.get(oz(t))


class Sahte:
    """Defter'in konu bulmaya bakan yüzü."""
    def __init__(s, adlar, notlar):
        s.adlar, s.notlar, s.surum = adlar, notlar, 1

    def hepsi(s):
        return s.notlar

    def konular(s):
        return [dict(ad=a) for a in s.adlar] + [dict(ad=KUTU)]

    def bekleyen(s):
        return [(i, m, []) for i, k, m in s.notlar if k == KUTU]


def yonler(T):
    """{öz: yön}. Bir kez hesaplanan yönler geçici klasörde saklanır."""
    depo = Path(tempfile.gettempdir()) / 'misola-referans-yonler.npz'
    Y = {}
    if depo.is_file():
        z = np.load(depo)
        Y = {bytes(a): v for a, v in zip(z['a'], z['v'])}
    T = list({oz(t): t for t in T if t.strip()}.values())
    eksik = [t for t in T if oz(t) not in Y]
    if eksik:
        A = Anlam(Path(tempfile.gettempdir()), ANLAM)
        if not A.var:
            raise SystemExit(f'Anlam modeli yok: {ANLAM}')
        Y.update({oz(t): v for t, v in zip(eksik, A.yon(eksik))})
        np.savez(depo, a=np.array([np.frombuffer(a, np.uint8) for a in Y]), v=np.array([*Y.values()], np.float32))
    return {oz(t): Y[oz(t)] for t in T}


def konu_halleri():
    """konu.json girdileri: (ad, girdi)."""
    r, o = random.Random(7), []
    kisi, egitim = oku('kisi'), [n for n in oku('egitim') if n['d'] == 'tr']
    S = [n for f in ('sinav', 'sozlu', 'son', 'kor', 'urun', 'hayat') for n in oku(f)]
    tr = [n['m'] for n in S if n['d'] == 'tr']

    def notlar(L):
        return [[hashlib.sha256(f'{i}|{k}|{m}'.encode()).hexdigest()[:20], k, m] for i, (k, m) in enumerate(L)]

    def ekle(ad, adlar, L, t, dil='tr', acma=(), haric=None, yon=True):
        o.append((ad, dict(adlar=adlar, notlar=notlar(L), dil=dil, acma=list(acma), haric=haric or {}, t=t, yonler=yon)))
    for k in range(80):                                 # yalnız kelime: anlam modeli yok
        p = kisi[k % len(kisi)]
        N = [n for n in p['notlar'] if n['konu'] != '?']
        i = r.randrange(4, len(N))
        ekle(f'kelime{k}', sorted({n['konu'] for n in N}), [(n['konu'], n['metin']) for n in N[:i]], N[i]['metin'], p['dil'], yon=False)
    for k in range(60):                                 # hiç konu yok
        n = S[r.randrange(len(S))]
        ekle(f'bos{k}', [], [(KUTU, r.choice(tr)) for _ in range(k % 4)], n['m'], n['d'], acma=['araba', 'alisveris'] if k % 5 == 0 else ())
    AD = {a: b['tr'] for a, b in KONU.items()}
    for k in range(60):                                 # günlük konular açık, yanında kendi adlandırdığı
        kod = r.sample([a for a in AD], r.randint(1, 6))
        L = [(AD[a], n['m']) for a in kod for n in r.sample([q for q in egitim if q['k'] == a], r.randint(0, 5))]
        p = kisi[k % 3]
        if k % 2:
            L += [(n['konu'], n['metin']) for n in p['notlar'][:r.randint(5, 40)] if n['konu'] != '?']
        ekle(f'gunluk{k}', list(dict.fromkeys([*(AD[a] for a in kod), *(a for a, _ in L)])), L + [(KUTU, r.choice(tr)) for _ in range(6)], r.choice(tr))
    for k in range(40):                                 # reddedilmiş, kapatılmış, ortak ad
        kod = r.sample([a for a in AD if a != 'kultur'], 3)
        adlar = [*(AD[a] for a in kod), 'Film', 'Kitap'] if k % 2 else [AD[a] for a in kod]
        L = [(AD[a], n['m']) for a in kod for n in r.sample([q for q in egitim if q['k'] == a], 3)] + ([('Film', 'Yeni çıkan filmi izle'), ('Kitap', 'Romanı bitir')] if k % 2 else [])
        t = r.choice([q for q in egitim if q['k'] in (*kod, 'kultur', 'fikir')])['m']
        L += [(KUTU, r.choice(tr)) for _ in range(5)]
        ekle(f'ret{k}', adlar, L, t, DILLER[k % 5], acma=r.sample(list(AD), 5), haric={notlar(L)[-1][0]: [r.choice(adlar)], 'bu': [r.choice([*adlar, AD['kultur'], AD['fikir']])]})
    for k in range(40):                                 # eşit puanlar, tek ortak kelime, aynı notlar
        w = r.sample(['damlama', 'boru', 'perde', 'kapı', 'kredi', 'sunum', 'kablo', 'bilet'], 4)
        ekle(f'esit{k}', ['Bir', 'İki', 'Üç'][:2 + k % 2], [('Bir', f'{w[0]} {w[1]}'), ('İki', f'{w[0]} {w[1]}' if k % 3 else f'{w[2]} {w[3]}'), ('Bir', w[2]), ('İki', w[2])][:2 + k % 3], ' '.join(r.sample(w, 1 + k % 3)), yon=bool(k % 2))
    for k in range(20):                                 # yönlerin bir kısmı eksik
        p = kisi[k % 3]
        N = [n for n in p['notlar'] if n['konu'] != '?'][:30]
        g = dict(adlar=sorted({n['konu'] for n in N}), notlar=notlar([(n['konu'], n['metin']) for n in N[:-1]]), dil='tr', acma=[], haric={}, t=N[-1]['metin'], yonler=True)
        g['yonsuz'] = [q[2] for q in g['notlar'][::3]] + ([g['adlar'][0]] if k % 4 == 0 else [])
        o.append((f'eksik{k}', g))
    return o


def konu_():
    o = []
    H = konu_halleri()
    Y = yonler([m for _, g in H if g['yonler'] for m in (g['t'], *g['adlar'], *(q[2] for q in g['notlar']))])
    for ad, g in H:
        yok = {oz(m) for m in g.get('yonsuz', ())}
        A = Model({a: v for a, v in Y.items() if a not in yok}) if g['yonler'] else None
        if A:                                           # yazının kendisi daha işlenmemiş: yönü ancak sorulunca bulunur
            A.y = {oz(m): A.hepsi[oz(m)] for m in (*g['adlar'], *(q[2] for q in g['notlar'])) if oz(m) in A.hepsi}
        D = Sahte(g['adlar'], [tuple(q) for q in g['notlar']])
        y = Yer(D, A, dil=lambda: g['dil'])
        y.acma = lambda: g['acma']
        r = y.bul(g['t'])
        v = A and A.bul(g['t'])
        sira = y.karar(g['t'], v)
        o.append(ornek(ad, g, dict(puan=[[a, b, c, d] for a, b, c, d in y.puan(g['t'])], sira=[[a, b] for a, b in sira[0]], kararKonu=sira[1], bul=r, oner=y.oner(g['t'], g['haric'].get('bu', ())),
                       bekleyen={a: y.bekleyen(a, g['haric']) for a in (*g['adlar'][:3], *(['Alışveriş'] if 'Alışveriş' not in g['adlar'] else []))}, yakin=y.yakin(g['notlar'][-1][0]) if g['notlar'] else [])))
    yaz('konu.json', o)
    return Y


def hazir_():
    S = [n for f in ('sinav', 'sozlu', 'son', 'kor', 'urun') for n in oku(f)]
    r = random.Random(8)
    T = list(dict.fromkeys([*(n['m'] for n in r.sample(S, 300)), 'Süt', 'ab', '12 34', 'Straße École', '日本語のメモ', 'x_y kablo', 'KABLO kablo Kablo', '😀', 'sileceğin egzozun', 'on2üç']))
    Y, H = yonler(T), Hazir()
    yaz('hazir.json', [ornek(f'h{k}', dict(t=t), dict(izler=izler(t), pay=H.pay(Y[oz(t)], t).tolist(), sira=[a for a, _ in H.puan(Y[oz(t)], t)])) for k, t in enumerate(T)], sinif=H.sira, adlar=H.ad)
    return Y


def sinavlar():
    """Gerçek konu sınavlarındaki bütün kararlar."""
    D, K = oku('kisi'), []
    Y = yonler([t for p in D for n in p['notlar'] for t in (n['metin'], n['konu'])])
    M = Model(Y)
    M.y = Y
    for i, p in enumerate(D):
        adlar, a = sorted({n['konu'] for n in p['notlar']} - {'?'}), []
        k, v, g = Yer(None, None), Yer(None, M), []
        for n in p['notlar']:
            k.kur(g, adlar)
            v.kur(g, adlar)
            (k1, _, o1), (k2, _, o2) = k.yerlestir(n['metin'], None), v.yerlestir(n['metin'], Y[oz(n['metin'])])
            a.append(dict(metin=n['metin'], gercek=n['konu'], kelime=dict(konu=k1, oner=o1), anlam=dict(konu=k2, oner=o2)))
            if n['konu'] != '?':
                g.append((n['konu'], n['metin']))
        K.append(dict(kisi=p['kisi'], dil=p['dil'], bolum='ayar' if i in (0, 3) else 'sinav', adlar=adlar, adimlar=a))
    yaz('sinav_konu.json', None, kisiler=K)
    E = [n for n in oku('egitim') if n['d'] == 'tr']
    AD = {b['tr']: a for a, b in KONU.items()}
    gun = lambda ad, n: [(ad, q['m']) for q in E if q['k'] == AD[ad]][-n:]
    kisi = [(n['konu'], n['metin']) for n in D[0]['notlar'] if n['konu'] != '?']
    HAL = {'hiç konu yok': [], 'yalnız Araba': gun('Araba', 3), 'Araba, Alışveriş, Aile, Teknoloji': [q for k in ('Araba', 'Alışveriş', 'Aile ve arkadaşlar', 'Teknoloji') for q in gun(k, 3)],
           'on günlük konu': [q for k in [*AD][:10] for q in gun(k, 5)], 'kendi adlarıyla sekiz konu': kisi + gun('Araba', 4)}
    S = [n for f in ('sozlu', 'sinav', 'son', 'kor', 'urun') for n in oku(f)]
    Z = yonler([*(m for q in HAL.values() for k, n in q for m in (k, n)), *(n['m'] for n in S)])
    M = Model(Z)
    M.y = Z
    H = []
    for ad, g in HAL.items():
        for d in DILLER if not g else ('tr',):
            y = Yer(None, M, dil=lambda: d)
            adlar = sorted({k for k, _ in g})
            y.kur(g, adlar)
            r = []
            for n in S:
                if n['d'] == d:
                    konu_, _, on = y.yerlestir(n['m'], Z[oz(n['m'])])
                    r.append(dict(metin=n['m'], k=n['k'], k2=n.get('k2'), konu=konu_, oner=on))
            H.append(dict(ad=ad if d == 'tr' else f'{ad} ({d})', dil=d, adlar=adlar, ornekler=g, sonuclar=r))
    yaz('sinav_oneri.json', None, haller=H)
    return Y | Z


def anlam_():
    from tokenizers import Tokenizer
    T = Tokenizer.from_file(str(ANLAM / 'tokenizer.json'))
    T.no_padding()
    T.enable_truncation(256)
    L = [t for t in dict.fromkeys([*metinler(80, 9), *[q for q in TUHAF if q.strip()][:30]])]
    yaz('anlam.json', [ornek(f'a{i}', dict(t=t), dict(sorguIds=T.encode('query: ' + t).ids)) for i, t in enumerate(L)])
    return yonler(L)


# ---- defter

class Saat:
    def __init__(s, an=1_790_000_000.):
        s.an = an

    def __call__(s):
        return s.an


def yeni_defter(saat, ad='pc'):
    k = Path(tempfile.mkdtemp(prefix='misola-ref-'))
    d = Defter(k / 'n', k / 'v', ad, saat)
    d.db.execute('pragma synchronous=off')
    return d


def sadenot(n):
    return {a: n[a] for a in ('id', 'konu', 'renk', 'metin', 'tarih', 'dalga', 'sure', 'neden', 'oner', 'kusku', 'kaynak', 'cakisma', 'sil')}


def defter_():
    from misola.defter import Degismis
    o, G = [], gunluk()['tr']
    for k in range(100):
        r, saat = random.Random(100 + k), Saat()
        d, idler, adimlar, sonuclar = yeni_defter(saat), [], [], []
        konular = r.sample(['Bahçe', 'bahçe', 'Yeni ev', 'Araba', 'Kısa film', 'CON', 'İşler', 'isler'], 5)
        for j in range(r.randint(6, 26)):
            saat.an += r.choice([.001, 5, 3600, 86400])
            tur = r.choices(['ekle', 'duzenle', 'tasi', 'sil', 'geriAl', 'birlestir', 'adlandir', 'konuAc', 'ara', 'toplu'], [9, 4, 5, 3, 5, 1, 1, 1, 1, 1])[0] if idler else 'ekle'
            a = dict(is_=tur, an=round(saat.an * 1000))
            if tur == 'ekle':
                i = hashlib.sha256(f'{k}|{j}'.encode()).hexdigest()[:20]
                a.update(id=i, metin=r.choice(G) + r.choice(['', ' ', '\n']), tarih=time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(saat.an + 10800)) + '+03:00', konu=r.choice([None, *konular]), neden=r.choice([None, {'tur': 'söyledin'}, {'tur': 'benzer', 'sozler': ['boru']}, {'tur': 'anlasilmadi', 'tahmin': 'boru al', 'sebep': 'kisik'}]),
                         oner=r.choice([None, ['Bahçe'], []]), kusku=r.choice([[], [['boru', 'soru']]]), dalga=r.choice([None, [1, 2, 3]]), sure=r.choice([None, 3.25]), kaynak=r.choice(['ses', 'yazi', 'kurtarıldı']))
                f = lambda: d.ekle(a['metin'], a['konu'], a['tarih'], i, **{q: a[q] for q in ('neden', 'oner', 'kusku', 'dalga', 'sure', 'kaynak')})
                idler.append(i)
            elif tur == 'duzenle':
                i = r.choice(idler)
                a.update(id=i, metin=r.choice([r.choice(G), d.not_(i)['metin'], ' ']), eski=r.random() < .15)
                f = lambda: d.duzenle(i, a['metin'], onceki='başka yazı' if a['eski'] else None)
            elif tur in ('tasi', 'toplu'):
                L = r.sample(idler, min(len(idler), 1 if tur == 'tasi' else r.randint(2, 4)))
                a.update(is_='tasi', idler=L, konu=r.choice([*konular, KUTU]), secilen=L[:1] if tur == 'toplu' else None)
                f = lambda: d.tasi(L, a['konu'], secilen=a['secilen'])
            elif tur == 'sil':
                L = r.sample(idler, min(len(idler), r.randint(1, 2)))
                a.update(idler=L)
                f = lambda: d.sil(L)
            elif tur == 'geriAl':
                f = d.geri_al
            elif tur in ('birlestir', 'adlandir'):
                x, y = r.sample(konular, 2)
                a.update({'birlestir': dict(kaynak=x, hedef=y), 'adlandir': dict(eski=x, yeni=y)}[tur])
                f = lambda: getattr(d, tur)(x, y)
            elif tur == 'konuAc':
                a.update(konu=r.choice(konular))
                f = lambda: d.konu_ac(a['konu'])
            else:
                a.update(metin=' '.join(w[:4] for w in r.choice(G).split()[:2]))
                f = lambda: [n['id'] for n in d.notlar(ara=a['metin'])]
            try:
                s = dict(deger=f())
            except (ValueError, Degismis, KeyError) as e:
                s = dict(hata={'ValueError': 'gecersiz', 'Degismis': 'degismis', 'KeyError': 'bulunamadi'}[type(e).__name__])
            adimlar.append(a)
            sonuclar.append(s | dict(konular=[[q['ad'], q['sayi'], q['renk']] for q in d.konular()], yerler={i: [n['konu'], n['sil'], n['metin'], n['neden'] and n['neden']['tur']] for i in idler for n in (d.not_(i),)}))
        gun = time.strftime('%Y-%m-%d', time.gmtime(saat.an + 10800))
        o.append(ornek(f'd{k}', dict(cihaz='pc', adimlar=adimlar, gun=gun), dict(adimlar=sonuclar, notlar=[sadenot(q) for q in d.notlar()], konular=d.konular(gun), gecmis=[[q['tur'], json.loads(q['veri'])] for q in d.db.execute('select tur, veri from gecmis order by no')],
                       durumlar=[d.durum(i) | dict(mc='pc', yc='pc', mv={'pc': sum(d.durum(i)['mv'].values())}, yv={'pc': sum(d.durum(i)['yv'].values())}, sg={'pc': sum(d.durum(i)['sg'].values())} if d.durum(i)['sg'] else {}) for i in idler])))
        d.kapat()
    yaz('defter.json', o)
    N = [sadenot(q) | dict(metin=m) for m, q in zip(['# Başlık\nyazı', '**kalın** `kod`', 'a/b: c?', '...', '😀 😀', 'CON', 'x' * 200, 'tek', 'çok satır\n\n\nson', '[bağ](x) > alıntı #etiket', *metinler(50, 11)], [q for w in o for q in w['beklenen']['notlar']] )]
    from misola.defter import datetime as dt
    s = SimpleNamespace(kok=Path('Z:/olmayan'))
    yaz('govde.json', [ornek(f'g{i}', dict({'not': n}), dict(govde=Defter._govde(None, n), dosyaAdi=Defter._yeni_yol(s, n).name)) for i, n in enumerate([*N, *(n | dict(cakisma='ab' * 10, tarih='2026-01-02T03:04:05-05:00') for n in N[:10])])])


def birles_ornek(k):
    """Üç cihaz rastgele yazar, siler, taşır ve birbirinin hâlini rastgele sırayla alır. Son cihaza gelenler kaydedilir.
    250 ve sonrasında silinenlerin yazısı da arada temizlenir."""
    G, r, saat, temiz = gunluk()['tr'], random.Random(900 + k), Saat(), k >= 250
    D = [yeni_defter(saat, a) for a in ('pc', 'mac', 'tel')]
    for j in range(r.randint(4, 14)):
        saat.an += r.choice([0, .001, 60, 7200]) * r.choice([1, 1, -1])
        d = r.choice(D[:2] if k % 3 else D)
        var = [q['id'] for q in d.db.execute('select id from nt')]
        tur = r.choices(['ekle', 'duzenle', 'tasi', 'sil', 'geriAl', 'ver', 'temizle'], [.3, 3, 4, 5, 1, 6, 4] if temiz else [1, 5, 3, 2, 1, 6, 0])[0] if var else 'ekle'
        if tur == 'ekle':
            i = hashlib.sha256(f'b{k}|{j}'.encode()).hexdigest()[:20]
            d.ekle(r.choice(G), r.choice([None, 'Bahçe', 'Araba']), f'2026-12-{1 + j:02d}T10:00:00+03:00', i, kaynak='ses')
        elif tur == 'temizle':
            d.bakim(-1)
        elif tur == 'ver':
            e = r.choice(D)
            if e is not d:
                for i in r.sample(var, len(var)):
                    e.birles(json.loads(json.dumps(d.durum(i))))
        else:
            i = r.choice(var)
            try:
                dict(duzenle=lambda: d.duzenle(i, r.choice(G)), tasi=lambda: d.tasi(i, r.choice(['Bahçe', 'Araba', 'Ev', KUTU])), sil=lambda: d.sil(i), geriAl=lambda: d.geri_al())[tur]()
            except Exception:
                pass
    al = [json.loads(json.dumps(d.durum(q['id']))) for d in D for q in d.db.execute('select id from nt order by id')]
    if k % 5 == 0:                                      # aynı hâl yeniden gelir
        al += r.sample(al, min(3, len(al)))
    r.shuffle(al)
    h, deg = yeni_defter(saat, 'hedef'), []
    for u in al:
        deg.append(h.birles(json.loads(json.dumps(u))))
    hep = [q['id'] for q in h.db.execute('select id from nt order by id')]
    o = ornek(f'b{k}', dict(gelenler=al), dict(degisen=deg, son=[h.durum(i) for i in hep], sira=[q['id'] for q in h.db.execute('select id from sira order by no')], konular=[[q['ad'], q['sayi'], q['renk']] for q in h.konular()]))
    for d in (*D, h):
        d.kapat()
    return o


def birles_():
    with ProcessPoolExecutor(6) as p:
        o = list(p.map(birles_ornek, range(500), chunksize=20))
    yaz('birles.json', o)
    iyi, L = o[0]['beklenen']['son'][0], []
    for ad, ek in [('iyi', {}), *((f'{a}-{i}', {a: b}) for a, B in dict(id=['', 'xyz', 'A' * 20, 'ab' * 20, 5, '../../x'], metin=[None, 5, ''], tarih=['dün', '', None, '2026-12-29', '2026-12-29T10:00:00', '2026-13-01T00:00:00+03:00'], mv=[None, [], {'pc': -1}, {'pc': 1.5}, {'pc': 'x'}, {'pc': True}, {'pc': 2 ** 70}],
                                   mz=[-1, 1.5, None, 'x', 2 ** 63, 2 ** 53], sil=[2, None, True, 'x'], konu=['', None, 'a/b', '..'], renk=['kırmızı', None, 5], dalga=[[1, 'x'], 'x', [1] * 500, [101], None], cakisma=['x', None, 'ab' * 10], sg=[None, {'pc': 0}], sure=['x', -1, None, 2.5], kaynak=[5, None]).items() for i, b in enumerate(B))]:
        u = {**iyi, **ek}
        try:
            _temiz(json.loads(json.dumps(u)))
            r = True
        except Exception:
            r = False
        L.append(ornek(ad, dict(u=u), dict(gecerli=r)))
    yaz('durum.json', L)


def yonler_bin(Y):
    g = b''.join(a + np.asarray(v, '<f4').tobytes() for a, v in sorted(Y.items()))
    b = b'MYON' + u32(1, len(Y), 384) + g
    (REF / 'yonler.bin').write_bytes(b)
    print('yonler.bin', len(Y), len(b))


def manifest():
    import onnxruntime, platform, tokenizers
    h = lambda y: dict(sha256=hashlib.sha256(y.read_bytes()).hexdigest(), bayt=y.stat().st_size)
    m = dict(surum=1, misola=SURUM, python=platform.python_version(), numpy=np.__version__, tokenizers=tokenizers.__version__, onnxruntime=onnxruntime.__version__, unicode=unicodedata.unidata_version,
             kaynaklar={y.name: h(y) for y in (ANLAM / 'tokenizer.json', ANLAM / 'model_int8.onnx', KOK / 'anlam/konular.npz')}, dosyalar={y.name: h(y) for y in (VERI / 'parca.bin', VERI / 'konular.bin', REF / 'yonler.bin')})
    (REF / 'manifest.json').write_text(json.dumps(m, indent=1, ensure_ascii=False), 'utf-8', newline='\n')


PARCA = dict(ikili=lambda: (konular_bin(), parca_bin(), harf_ts()), temel=temel, acik=acik, yazi=yazi_, parca=parca, ses=sesler, defter=defter_, birles=birles_)
YONLU = dict(konu=konu_, hazir=hazir_, sinav=sinavlar, anlam=anlam_)

if __name__ == '__main__':
    sec = sys.argv[1:] or [*PARCA, 'yonlu']
    for a in sec:
        if a != 'yonlu':
            PARCA[a]()
    if 'yonlu' in sec:
        Y = {}
        for f in YONLU.values():
            Y |= f()
        yonler_bin(Y)
        manifest()
