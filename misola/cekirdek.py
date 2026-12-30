"""Arayüzsüz çekirdek: ses al, sonu bul, yazıya çevir, notu kaydet. Arayüz yalnız `olay` bildirimlerini dinler.

Söz kaybolmasın diye ses, kayıt sürerken diske yazılır ve ancak not dosyası yazıldıktan sonra silinir.
Program yarıda kapanırsa açılışta kalan ses yazıya çevrilir."""
import collections, queue, sys, threading, time, uuid
from datetime import datetime
from types import SimpleNamespace
import numpy as np

from . import ses as S, sistem
from .ayar import KOK, hata_yaz, yaz
from .defter import ANLAMADIM, SESTE
from .yazi import Yazi, ad_at, ad_kes

SUS, ERKEN, BOS, EN = 1.6, .55, 6.0, 600                # sn: bitiş sessizliği, ön çeviri, hiç konuşulmazsa, en uzun kayıt
BOLUM, PAY = 18, int(.4 * S.HIZ)                       # sn: bundan uzun sözde duraklama gelince o ana kadarki yazı kesinleşir
ONCE = int(1.7 * S.HIZ / S.BLOK)                        # blok: adı duyunca geriye dönük alınan ses
KUYRUK, ARA = int(.38 * S.HIZ), int(.3 * S.HIZ)         # adın sesi yakalandıktan en çok bu kadar sonra biter (ölçülen en geç .32 sn); addan sonraki duraklama
AZ = int(.2 * S.HIZ)                                    # bundan kısa ses söz sayılmaz


