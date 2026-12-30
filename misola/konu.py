"""Not hangi konuya ait? Kullanıcı konuyu açıkça söylediyse orası. Söylemediyse iki kanıta bakılır: ortak kelimeler ve anlam yakınlığı.
İkisi aynı konuyu göstermezse not yerleştirilmez. Anlam modeli hazır değilse tek ortak kelime de yetmez: 'kahve arabası' araba notu değildir.
Emin olunmayan not yerleştirilmez, en çok iki öneriyle Gelen Kutusu'nda bekler; benzediği konu yoksa öneri de yapılmaz. Kullanıcının her taşıması bir sonraki karara örnek olur.
Hazır günlük konu (hazir.py) daha açılmamışsa önerilir, kullanıcı basınca açılır; not açıkça oraya aitse Misola kendisi açar."""
import collections, math, re, threading, unicodedata
import numpy as np

from .anlam import oz
from .defter import KUTU, SESTE, kat
from .hazir import KONU, Hazir
from .yazi import bas_harf

BOS = set('''acaba ama ancak artik asla aslinda ayni bana bazi belki ben beni benim ben bir biraz biri birkac bizim boyle bu buna bunu bunun bunlar burada cok cunku daha dahi de degil diye dolayi en fakat gene gibi gore hala hangi hem hemen hep hepsi her icin ile ilgili ise iste kadar kendi kez ki kim lazim mi mu ne neden nasil o olan olarak oldu olsa olsun olacak olur ona once onu onun onlar orada oyle pek sadece sanki sen sey seyi simdi sonra sana su suna sunu tam tekrar tum uzere var ve veya ya yani yine yok yoksa zaten gerek gerekiyor falan filan unutma unutmayayim bugun yarin dun hafta aksam sabah gun saat ay yil bakayim alayim olabilir istiyorum lazim yapayim bakmam edeyim gelsin kalsin guzel iyi yeni eski ilk son iki uc dort bes
about after again all also and any are because been before but can could did does for from get had has have her him his how into its just like make maybe more must need needs new not now off one only our out over really remember should some that the their them then there these they thing this those through too two under until very want was way were what when where which while who will with would you your today tomorrow tonight week morning next last first try ask check don
aber alle als also am an auch auf aus bei bis bitte da dann das dass dem den der des die dies diese diesen doch ein eine einem einen einer erst es fur ganz gut haben hat heute hier ich ihr im immer in ist ja jetzt kann kein keine konnen lieber mal man mehr mein meine mit morgen muss mussen nach nicht noch nur oder ohne schon sehr sich sie sind so soll sollte sollten uber um und uns unser vom von vor war was weil wenn werden wie wieder wir wird wo woche zu zum zur zwei vielleicht unbedingt nachste letzte einfach beim etwas
algo antes aqui asi cada como con cual cuando dar del desde despues donde dos ella entre era esa ese eso esta este esto hacer hasta hay las los mas mejor mucho muy nada nos otra otro para pero poco por porque puede que quiero ser sin sobre solo son tambien tengo tiene todo una uno voy hoy manana semana
alors apres aussi autre avant avec bien cela ces cette chez comme dans des deux donc elle encore est etre fait faire faut fois ici jour leur les mais meme mes moi mon notre nous par pas peu plus pour quand que qui sans ses son sont sur tout tous tres une vous demain semaine'''.split())
# Komut sözleri. 'Yaz' mevsim, 'koy' da gerçek bir iş olabilir ('Arabaya koy şemsiyeyi'): bunlar ancak noktalama ya da 'bunu' ile komut sayılır.
EKLE = r'(?:ekle(?:yin|sene|yelim|r misin|yebilir misin)?|kaydet|not (?:al|et))'
YERI = r" (?:konusuna|notlarina|listesine|klasorune)"
SONEK = r"(?:'?[yn]?[ae])"
BELIRT = r"(?:'?[yn]?[iu])"                           # küçük model 'Bahçeye ekle' yerine 'Bahçeyi ekle' yazabiliyor
AD_AGIRLIK, KOK = 2., 4
# Her konuda geçen işler ('alacağım', 'değiştireceğim') konuyu göstermez. Sayılsaydı bir araba notundaki 'alacağım', market notunu arabaya çekerdi.
IS = re.compile(r'(?:al|yap|et|ed|ol|git|gid|gel|ver|bak|koy|at|kal|sor|bul|gor|yaz|ekle|dusun|unut|hatirla|degis|degistir|iste|basla|bit|bitir|hallet|halled|cikar|cikart|getir|gotur|goster|kullan|soyle|konus|gonder|birak|dene)'
                r'(?:[iu]?l)?m?(?:y?[aeiu]?c[ae][kgm]\w*|[iuae]?yor\w*|[ae]?m[ae]li\w*|m[ae]li\w*|[ae]y[iu]m|[ae]lim|[dt][iu][mk]?|s[iu]n|m[ae](?:[kym]\w{0,3})?|m[iu]s\w*)$')
