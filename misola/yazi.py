"""Konuşmayı yazıya çevirir ve düzeltir. Motor `motor` klasöründe durur."""
import collections, ctypes, difflib, gc, importlib.util, os, re, sys, threading, time, types
from pathlib import Path
import numpy as np

from .ayar import KOK, KURULU, MAGAZA, bellek, hata_yaz
from .defter import kat

# faster_whisper av'yi içe aktarır, ancak yalnız dosya çözerken kullanır. Misola hep NumPy dizisi verir.
if 'av' not in sys.modules and importlib.util.find_spec('av') is None:
    sys.modules['av'] = types.ModuleType('av')

MOTOR = Path(os.environ.get('MISOLA_MOTOR') or KOK / 'motor')
# Whisper'ın sessizlikte uydurduğu bilinen cümleler. Yalnız yazının tamamı buysa atılır: 'Abone olmayı unutma' gerçek bir not olabilir.
UYDURMA = '|'.join((
    r'(ceviri ve )?altyazi(lar)?( m k)?', r'izlediginiz icin (cok )?tesekkur(ler)?( ederim| ederiz| ediyorum)?', r'bir sonraki videoda (gorusmek uzere|gorusuruz)( hosca ?kal(in)?)?',
    r'(kanal\w+ )?abone ol(un|mayi( \w+){0,6} unutmayin)', r'(bu )?videoyu begen\w*( \w+){0,6} unutmayin',
    r'(thanks|thank you)( so much| very much)? for watching( this video)?', r'please( like and)? subscribe( to (my|our|the) channel)?', r'subtitles?( made)? by the amara org community',
    r'untertitel (der amara org community|im auftrag des zdf.{0,24}|von stephanie geiges)', r'vielen dank fur( ?s| das) zuschauen',
    r'sous titres realises (par|para) la communaute d amara org', r'sous titrage (societe radio canada|st 501)', r'merci d avoir regarde (cette |la )?video',
    r'subtitulos( realizados)? por la comunidad de amara org', r'gracias por ver( el| este)? video'))
UYDURMA = re.compile(f'(?:{UYDURMA})(?: (?:{UYDURMA}))*')      # aynı cümle art arda da gelebiliyor

# Kısır döngü: aynı söz arka arkaya en az üç kez
TEKRAR = re.compile(r'\b(\w[^.!?]{7,}?)(?:[\s,.;!?]+\1){2,}', re.I)


KART = ('cublasLt64_12.dll', 'cublas64_12.dll')          # sırası önemli: ikincisi birincisini ister


def kart_yukle(kutu):
    """Mağaza paketinde Windows kitaplıkları PATH'te aramaz. Tam yoluyla yüklenince ctranslate2 onları hazır bulur.
    Kitaplıklar pakette herkese gelir; NVIDIA sürücüsü olmayan bilgisayarda hiç yüklenmez."""
    try:
        for y in ('nvcuda.dll', *(str(kutu / ad) for ad in KART)):
            ctypes.WinDLL(y)
        return True
    except OSError:
        return False