class Kayit:
    """tetik: `once` içinde adın yakalandığı örnek. Kullanıcı adı söyleyip durduysa adın sesi nota hiç girmez;
    durmadan devam ettiyse ad yazıdan kesilir."""
    def __init__(s, neden, klasor, once=None, tetik=None):
        s.id, s.neden, s.an = uuid.uuid4().hex[:20], neden, datetime.now().astimezone().isoformat(timespec='seconds')
        if once is not None and len(once) % S.BLOK:     # algılayıcı yalnız tam blok alır, artan baştan atılır
            once, tetik = once[len(once) % S.BLOK:], tetik and max(0, tetik - len(once) % S.BLOK)
        s.gur, s.kanit, s.son = [], [], None           # her bloğun gürlüğü ve konuşma olasılığı; bölümlerin ve son bölümün ne kadar anlaşıldığı
        s.p, s.n, s.algi, s.tetik = [], 0, S.Algi(), tetik
        s.adda, s.ad_son, s.sus = tetik is not None, None, 0     # yalnız ad mı duyuldu, ad nerede bitti, son sessizliğin başı
        s.bas_ses = s.son_ses = None                    # ilk ve son konuşmanın örnek numarası
        s.sozlu, s.surer = 0, False
        s.onceden, s.parca, s.tamam, s.dil = {}, [], 0, None   # {bitiş: yazı}, kesinleşen bölümler, nerede bittikleri
        s.yol = klasor / (s.id + ('.adli' if neden == 'ad' else '.pcm'))      # adlı seste addan öncesi de var: kurtarılırsa addan kesilir
        s.uyardi = False
        s.kilit, s.f, s.eksik = threading.Lock(), None, False
        try:
            klasor.mkdir(parents=True, exist_ok=True)
            s.f = open(s.yol, 'wb', buffering=0)
        except OSError:
            s.eksik = True
        for b in range(0, 0 if once is None else len(once), S.BLOK):
            s.ver(once[b:b + S.BLOK])
        s.on = s.n

    def _yaz(s, p):
        if s.f.write(ham(p)) != 2 * len(p):
            raise OSError('Ses yarım yazıldı')

    def ver(s, p):
        with s.kilit:
            if not s.eksik:
                try:
                    s._yaz(p)
                except OSError:
                    s.eksik = True
        s.p.append(p)
        s.n += len(p)
        q = s.algi(p)
        s.gur.append((S.db(p), q))
        s.surer = konusuyor(q, s.surer)
        if s.adda:
            s._ad(s.n - len(p))
        if s.surer and not s.adda:
            if s.bas_ses is None:
                s.bas_ses = s.n - len(p)
            s.son_ses = s.n
            s.sozlu += len(p)

    def _ad(s, b):
        """Adın sesi ile notun sözünü ayırır. b: bu parçanın başı."""
        if not s.surer:
            s.sus = b if s.sus is None else s.sus
            return
        if s.sus is not None and s.n > s.tetik and b - s.sus >= ARA and s.sus > s.tetik - ARA:
            s.adda, s.ad_son = False, s.sus             # ad, duraklama, şimdi söz
        elif s.n > s.tetik + KUYRUK:
            s.adda, s.bas_ses, s.sozlu = False, s.tetik, KUYRUK // 2      # durmadan konuşuyor
        s.sus = None

    def ses(s, bas=None, bit=None):
        a = np.concatenate(list(s.p)) if s.p else np.zeros(0, np.float32)
        return a[s.ilk() if bas is None else bas:bit]

    def ilk(s):
        if s.tetik is None:
            return max(0, (s.bas_ses or 0) - int(.4 * S.HIZ))
        return 0 if s.ad_son is None else max(s.ad_son + ARA // 3, s.bas_ses - ARA)

    @property
    def adli(s):
        """Çözülecek seste ad da var mı?"""
        return s.tetik is not None and s.ad_son is None and not s.tamam

    def kalan(s, bit=None):
        """Kesinleşen bölümlerden sonraki ses."""
        return s.ses(s.tamam or None, None if bit is None else bit + PAY)

    def _kapat(s):
        f, s.f = s.f, None
        if f:
            try:
                f.close()
            except OSError:
                s.eksik = True

    def kapat(s):
        with s.kilit:
            s._kapat()
            s.tamamla()

    def tamamla(s):
        if s.eksik and s.p:
            try:
                yaz(s.yol, ham(s.ses(0)))
                s.eksik = False
            except OSError:
                s.eksik = True


def konusuyor(q, surer):
    return q >= (.35 if surer else .5)


def kesinlestir(k):
    yol = k.yol.with_suffix('.adli')                    # içinde addan önceki ses de var: kurtarılırsa oradan kesilsin
    if k.yol.exists():
        k.yol.replace(yol)
    k.yol = yol


def ham(p):
    return (np.clip(p, -1, 1) * 32767).astype('<i2').tobytes()


def anlasildi(L):
    """Sözün yarısından çoğu anlaşıldı mı? L: her bölümün (süre, anlaşıldı) çifti."""
    return sum(n for n, e in L if e) * 2 > sum(n for n, _ in L)


class Deneme:
    """Mikrofon denemesi: hiçbir yere yazılmaz, sonucu söylenince ses bellekten gider."""
    def __init__(s):
        s.p, s.gur, s.algi, s.surer, s.sozlu, s.sus = [], [], S.Algi(), False, 0, 0

    def ver(s, p):
        """Dönen: deneme bitti mi."""
        q = s.algi(p)
        s.surer = konusuyor(q, s.surer)
        s.p.append(p)
        s.gur.append((S.db(p), q))
        s.sozlu += s.surer
        s.sus = 0 if s.surer else s.sus + 1
        sn = S.BLOK / S.HIZ
        return s.sozlu * sn >= .5 and s.sus * sn >= 1.2 or len(s.p) * sn >= (12 if s.sozlu * sn >= .5 else 7)


class Cekirdek:
    def __init__(s, ayar, defter, olay, yerlestir=None, kaynak=None):
        s.ayar, s.defter, s.olay = ayar, defter, olay
        s.yerlestir = yerlestir or (lambda metin: dict(metin=metin, konu=None, neden=None, oner=None))
        s.kaynak = kaynak or S.Mikrofon(ayar)
        s.yazi = Yazi(ayar, tut=lambda: s.dinliyor)
        s.q, s.is_, s.bak = queue.Queue(), queue.Queue(), queue.Queue()
        s.kayit, s.dinliyor, s.kulak, s.seviye = None, False, None, collections.deque([0.] * 128, 128)
        s.halka, s.no, s.bekleyen, s.sorulan, s.mik = collections.deque(), 0, None, {}, False
        s.suphe = []                                    # aynı söz iki kez sorulabiliyor, ikisi de bitene dek ses tutulur
        s.kopuk, s.gelen = None, 0.                     # mikrofon koptuysa ne zaman yeniden denenecek; son ses ne zaman geldi
        s.denenen = None                                # sesi yazıya çevrilen deneme
        s.deneme, s.mik_hal = None, None                # süren mikrofon denemesi; son sözün nasıl geldiği: 'iyi', 'kisik', 'gurultu'
        s.bellekte = {}
        s.klasor, s.dur = ayar.veri / 'kayit', threading.Event()
        s.olcu = {}                                     # denemeler için süreler
        s.ipler = [threading.Thread(target=f, daemon=True, name=f.__name__) for f in (s._dongu, s._isci, s._ara, s._adci)]

    # ---- dışarıdan

    def basla(s):
        kalan = list(s.klasor.glob('*'))
        for t in s.ipler:
            t.start()
        s.is_.put(('hazirla',))
        s.is_.put(('kurtar', kalan))
        if s.ayar['dinle']:
            s.dinle(True)

    def kapat(s):
        s._bekleme(True)
        s.bitir()
        s.q.put(('son',))
        for t, sn in zip(s.ipler, (5, 25, 5, 5)):          # önce ses döngüsü durur, sonra elindeki yazı biter
            if t.is_alive():
                t.join(sn)
            s.dur.set()
        s.kaynak.kapat()
        for k in list(s.bellekte.values()):
            k.tamamla()
            s._uyar(k)

    def dinle(s, acik):
        s._bekleme(not acik)
        s.q.put(('dinle', bool(acik)))

    def dene(s):
        """Mikrofonu dinler, sesin nasıl geldiğini ve ne duyduğunu `deneme` olayıyla söyler."""
        s._bekleme(False)
        s.q.put(('dene',))

    def dene_birak(s):
        s._bekleme(True)
        s.q.put(('dene_birak',))

    def kayda_basla(s, neden='tik'):
        s._bekleme(False)
        s.q.put(('basla', neden, None))

    def bitir(s):
        s.q.put(('bitir',))

    def vazgec(s):
        s._bekleme(True)
        s.q.put(('vazgec',))

    def _bekleme(s, birak):
        if hasattr(s.kaynak, 'vazgec'):
            s.kaynak.vazgec(birak)

    def dugme(s, neden):
        """Aynı tuş başlatır ve bitirir."""
        s.bitir() if s.kayit else s.kayda_basla(neden)

    def sakla(s, i, evet=True):
        """Adını duyduğundan emin olmadığı kayıt için kullanıcının kararı."""
        s.is_.put(('sakla', i, evet))

    # ---- ses döngüsü

    def _dongu(s):
        while True:
            try:
                x = s.q.get(timeout=1)
            except queue.Empty:
                x = None
            try:
                if isinstance(x, np.ndarray):
                    s.gelen = time.monotonic()
                    s._parca(x)
                    continue
                if x and x[0] == 'son':
                    return
                if x:
                    getattr(s, '_k_' + x[0])(*x[1:])
                if s.q.empty():                         # sık gelen komut bekçiyi geciktirmesin, sırada bekleyen ses de kopma sanılmasın
                    s._bekci()
            except Exception as e:
                hata_yaz()
                s.olay('hata', yazi=str(e) or 'Bir sorun çıktı')

    def _mikrofon(s, acik):
        if acik and not s.mik:
            try:
                s.kaynak.ac(s.q.put)
                s.mik, s.gelen = True, time.monotonic()
            except S.Vazgecildi:
                pass
            except OSError as e:
                s.olay('hata', yazi=str(e))
        elif not acik and s.mik:
            s.kaynak.kapat()
            s.mik = False
        return s.mik

    def _bekci(s):
        """Açık mikrofondan hiç ses gelmiyorsa (aygıt çıktı, bilgisayar uyudu) yeniden bağlanır. Bağlanamazsa beş saniyede bir dener."""
        if s.mik:
            if time.monotonic() - s.gelen < 5:
                return
            try:
                s.kaynak.kapat()
                s.kaynak.ac(s.q.put)
                s.gelen = time.monotonic()
                s._bosalt()                             # uykudan önceki söz uyanınca kayıt başlatmasın
            except OSError:
                s._k_mik_yok()
        elif s.kopuk and not s.ayar['dinle']:
            s.kopuk = None
        elif s.kopuk and time.monotonic() >= s.kopuk:
            try:
                s.kaynak.ac(s.q.put)
            except OSError:
                s.kopuk = time.monotonic() + 5
            else:
                s.mik, s.gelen = True, time.monotonic()
                s._k_dinle(True)

    def _k_mik_yok(s):
        s.kaynak.kapat()
        s.mik = False
        if s.dinliyor:
            s.dinliyor, s.kopuk = False, time.monotonic() + 5
            s.olay('dinliyor', acik=False)
        if s.deneme:
            s.deneme = None
            s.olay('deneme', hal='yok', metin='')
        s._k_bitir()
        s._bosalt()
        s.olay('hata', yazi='Mikrofon bağlantısı kesildi')

    def _bosalt(s):
        """Dinleme baştan başlar: önceki sese ait bekleyen şüphe geçersiz olur."""
        s.halka.clear()
        s.suphe.clear()
        s.bekleyen, s.no = None, s.no + 10 ** 6

    def _k_dinle(s, acik):
        if acik and s.kulak is None:
            ad = str(KOK / 'ad-duyma')
            if ad not in sys.path:
                sys.path.insert(0, ad)
            from dinle import Karar, Kulak
            from ozellik import Iz
            s.kulak = Kulak(Iz(ad + '/model'), Karar(ad + '/misola.npz'))
        s.dinliyor = acik and s._mikrofon(True)
        if not s.kayit and not s.dinliyor:
            s._mikrofon(False)
            if s.deneme:                                # mikrofon kapandı, deneme sürmez
                s.deneme = None
                s.olay('deneme', hal='', metin='')
        s._bosalt()
        s.kopuk = time.monotonic() + 5 if acik and not s.dinliyor else None      # mikrofon sonradan takılabilir
        s.olay('dinliyor', acik=s.dinliyor)
        if s.dinliyor:
            s.is_.put(('hazirla',))

    def _k_basla(s, neden, once, tetik=None):
        if s.kayit:
            return
        t = time.monotonic()
        s.deneme = s.denenen = None
        s.kayit = Kayit(neden, s.klasor, once, tetik)
        s.olay('basladi', id=s.kayit.id, neden=neden)
        s._uyar(s.kayit)
        if s.ayar['nota']:
            try:
                sistem.cal(S.mi_sol_la(s.ayar.veri / 'nota.wav'))
            except OSError:
                if not s.kayit.uyardi:
                    s.olay('hata', yazi='Başlangıç sesi çalınamadı')
        if not s._mikrofon(True):
            k, s.kayit = s.kayit, None
            k.kapat()
            k.yol.unlink(missing_ok=True)
            return s.olay('bos', neden='mikrofon')
        s.olcu['acilis'] = time.monotonic() - t
        s.is_.put(('isit',))

    def _k_bitir(s):
        k, s.kayit = s.kayit, None
        if not k:
            return
        k.kapat()
        s._uyar(k)
        mik = s.mik
        s.mik_hal = S.yorum(*S.duzey(k.gur)) or s.mik_hal
        if not s.dinliyor:
            s._mikrofon(False)
        s._bosalt()
        k.bitis = time.monotonic()
        if k.sozlu < AZ:
            k.yol.unlink(missing_ok=True)
            return s.olay('bos', id=k.id, neden='ses yok' if any(p.any() for p in k.p) else 'sessiz')
        if k.eksik:
            s.bellekte[k.id] = k
        s.olay('yaziyor', id=k.id)
        s.is_.put(('coz', k))
        if mik and hasattr(s.kaynak, 'calisti'):
            s.kaynak.calisti()

    def _k_vazgec(s):
        k, s.kayit = s.kayit, None
        if k:
            k.kapat()
            k.yol.unlink(missing_ok=True)
            if not s.dinliyor:
                s._mikrofon(False)
            s._bosalt()                                 # aynı söze sonradan gelen onay şeridi yeniden açmasın
            s.olay('bos', id=k.id, neden='vazgeçildi')

    def _k_dene(s):
        if s.kayit or s.deneme:
            return
        s.deneme, s.denenen = Deneme(), None
        s._bosalt()                                     # süren şüphe denemeyi nota çevirmesin
        if hasattr(s.kaynak, 'bozuk'):
            s.kaynak.bozuk.clear()                      # susturulmuş mikrofon açılmış olabilir
        if not s._mikrofon(True):
            s.deneme = None
            return s.olay('deneme', hal='izin' if sistem.mikrofon_izni() == 'yok' else 'yok', metin='')
        s.olay('deneme', hal='dinle', metin='')

    def _k_dene_birak(s, sonuc=False):
        d, s.deneme = s.deneme, None
        if not d:
            if s.denenen and not sonuc:                 # ses yazıya çevriliyordu, sonucu artık istenmiyor
                s.denenen = None
                s.olay('deneme', hal='', metin='')
            return
        if not s.dinliyor and not s.kayit:
            s._mikrofon(False)
        s._bosalt()
        if sonuc:
            s.denenen = d
            s.is_.put(('dene', d))
        else:
            s.olay('deneme', hal='', metin='')

    def _uyar(s, k):
        if k.eksik and not k.uyardi:
            k.uyardi = True
            s.olay('hata', yazi='Diske yazamadım, ses bellekte')

    def _parca(s, p):
        k = s.kayit
        if k:
            s.seviye.append(S.gurluk(p))
            k.ver(p)
            s._uyar(k)
            sure = (k.n - k.on) / S.HIZ
            if (k.sozlu >= AZ and (k.n - k.son_ses) / S.HIZ >= SUS) or (k.sozlu < AZ and sure >= BOS) or sure >= EN:
                s._k_bitir()
        elif s.deneme:
            s.seviye.append(S.gurluk(p))
            if s.deneme.ver(p):
                s._k_dene_birak(True)
        elif s.dinliyor:
            s.halka.append(p)
            s.no += 1
            ilk = min(s.suphe, default=s.no)
            while len(s.halka) > max(int(6 * S.HIZ / S.BLOK), s.no - ilk + ONCE):
                s.halka.popleft()
            c = s.kulak.ver(p * 32768)
            if c:                                       # küçük model yanılabiliyor: güçlü model de duymadan şerit açılmaz
                s.bekleyen = s.no
                if c == 'emin':
                    s._ada_bak()
            elif s.bekleyen and (s.no - s.bekleyen) * S.BLOK >= .3 * S.HIZ:      # adın sonu da gelsin
                s._ada_bak()
                s.bekleyen = None

    def _ada_bak(s):
        s.suphe.append(s.bekleyen)
        s.bak.put((np.concatenate(list(s.halka)[s.bekleyen - s.no - ONCE:]), s.bekleyen))

    def _k_supheden(s, no):
        """Güçlü model adı duydu. Karar verilirken söylenenler halkada duruyor, onlar da kayda girer."""
        if s.dinliyor and not s.kayit and not s.deneme and s.no - no < 10 ** 6:
            once = list(s.halka)[no - s.no - ONCE:]
            s._k_basla('ad', np.concatenate(once), (len(once) - (s.no - no)) * S.BLOK)

    # ---- konuşurken yazma

    def _ara(s):
        son_n, son_id = 0, None
        while not s.dur.wait(.05):
            k = s.kayit
            if not k or k.son_ses is None or s.yazi.d is None:
                continue
            if son_id != k.id:
                son_n, son_id = 0, k.id
            try:
                if (k.n - k.son_ses) / S.HIZ >= ERKEN:
                    if k.son_ses not in k.onceden:      # sustu: asıl çeviri şimdiden yapılır, bitince beklenmez
                        t = s._kalani_coz(k, k.son_ses, on=True)
                        if t is not None:
                            s._ara_yolla(k, t)
                elif s.yazi.hizli and k.n - son_n >= .55 * S.HIZ and k.n - k.tamam < 28 * S.HIZ:
                    son_n = k.n
                    s._ara_yolla(k, s.yazi.coz(k.kalan(), ara=True, adli=k.adli)['metin'])
            except Exception:
                hata_yaz()
                time.sleep(.5)

    def _kalani_coz(s, k, bit, on=False):
        """on: kullanıcı susunca önden çeviri. Sıra gelene kadar konuşma sürdüyse ya da bittiyse vazgeçer, asıl çeviriyi bozmaz."""
        with s.yazi.k:
            if bit not in k.onceden:
                if on and (k is not s.kayit or bit != k.son_ses):
                    return None
                ses = k.kalan(bit)
                r = s.yazi.coz(ses, adli=k.adli)
                k.dil, q = k.dil or r['dil'], dict(ses=ses, r=r)
                if k is s.kayit and bit - k.tamam > BOLUM * S.HIZ:
                    k.parca, k.tamam, k.onceden, k.kanit, k.son = k.parca + [r['metin']], bit, {bit: ''}, k.kanit + [q], None
                else:
                    k.onceden, k.son = {bit: r['metin']}, q
                if on:
                    s._emin_ol(k)
            return k.onceden[bit]

    def _emin_ol(s, k):
        """Yazılan söz gerçekten söylenen mi? Dönen: söz anlaşıldı mı, emin olunmayan sözler."""
        with s.yazi.k:
            L = [q for q in (*k.kanit, k.son) if q]
            for q in L:
                if 'emin' not in q:
                    q['emin'] = s.yazi.emin(q['ses'], q['r'])
                    q['ses'] = len(q['ses'])
            return anlasildi([(q['ses'], q['emin'][0]) for q in L]), [x for q in L for x in q['emin'][1]]

    def _ara_yolla(s, k, metin):
        metin = s._topla(k, metin)
        if k is s.kayit and metin:
            s.olay('ara', id=k.id, metin=metin)

    def _topla(s, k, kalan):
        t = ' '.join(filter(None, [*k.parca, kalan]))
        return (ad_kes if k.tetik is not None and k.ad_son is None else ad_at)(s.yazi.duzelt(t, k.dil or 'tr'), k.dil or 'tr')

    # ---- arkadaki işler

    def _isci(s):
        while not (s.dur.is_set() and s.is_.empty()):
            try:
                x = s.is_.get(timeout=1)
            except queue.Empty:
                if not s.kayit:
                    s.yazi.bosalt()
                continue
            try:
                getattr(s, '_i_' + x[0])(*x[1:])
            except Exception as e:
                hata_yaz()
                s.olay('hata', yazi='Yazıya çeviremedim, ses duruyor. Açılışta yeniden denerim.' if x[0] == 'coz' else str(e))

    def _i_hazirla(s):
        if hasattr(s.kaynak, 'liste'):
            s.kaynak.liste()                            # ses sistemi önceden uyansın, ilk basışta söz kaçmasın
        s.yazi.hazirla()
        s.olay('hazir', cihaz=s.yazi.d.cihaz)
        if s.dinliyor:
            s.yazi.ada_hazirlan()

    def _i_isit(s):
        s.yazi.isit()

    def _adci(s):
        """Ad denmiş mi diye güçlü modele sorar. Ayrı iplikte: önceki not yazıya çevrilirken de adını duysun."""
        while not s.dur.is_set():
            try:
                ses, no = s.bak.get(timeout=1)
            except queue.Empty:
                continue
            try:
                if s.yazi.ad_var(ses):
                    s.q.put(('supheden', no))
            except Exception:
                hata_yaz()
            s.q.put(('incelendi', no))

    def _k_incelendi(s, no):
        if no in s.suphe:
            s.suphe.remove(no)

    def _i_coz(s, k):
        kalan = s._kalani_coz(k, k.son_ses)
        ses, metin = k.ses(None, k.son_ses + PAY), s._topla(k, kalan)
        if not metin and k.sozlu < .5 * S.HIZ:
            s.bellekte.pop(k.id, None)
            k.yol.unlink(missing_ok=True)
            return s.olay('bos', id=k.id, neden='anlaşılmadı')
        s._kaydet(k, metin, ses, s._emin_ol(k))

    def _i_dene(s, d):
        if d is not s.denenen:
            return
        ses, g, metin = np.concatenate(d.p), S.duzey(d.gur), ''
        hal = 'sessiz' if not ses.any() else 'duymadim' if g[0] is None else S.yorum(*g)
        if hal in ('iyi', 'kisik', 'gurultu'):
            s.mik_hal, r = hal, s.yazi.coz(ses)
            metin = s.yazi.duzelt(r['metin'], r['dil'])
            metin = metin if metin and s.yazi.emin(ses, r)[0] else ''
        if d is s.denenen:
            s.denenen = None
            s.olay('deneme', hal=hal, metin=metin)

    def _sor(s, k, metin, ses):
        s.sorulan[k.id] = (k, metin, ses)
        s.olay('sor', id=k.id, metin=metin)

    def _i_sakla(s, i, evet):
        x = s.sorulan.get(i)
        if not x:
            return
        k, metin, ses = x
        if evet:
            try:
                kesinlestir(k)
            except OSError:
                return s.olay('hata', yazi='Saklayamadım, ses bekliyor')
            s._kaydet(k, metin, ses, s._emin_ol(k))
        else:
            s.bellekte.pop(i, None)
            k.yol.unlink(missing_ok=True)
        del s.sorulan[i]

    def _kaydet(s, k, metin, ses, emin=(True, []), kaynak='ses'):
        anladi = bool(metin) and emin[0]
        if k.id in s.bellekte:
            k.tamamla()
            if not k.eksik:
                del s.bellekte[k.id]
        sil = True
        if s.ayar['ses_sakla'] != 'hemen' or not anladi:
            try:
                S.opus_yaz(s.ayar.veri / 'ses' / f'{k.id}.opus', ses)
            except Exception:
                hata_yaz()
                sil = False
        try:
            sebep = None if anladi else S.yorum(*S.duzey(k.gur))
            # Anlamadığını yazmaz: tahmini yalnız notun ayrıntısında durur, dosyaya ve dışarı girmez.
            y = s.yerlestir(metin) if anladi else dict(metin=ANLAMADIM, konu=None, neden=dict(tur='anlasilmadi', tahmin=metin, sebep=sebep), oner=None)
            yeni = bool(y['konu']) and not s.defter.konu_var(y['konu'])                     # konuyu bu not açıyor
            if yeni and kaynak == 'kurtarıldı' and y['neden']['tur'] == 'benzer':           # açılışta bulunan kayıt haber verilmeden konu açmaz
                y, yeni = dict(y, konu=None, neden=None, oner=[y['konu']]), False
            s.defter.ekle(y['metin'], y['konu'], k.an, k.id, dalga=S.dalga(ses), sure=round(len(ses) / S.HIZ, 1), neden=y['neden'], oner=y['oner'], kaynak=kaynak, kusku=emin[1] if anladi else None)
        except Exception:
            hata_yaz()
            return s.olay('hata', yazi='Notu kaydedemedim, sesi duruyor. Açılışta yeniden denerim.')
        if getattr(k, 'bitis', None):
            s.olcu['kayit'] = time.monotonic() - k.bitis
        s.olay('bitti', id=k.id, kurtarildi=kaynak == 'kurtarıldı', anladi=anladi, sebep=sebep, yeni=yeni)
        if sil:
            s.bellekte.pop(k.id, None)
            k.yol.unlink(missing_ok=True)
        elif not getattr(k, 'uyardi', False):
            s.olay('hata', yazi='Sesi sıkıştıramadım, açılışta yeniden denerim')

    def _i_kurtar(s, kalan=None):
        """Yalnız açılışta bulunan kayıtları işle."""
        for y in list(s.klasor.glob('*')) if kalan is None else kalan:
            if y.suffix not in ('.pcm', '.adli', '.sor') or s.kayit and y == s.kayit.yol:
                continue
            try:
                s._kurtar(y)
            except Exception:
                hata_yaz()
                s.olay('hata', yazi='Bir kaydı kurtaramadım, dosyası duruyor')

    def _kurtar(s, y):
        sor = y.suffix == '.sor'
        bilgi = y.stat()
        if sor and bilgi.st_mtime < time.time() - 7 * 86400:
            return y.unlink()
        try:
            not_ = s.defter.not_(y.stem)
        except KeyError:
            not_ = None
        if not_ and s.ayar['ses_sakla'] == 'hemen' and not_['metin'] and not_['metin'] not in SESTE and y.stem not in s.defter.sesler(())[0]:
            return y.unlink()
        veri = y.read_bytes()
        ses = np.frombuffer(veri, '<i2', count=len(veri) // 2).astype(np.float32) / 32768
        if len(ses) < S.BLOK:
            raise ValueError('Ses eksik')
        if not_:
            o = s.ayar.veri / 'ses' / f'{y.stem}.opus'
            if not o.exists():
                S.opus_yaz(o, ses)
            return y.unlink()
        algi, surer, sozlu, gur = S.Algi(), False, 0, []
        for b in range(0, len(ses) - S.BLOK + 1, S.BLOK):
            q = algi(ses[b:b + S.BLOK])
            gur.append((S.db(ses[b:b + S.BLOK]), q))
            surer = konusuyor(q, surer)
            if surer:
                sozlu += S.BLOK
        if not sor and sozlu < AZ:
            return y.unlink()
        k = SimpleNamespace(id=y.stem, yol=y, gur=gur, kanit=[], an=datetime.fromtimestamp(bilgi.st_ctime).astimezone().isoformat(timespec='seconds'))
        r = s.yazi.coz(ses)
        metin, k.son = (ad_at if y.suffix == '.pcm' else ad_kes)(s.yazi.duzelt(r['metin'], r['dil']), r['dil']), dict(ses=ses, r=r)
        if sor:
            return s._sor(k, metin, ses) if metin else y.unlink()
        s._kaydet(k, metin, ses, s._emin_ol(k), 'kurtarıldı')