BOS |= set('buy change bring take send call tell finish start kaufen wechseln holen bringen anrufen comprar cambiar llamar acheter changer appeler'.split())


def ozellik(t):
    """Yazının sade kökleri: 'sulamayı', 'sulama' aynı sayılsın diye kelimenin başı alınır."""
    o = []
    for w in re.findall(r'[^\W_]+', kat(t).replace('’', "'")):
        if len(w) >= 3 and w not in BOS and not w.isdigit() and not IS.match(w):
            o.append(w[:KOK])
    return o


def _iz(t):
    """kat() ile aynı sadeleştirme, ama her harfin asıl yazıdaki yerini de verir."""
    h, y = [], []
    for i, c in enumerate(t):
        for q in unicodedata.normalize('NFKD', c.lower().replace('ı', 'i').replace('ß', 'ss').replace('’', "'")):
            if not unicodedata.combining(q):
                h.append(q)
                y.append(i)
    return ''.join(h), y + [len(t)]


def acik_soz(t, konular, hazir=()):
    """'Bahçeye ekle: ...', 'Bahçe: ...', '... bunu Bahçe'ye yaz'. Dönen: (konu, komutu çıkmış yazı) ya da None.
    'Bahçeyi ekle' ancak ardından duraklama gelirse ve başka açık söz yoksa komuttur.
    hazir: daha açılmamış konular. Bunlarda virgül yetmez, 'ekle' ya da iki nokta gerekir."""
    h, y = _iz(t)
    for ad in sorted([*konular, *hazir], key=len, reverse=True):
        a = re.escape(_iz(ad)[0])
        yer = rf"{a}(?:{SONEK}?{YERI}|{SONEK})"
        m = re.match(rf"(?:(?:bunu |sunu )?{yer} {EKLE}(?!\w)|bunu {yer} yaz(?!\w)|{yer} yaz(?=\s*[:;,.])|{a}{YERI} (?:yaz|koy)(?!\w)"
                     rf"|(?:add|save|note|anade|apunta|guarda|ajoute) (?:this |it |esto |ceci )?(?:to|in|under|a|en|dans)(?: the| my| la| el| le| mi| mon| ma)? {a}(?!\w)"
                     rf"|(?:zu[mr]? |in )?{a} (?:hinzufugen|eintragen|notieren)(?=\s*[:;,.])"
                     rf"|{a}(?=\s*{':' if len(ad) < 4 or ad in hazir else '(?::|,(?!(?: [^ ,]+){1,2},))'}))\s*[:;,.!-]*\s*", h)
        if m and len(h) - m.end() > 3:
            return ad, t[y[m.end()]:]
        m = re.search(rf"[\s,.;:-]*(?:\b(?:bunu|bunlari|sunu|onu) {yer} (?:{EKLE}|yaz)|\b(?:add|save|note) (?:this|it|that) (?:to|in|under)(?: the| my)? {a}|\b(?:das|dies) (?:zu[mr]?|in|bei) {a} (?:hinzufugen|eintragen|notieren))\s*[.!]*$", h)
        if m and m.start() > 3:
            return ad, t[:y[m.start()]]
    for ad in sorted([*konular, *hazir], key=len, reverse=True):
        m = re.match(rf"{re.escape(_iz(ad)[0])}{BELIRT} ekle\s*[:;,.][:;,.!-]*\s*", h)
        if m and len(h) - m.end() > 3:
            return ad, t[y[m.end()]:]
    return None