class Yazi:
    BEKLE = 600                                         # sn. Kullanılmayınca model bellekten iner

    def __init__(s, ayar, tut=lambda: False):
        s.ayar, s.tut, s.d, s.k, s.son = ayar, tut, None, threading.RLock(), time.monotonic()
        s.kucuk, s.takili, s.hk = None, None, threading.Lock()          # ada bakan küçük model, yalnız ekran kartı yokken

    def hazirla(s):
        with s.k:
            s.son = time.monotonic()
            if s.d is None:
                if str(MOTOR) not in sys.path:
                    sys.path.insert(0, str(MOTOR))
                    for d in () if MAGAZA else (MOTOR / 'nvidia' if KURULU else Path(sys.prefix) / 'Lib/site-packages/nvidia').glob('*/bin'):     # ekran kartı kitaplıkları
                        os.add_dll_directory(str(d))
                        os.environ['PATH'] = str(d) + os.pathsep + os.environ['PATH']
                import duy
                cekirdek = os.cpu_count() or 4
                buyuk = (duy.MODEL / 'model.bin').is_file()
                guclu = bellek() >= 15 and cekirdek >= 8
                duy.KUCUK = duy.MODEL if buyuk and guclu else duy.MODELLER / 'whisper-small'
                # Kurulumdan sonra takılan kart için model veya kitaplıklar inmemiş olabilir.
                kutu = MOTOR / 'nvidia/cublas/bin'
                kart = buyuk and (not KURULU or all((kutu / ad).is_file() for ad in KART))
                if kart and MAGAZA:
                    kart = kart_yukle(kutu)
                s.d = duy.Duy(cihaz='auto' if kart else 'cpu', is_parcacigi=max(4, min(8, cekirdek // 2)))
            return s.d

    @property
    def hizli(s):
        return s.d is not None and s.d.cihaz == 'cuda'

    def isit(s):
        """Ekran kartı boştayken yavaşlıyor. Konuşma sürerken uyandırılır."""
        s.hazirla()
        with s.k:
            s.d.coz(np.zeros(8000, np.float32), 'tr', '')

    def bosalt(s):
        with s.k:
            if s.d is not None and not s.tut() and time.monotonic() - s.son > s.BEKLE:
                s.d = s.kucuk = None
                gc.collect()

    def coz(s, ses, ara=False, sozluk=None, adli=False):
        """adli: seste 'Misola' da geçiyor. Model adı tanımadığı için başka söz uyduruyordu, burada nasıl yazıldığı söylenir."""
        with s.k:
            d, dil = s.hazirla(), s.ayar['dil']
            def cevir(ipucu):
                return d.coz(ses.astype(np.float32), None if dil == 'oto' else dil, ', '.join(s.ayar['sozluk'][-60:]) if sozluk is None else sozluk, ipucu, hizli=ara)
            ipucu = 'Misola, Misola,' if adli else ''
            r = cevir(ipucu)
            if adli and dongu(r['metin']):              # ipucu, adı birkaç kez söyleyende modeli tekrara sokabiliyor
                ipucu, r = '', cevir('')
            s.son = time.monotonic()
        return {**r, 'ipucu': ipucu}

    def emin(s, ses, r):
        """Yazılan, söylenen mi? Model aynı sesi beş ayrı biçimde yazar: anladıysa hepsi aynı çıkar, anlamadıysa her biri başka bir cümledir.
        Dönen: anlaşıldı mı, emin olunmayan sözler [[söz, öbür seçenek]]. Sınırlar testler/dene_emin.py ile seçildi."""
        t, g = r['metin'], r['guven']
        if not t or len(ses) > 28 * 16000:              # uzun bölümde tek bir uyum ölçüsü bir şey söylemez
            return bool(t) and g >= -.5, []
        with s.k:
            L = s._tahminler(ses.astype(np.float32), 5, r['dil'] or 'tr', r.get('ipucu', ''), ', '.join(s.ayar['sozluk'][-60:])) if s.hizli else []
            s.son = time.monotonic()
        if not L:                                       # işlemcide beş tahmin çok sürer, elde yalnız modelin kendi güveni var
            return g >= -.5, []
        L = [q for q in L if not kalip(q)]              # beş tahminden biri çoğu zaman ezber cümledir, doğru yazının puanını düşürmesin
        if len(L) < 2:
            return False, []
        kelime, harf = uyum(t, L)
        if len(t.split()) < 4:
            return g >= -.8 and harf >= .7, []
        return g >= -.8 and kelime >= (.65 if g >= -.45 else .88), kuskulu(t, L)

    AD_SINIR = dict(guclu=-9., hafif=-11.)              # adın bu seste söylenmiş olma puanı (log olasılık); günlük konuşma -15'in altında kalıyor

    def ad_var(s, ses):
        """İkinci kontrol: bu seste Misola deniyor mu? Ad sözlükte olmadığı için yazıya bakılmaz ('Bir selam', 'İnşallah' çıkıyor),
        adın kendisi sese karşı puanlanır. Ekran kartı yoksa küçük model bakar: güçlü model işlemcide 7 saniye sürüyor."""
        x = np.concatenate([ses * (.5 / max(1e-3, float(np.abs(ses).max()))), np.zeros(3200, np.float32)]).astype(np.float32)
        d, s.son = s.d or s.hazirla(), time.monotonic()
        p, hal = None, 'guclu'
        if d.cihaz == 'cuda' and s.k.acquire(timeout=2):                # kart önceki notla uğraşıyorsa uzun beklenmez
            try:
                p = s._kartta(lambda: ad_puani(d.m, x, 3000))
            finally:
                s.k.release()
        if p is None:
            p, hal = ad_puani(s._hafif(), x, 1500), 'hafif'
        var = p > s.AD_SINIR[hal]
        print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} ad: {'duydu' if var else 'duymadı'} ({hal} {p:.1f})", file=sys.stderr)      # boşuna açılırsa nedeni buradan bulunur; söylenen yazılmaz
        return var

    def ada_hazirlan(s):
        """Küçük model gerekecekse ilk seslenişte beklenmesin."""
        if not s.hizli:
            s._hafif()

    def _hafif(s):
        with s.hk:
            if s.kucuk is None:
                from faster_whisper import WhisperModel
                s.kucuk = WhisperModel(str(Path(os.environ.get('MISOLA_MODELLER') or MOTOR / 'modeller') / 'whisper-small'), device='cpu', compute_type='int8', cpu_threads=min(6, max(2, (os.cpu_count() or 4) // 2)), local_files_only=True)
            return s.kucuk

    def _kartta(s, f):
        """Ekran kartı takılırsa beklemez, None döner. Takılı iş bitene dek üstüne yenisi yığılmaz."""
        if s.takili and not s.takili.is_set():
            return None
        r, bitti = [], threading.Event()

        def is_():
            try:
                r.append(f())
            except Exception:
                hata_yaz()
            bitti.set()
        threading.Thread(target=is_, daemon=True).start()
        s.takili = None if bitti.wait(3) else bitti
        return r[0] if s.takili is None and r else None

    def _tahminler(s, x, n, dil='tr', ipucu='', sozluk=''):
        """Modelin en olası n yazısı. Takılırsa boş döner."""
        m = s.hazirla().m
        if m is None:
            return []

        def bak():
            from faster_whisper.tokenizer import Tokenizer
            k = Tokenizer(m.hf_tokenizer, True, task='transcribe', language=dil)
            bas, e = m.get_prompt(k, k.encode(' ' + ipucu) if ipucu else [], without_timestamps=True, hotwords=sozluk or None), m.encode(pencere(m, np.concatenate([x, np.zeros(3200, np.float32)]))[0])
            return [k.decode(q) for q in m.model.generate(e, [bas], beam_size=n, num_hypotheses=n, max_length=len(bas) + min(220, 24 + len(x) * 14 // 16000))[0].sequences_ids]
        return s._kartta(bak) or []

    def duzelt(s, t, dil='tr'):
        t = re.sub(r'\s+', ' ', t).strip()
        t = TEKRAR.sub(r'\1', t)
        if kalip(t):
            return ''
        for a, b in s.ayar['duzelt'].items():
            t = re.sub(rf'(?<!\w){re.escape(a)}(?!\w)', lambda m, b=b: b, t, flags=re.I)
        return bas_harf(t, dil)


def pencere(m, x, en=3000):
    """Sesin modele giden hâli ve içinde kaç karenin gerçekten ses olduğu."""
    f = m.feature_extractor(x)[:, :en]
    return np.pad(f, ((0, 0), (0, en - f.shape[1]))).astype(np.float32), f.shape[1] // 2


def ad_puani(m, x, en):
    """Bu seste 'Misola' denmiş olmasının log olasılığı."""
    from faster_whisper.tokenizer import Tokenizer
    k = Tokenizer(m.hf_tokenizer, True, task='transcribe', language='tr')
    f, kare = pencere(m, x, en)
    e = m.encode(f)
    return max(float(np.log(np.maximum(1e-9, m.model.align(e, list(k.sot_sequence), [k.encode(a)], kare)[0].text_token_probs)).sum()) for a in (' Misola', ' Misala'))


def kalip(t):
    return bool(UYDURMA.fullmatch(re.sub(r'\W+', ' ', kat(t)).strip()))


def uyum(t, L):
    """Yazı ile öteki tahminlerin ortak kelime oranı ve harf benzerliği, 0 ile 1 arası."""
    a, h = set(re.findall(r'\w+', kat(t))), re.sub(r'\W', '', kat(t))
    B = [set(re.findall(r'\w+', kat(q))) for q in L]
    return (sum(len(a & b) / max(1, len(a | b)) for b in B) / len(B),
            sum(difflib.SequenceMatcher(None, h, re.sub(r'\W', '', kat(q)), autojunk=False).ratio() for q in L) / len(L))


def kuskulu(t, L):
    """Tahminlerin yarısından çoğunun başka duyduğu sözler. Dönen: [[söz, en çok duyulan öbür hâli ya da '']], en çok üç."""
    def ayir(q):
        w = re.findall(r"[^\W_]+(?:['’][^\W_]+)?", q)
        return w, [re.sub(r'\W', '', kat(x)) for x in w]
    (W, a), T = ayir(t), [ayir(q) for q in L]
    oy, es = np.zeros(len(a)), []
    for _, b in T:
        m = {}
        for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            m.update({i + k: j + k for k in range(n)})
        es.append(m)
        oy[list(m)] += 1
    o, i = [], 0
    while i < len(a):
        if oy[i] * 2 >= len(L):
            i += 1
            continue
        j = i
        while j < len(a) and oy[j] * 2 < len(L):
            j += 1
        say = collections.Counter()
        yazim = {}
        for (w, b), m in zip(T, es):                    # aynı boşluğa öteki tahminler ne yazmış
            x, y = m.get(i - 1, -1) + 1 if i else 0, m.get(j, len(b))
            if (i == 0 or i - 1 in m) and (j == len(a) or j in m) and 0 < y - x <= j - i + 2:
                q = ' '.join(b[x:y])
                say[q] += 1
                yazim.setdefault(q, ' '.join(w[x:y]))
        say.pop(' '.join(a[i:j]), None)
        ilk = say.most_common(1)
        o.append([' '.join(W[i:j]), yazim[ilk[0][0]] if ilk and ilk[0][1] >= 2 else ''])
        i = j
    return o[:3]


def bas_harf(t, dil='tr'):
    t = t.lstrip(' ,.;:!?-–…')
    if re.fullmatch(r'[^.!?…]+\.', t):                  # tek cümlelik notun sonunda nokta durmaz
        t = t[:-1]
    return ('İ' if dil == 'tr' and t[0] == 'i' else t[0].upper()) + t[1:] if t else ''


def ad_yeri(t, ilk=None, esik=.8):
    """Yazıda adın bittiği yer (karakter) ya da None. 'Mi sola', 'Missola' gibi yazımlar da sayılır."""
    w = [(m.end(), re.sub(r'(.)\1+', r'\1', re.sub(r'[^a-z]', '', kat(m.group())).replace('z', 's'))) for m in re.finditer(r"[^\W\d_]+", t)][:ilk]

    def benzer(x):
        return difflib.SequenceMatcher(None, x, 'misola', autojunk=False).ratio() >= esik
    for i, (son, x) in enumerate(w):
        if benzer(x):
            return son
        if i + 1 < len(w) and benzer(x + w[i + 1][1]):
            return w[i + 1][0]
    return None


def dongu(t):
    """Ad yazıda birden çok yerde geçiyor ya da aynı söz tekrarlanıyor mu? Baştaki 'Misola Misola' sayılmaz."""
    y = ad_yeri(t, 9, .82)
    return bool(TEKRAR.search(t)) or y is not None and ad_yeri(' '.join(t[y:].split()[1:]), None, .82) is not None


def ad_kes(t, dil='tr'):
    """'Misola, süt al' -> 'Süt al'. Adın önünde kalan söz de atılır, çünkü not addan sonra başlar."""
    y = ad_yeri(t, 9, .82)                              # 'mola' ve 'sola' ad değildir
    if y is None:                                       # ad başta ama yanlış yazılmış: 'Mesela arabaya ...', 'Sola arabaya ...'
        y = ad_yeri(t, 1, .66)
    return bas_harf(ad_at(re.sub(r"^['’]\w+", '', t[y:]).lstrip(' ,.;:!?-–…'), dil) if y is not None else t, dil)


def ad_at(t, dil='tr'):
    """Düğmeyle başlayan notta baştaki yalın 'Misola' seslenmedir, atılır. 'Misola'ya ekle' gibi ekli söz ve 'misal' kalır."""
    for n in (1, 2):
        y = ad_yeri(t, n)
        if y is not None and re.fullmatch(r'm?\w{4,5}a', re.sub(r'[^a-z]', '', kat(t[:y]))) and t[y:y + 1] not in ("'", '’'):
            return bas_harf(t[y:], dil)
    return t


def kelime_farki(eski, yeni):
    """Kullanıcı bir kelimeyi düzelttiyse (yanlış, doğru) çiftleri. Sözlüğe önerilir."""
    a, b = eski.split(), yeni.split()
    o = []
    for t, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if t == 'replace' and j - i <= 2 and m - k <= 2:
            x, y = (' '.join(q).strip('.,;:!?"“”()') for q in (a[i:j], b[k:m]))
            if x and y and kat(x) != kat(y) and len(y) > 2 and difflib.SequenceMatcher(None, kat(x), kat(y)).ratio() >= .5:
                o.append((x, y))
    return o if len(o) <= 2 else []