def _bir(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


class Yer:
    ESIK, FARK = .8, 2.                                 # testler/sinav_konu.py ile seçildi
    AGIRLIK = np.array([1.7, .65, 3.05, 5.02, .24, -5.22])        # testler/konu_agirlik.py öğretir

    ONER, IKINCI, KOY, ONAY, YOK = .4, .2, .9, .6, .5   # hazır konu (testler/sinav_oneri.py ile seçildi): önermek için, yanına ikinci olarak eklemek için, kendiliğinden koymak ya da açmak için, ortak kelimeyle koymayı onaylamak için gereken güven
    BENZER, YAKIN, YER = .15, .4, .2                    # kullanıcının konusu: önermek için, konusuz görünen notta önermek için, ortak kelimesi olanı yerleştirmek için gereken güven
    PAY, ORTAK = .15, .3                                # kendi adıyla açılmış konudaki notların en az bu kadarı o günlük konudan olmalı: yerleştirmek için, onun yerine geçmek için

    def __init__(s, defter, anlam=None, dil=lambda: 'tr'):
        s.defter, s.anlam, s.surum, s.k = defter, anlam, None, threading.RLock()      # model yüklenirken kilit tutulmaz, ekran beklemez
        s.hazir, s.dil, s.paylar = Hazir(), dil, {}
        s.acma = lambda: ()                             # kullanıcının kapattığı günlük konular: bunlar kendiliğinden açılmaz, yalnız önerilir

    def _notlar(s):
        return [q for q in s.defter.hepsi() if q[2] not in SESTE]

    def yazilar(s):
        """Anlamı hesaplanacak yazılar."""
        return [m for _, _, m in s._notlar()] + [k['ad'] for k in s.defter.konular() if k['ad'] != KUTU]

    def _kur(s):
        simdi = s.defter.surum, s.anlam and s.anlam.surum
        if s.surum != simdi:
            s.kur([(k, m) for _, k, m in s._notlar() if k != KUTU], [k['ad'] for k in s.defter.konular() if k['ad'] != KUTU])
            s.surum = simdi
        return s.icerik

    def kur(s, ornek, adlar):
        s.anahtar, s.ortakli = {}, set()                # {hazır konu: kullanıcının o konu için açtığı}, birden çok konusu olanlar ('Film' ile 'Kitap')
        for a in adlar:
            if kat(a) in s.hazir.ad:
                q = s.hazir.ad[kat(a)]
                if s.anahtar.setdefault(q, a) != a:
                    s.ortakli.add(q)
        s.kendi = sum(kat(a) not in s.hazir.ad for a in adlar)          # kendi işine göre açtığı konular: 'Bisiklet', 'Kısa film'
        s.adlar, s.n, s.f, s.df = adlar, collections.Counter(), {a: collections.Counter() for a in adlar}, collections.Counter()
        for k, m in ornek:
            if k in s.f:
                s.n[k] += 1
                s.f[k].update(set(ozellik(m)))
        for a in adlar:
            s.f[a].update({w: AD_AGIRLIK for w in ozellik(a)})
        for a in adlar:
            s.df.update(s.f[a].keys())
        s.sozluk = max(50, len(s.df))
        s.top = {a: sum(s.f[a].values()) for a in adlar}
        s.icerik = hash((tuple(adlar), tuple(ornek), s._merkez(ornek)))

    def _merkez(s, ornek):
        """Her konunun adının yönü, notlarının ortak yönü ve hazır konulara nasıl dağıldığı. Dönen: yönü bilinen not sayısı."""
        s.yon = None
        Y = s.anlam.y if s.anlam else {}
        A = [Y.get(oz(a)) for a in s.adlar]
        if not s.adlar or s.hazir.W is None or any(a is None for a in A):
            return
        A = _bir(np.array(A, np.float64) - s.hazir.orta)
        T, D, n, yer = A.copy(), np.array([s._pay(a) for a in s.adlar]), np.ones(len(A)), {a: i for i, a in enumerate(s.adlar)}
        L = [(yer[k], m) for k, m in ornek if k in yer and oz(m) in Y]
        if L:
            i = np.array([k for k, _ in L])
            np.add.at(T, i, _bir(np.array([Y[oz(m)] for _, m in L], np.float64) - s.hazir.orta))
            np.add.at(D, i, np.array([s._pay(m) for _, m in L]))
            np.add.at(n, i, 1)
        s.yon = A, _bir(T), np.sqrt(D / n[:, None])
        return len(L)

    def _pay(s, m):
        k = oz(m)
        if k not in s.paylar:
            if len(s.paylar) > 20000:
                s.paylar.clear()
            s.paylar[k] = s.hazir.pay(s.anlam.y[k], m)
        return s.paylar[k]

    def olcu(s, t, v, P):
        """Notun kendi konularına benzerliği, konu başına: adına, ortak kelimelere, notlarına ve hazır konulardaki dağılımına göre."""
        ad, merkez, dagilim = s.yon
        def fark(x):                                    # en yakın öteki konudan ne kadar iyi
            u = np.sort(x)[-2:]
            return x - np.where(x == u[-1], u[0], u[-1]) if len(x) > 1 else x
        K, v = {p[0]: min(3., p[2]) for p in P}, v - s.hazir.orta
        pay, v = np.sqrt(s.hazir.pay(v + s.hazir.orta, t)), _bir(v)
        u = dagilim @ pay
        return np.stack([ad @ v, np.array([K.get(a, 0.) for a in s.adlar]), fark(merkez @ v), u, fark(u)], 1)

    def benzer(s, t, v, P):
        """[(konu, güven)] en benzeyenden başlayarak."""
        g = 1 / (1 + np.exp(-(s.olcu(t, v, P) @ s.AGIRLIK[:-1] + s.AGIRLIK[-1])))
        return sorted(zip(s.adlar, g.tolist()), key=lambda q: -q[1])

    def karar(s, t, v=None):
        """v: yazının yönü. Dönen: [(konu, güven)] en uygunu önce, yerleştirilecek konu ya da None, eşleşen kökler."""
        P = s.puan(t)
        ilk = P[0] if P and P[0][1] >= s.ESIK and P[0][2] >= s.FARK else None
        if v is None or s.yon is None:                                 # yalnız kelimeler
            return [(p[0], s.YAKIN) for p in P if p[2] > 0], ilk and ilk[0], ilk[3] if ilk else []
        sira = s.benzer(t, v, P)
        if ilk and ilk[0] == sira[0][0] and sira[0][1] >= s.YER:      # yerleştirmek için ikisi de aynı konuyu göstermeli; anlam tek başına yanlış yere koyabiliyor
            return sira, ilk[0], ilk[3]
        return sira, None, []

    def puan(s, t):
        """Kelimelere göre [(konu, olasılık, kanıt gücü, eşleşen kökler)] en iyiden başlayarak."""
        w = sorted(set(ozellik(t)))
        bilinen = [x for x in w if x in s.df]
        if not bilinen or not s.adlar:
            return []
        L, K = {}, {}
        for a in s.adlar:
            L[a] = .3 * math.log(s.n[a] + 1) + sum(math.log((s.f[a][x] + .25) / (s.top[a] + .25 * s.sozluk)) for x in bilinen)
            es = [x for x in bilinen if s.f[a][x]]
            K[a] = max([0.] + [s.f[a][x] for x in es]) + len(es) - 1, es      # tek bir ortak kelime tek notta geçmişse yetmez
        ust = max(L.values())
        P = {a: math.exp(v - ust) for a, v in L.items()}
        z = sum(P.values())
        return sorted(((a, P[a] / z, *K[a]) for a in s.adlar), key=lambda q: -q[1])

    def hazirla(s):
        """Değişen notları arkada işler, ekran sonra beklemesin. Dönen: önerilerin dayandığı bilginin özeti; değişmedikçe öneriler de değişmez."""
        with s.k:
            return s._kur()

    def oner(s, metin, haric=()):
        """En çok iki öneri. haric: kullanıcının bu notu geri çıkardığı konular."""
        v = s.anlam and s.anlam.bul(metin, False)
        with s.k:
            s._kur()
            return s._iki(s.karar(metin, v)[0], haric, s.hazir.puan(v, metin))

    def _iki(s, sira, haric=(), hazir=()):
        """En çok iki öneri. Açıkça belliyse ikincisi yalnız kafa karıştırır."""
        L = s._aday(sira, haric, hazir)
        return [a for a, _ in L[:1 if L and L[0][1] >= s.KOY else 2]]

    def _aday(s, sira, haric=(), hazir=()):
        """[(konu, güven)] en uygunu önce. Kanıtı olmayan konu aday değildir, yanlış öneri boş yerden kötüdür. Hazır konu daha açılmamış olsa da adaydır."""
        yok = bool(hazir) and hazir[0][0] == 'yok' and hazir[0][1] >= s.YOK                # duygu, rastgele söz
        gunluk = {b for a, b in s.anahtar.items() if a not in s.ortakli} if hazir else ()  # kullanıcının açtığı günlük konuda söz hazır tanıyıcınındır
        L, h = [(a, g) for a, g in sira if a not in gunluk and g >= (s.YAKIN if yok else s.BENZER)], [q for q in hazir if q[0] != 'yok']
        if h and h[0][1] >= s.ONER and not yok:         # belirgin günlük konu varsa açık olanlardan biri de yanına gelebilir
            L += [(s._hazir_ad(a), p) for a, p in h if a not in s.ortakli and p >= (s.IKINCI if a in s.anahtar else s.ONER)]
            for a, p in h:                              # 'Kısa film' konusu varken 'Film ve kitap' açtırılmaz: o günlük konunun notlarını toplayan kendi konusu öne geçer
                b = next((b for b, _ in L if b not in haric and s._payi(b, a) >= s.ORTAK), None) if a not in s.anahtar and p >= s.ONER else None
                if b:
                    L = [(b, max(p, dict(L)[b])), *((c, g) for c, g in L if c not in (b, s._hazir_ad(a)))]
        return sorted((q for q in L if q[0] not in haric), key=lambda q: -q[1])

    def _payi(s, konu, a):
        """Kullanıcının konusundaki notların ne kadarı a günlük konusundan."""
        return float(s.yon[2][s.adlar.index(konu)][s.hazir.sira.index(a)] ** 2) if s.yon and konu in s.adlar else 0.

    def _hazir_ad(s, a):
        return s.anahtar.get(a) or KONU[a].get(s.dil(), KONU[a]['tr'])

    def bekleyen(s, konu, haric=None):
        """Konu yeni açıldı: Gelen Kutusu'nda bekleyenlerden kesin oraya ait olanlar. haric: {not: kullanıcının onu geri çıkardığı konular}."""
        return [i for i, m, _ in s.defter.bekleyen() if m not in SESTE and konu not in (haric or {}).get(i, ()) and s.bul(m, bekle=False)['konu'] == konu]

    def yerlestir(s, metin, v):
        """Dönen: konu ya da None, eşleşen kökler, öneriler."""
        sira, konu, kok = s.karar(metin, v)
        h = s.hazir.puan(v, metin)
        emin = h[0][0] if h and h[0][1] >= s.KOY and h[0][0] != 'yok' else None
        if konu and (not s._onay(konu, dict(h), h[0]) if h else len(kok) < 2):
            konu = None
        if konu is None and emin and emin not in s.ortakli:
            a, P = s.anahtar.get(emin), [p for p in s.puan(metin) if p[2] > 0]
            if a and (not P or P[0][0] == a or P[0][2] < s.FARK):                   # günlük konu, kullanıcıda açık ve başka konuyla ortak kelimesi yok
                konu, kok = a, P[0][3] if P else []
            elif not a and s.kendi <= len(s.anahtar) and (s.yon or not s.kendi) and emin not in s.acma() and all(p[2] < s.FARK for p in P) and [b for b, _ in s._aday(sira, (), h)] == [s._hazir_ad(emin)]:
                konu, kok = s._hazir_ad(emin), []       # daha açılmamış: Misola açar. Not kullanıcının bir konusuna da benziyorsa ya da konuların çoğunu kendisi adlandırdıysa açmaz, önerir
        return konu, kok, [] if konu else s._iki(sira, (), h)

    def _onay(s, konu, H, ilk):
        """Ortak kelime tesadüf olabilir: 'kahve arabası' araba notu değildir. Günlük konuda hazır tanıyıcı da aynı şeyi söylemeli;
        kullanıcının kendi adıyla açtığı konuda, not belirgin bir günlük konudansa o konuda böyle notlar bulunmalı."""
        a = s.hazir.ad.get(kat(konu))
        if a:
            return H[a] >= (s.KOY if s.yon is None else s.ONAY)
        return s.yon is not None and (ilk[1] < s.ONAY or s._payi(konu, ilk[0]) >= s.PAY)

    def bul(s, metin, bekle=True):
        """Notu yerleştirir. Dönen: metin, konu (None ise Gelen Kutusu), neden, öneriler. bekle=False: anlam modeli hazır değilse kelimelerle yetinir."""
        with s.k:
            s._kur()
            a = acik_soz(metin, s.adlar, [s._hazir_ad(q) for q in KONU if q not in s.anahtar])
        if a:
            m = a[1].strip()
            return dict(metin=bas_harf(m), konu=a[0], neden=dict(tur='söyledin'), oner=None)
        v = s.anlam and s.anlam.bul(metin, bekle)
        with s.k:
            s._kur()
            konu, kok, oner = s.yerlestir(metin, v)
        if konu:
            return dict(metin=metin, konu=konu, neden=dict(tur='benzer', sozler=s._sozler(metin, kok)), oner=None)
        return dict(metin=metin, konu=None, neden=None, oner=oner)

    @staticmethod
    def _sozler(metin, kokler):
        o = []
        for w in re.findall(r'[^\W_]+', metin):
            if kat(w)[:KOK] in kokler and w.lower() not in o:
                o.append(w.lower())
        return o[:3]

    def yakin(s, i, n=2):
        """Bu notla ilgili eski notlar."""
        T = s._notlar()
        df = collections.Counter(x for _, _, m in T for x in set(ozellik(m)))
        N = len(T)

        def v(m):
            q = {x: math.log(1 + N / df[x]) for x in set(ozellik(m)) if df[x]}
            b = math.sqrt(sum(a * a for a in q.values())) or 1
            return {x: a / b for x, a in q.items()}
        bu = next((v(m) for j, _, m in T if j == i), {})
        P = sorted(((sum(a * u.get(x, 0) for x, a in bu.items()), j) for j, _, m in T if j != i for u in (v(m),)), reverse=True)
        return [j for p, j in P[:n] if p >= .16]
