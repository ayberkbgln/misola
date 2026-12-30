"""Mikrofon, konuşma algılama, ses dosyası. Ses 16 kHz tek kanal, -1 ile 1 arası float32."""
import importlib.util, math, struct, threading, time, wave
from pathlib import Path
import numpy as np

from . import sistem

HIZ, BLOK = 16000, 512                                  # 32 ms
IZIN_YOK = 'Mikrofon izni kapalı, ayarlardan aç'


class Vazgecildi(OSError):
    pass


class Mikrofon:
    """Sesi parça parça `ver`e yollar. Ayardaki aygıt yoksa ya da ses yerine sıfır yolluyorsa sıradakine geçer."""
    def __init__(s, ayar):
        s.ayar, s.akis, s.ad, s.k = ayar, None, '', threading.RLock()
        s.ver, s.bozuk = None, set()
        s.geldi, s.kisa, s.vaz = [], threading.Lock(), threading.Event()       # izin sorulurken gelen ses, beklemekten vazgeçme

    @staticmethod
    def liste(tazele=False):
        import sounddevice as sd
        if tazele:                                      # sonradan takılan aygıt ancak böyle görünür
            sd._terminate()
            sd._initialize()
        api = next((i for i, a in enumerate(sd.query_hostapis()) if a['name'] == sistem.SES_YOLU), None)
        d = [(i, x['name']) for i, x in enumerate(sd.query_devices()) if x['max_input_channels'] and (api is None or x['hostapi'] == api)]
        ilk = sd.query_hostapis(api)['default_input_device'] if api is not None else sd.default.device[0]
        return sorted(d, key=lambda q: q[0] != ilk)

    def ac(s, ver, tazele=False):
        import sounddevice as sd
        with s.k:
            s.kapat()
            izin = sistem.mikrofon_izni()
            if izin == 'yok':
                if sistem.MAC:
                    raise OSError(IZIN_YOK)
                izin = 'var'                            # Windows'un kaydı yanılabilir, kayda engel olmasın: açılamazsa bakılır
            s.ver, s.geldi = ver if izin == 'var' else None, []
            secili = s.ayar['mikrofon']
            sira = sorted(s.liste(tazele), key=lambda q: (q[1] in s.bozuk, q[1] != secili if secili else q[1] != s.ayar['son_mikrofon'] and bool(s.ayar['son_mikrofon'])))
            for i, ad in sira:
                try:
                    s.sifir = None if ad in s.bozuk else 0      # hepsi susuyorsa ilkinde kalınır, açıp kapatmak sürmez
                    s.akis = sd.InputStream(device=i, samplerate=HIZ, channels=1, dtype='float32', blocksize=BLOK, latency='low',
                                            extra_settings=sistem.ses_secenegi(sd), callback=s._parca)
                    s.akis.start()
                    s.ad = ad
                    if izin == 'var':
                        return ad
                except sd.PortAudioError:
                    s.akis = None
                    if izin == 'var' or sistem.MAC:
                        continue
                son = time.monotonic() + 120            # izin penceresi açık, yanıtı bekle. Ses geliyorsa izin zaten var
                while sistem.mikrofon_izni() == 'sorulacak' and not s.geldi and time.monotonic() < son and not s.vaz.wait(.2):
                    pass
                if s.geldi and not s.vaz.is_set():
                    while True:                         # biriken söz sırayla gider, arada gelen parça da kaybolmaz
                        with s.kisa:
                            biriken, s.geldi = s.geldi, []
                            if not biriken:
                                s.ver = ver
                                return ad
                        for p in biriken:
                            ver(p)
                s.kapat()
                if s.vaz.is_set():
                    raise Vazgecildi('Vazgeçildi')
                y = sistem.mikrofon_izni()
                if y != 'var':
                    raise OSError(IZIN_YOK if y == 'yok' else 'Mikrofona izin verilmedi')
                return s.ac(ver, True)
            if not tazele:
                return s.ac(ver, True)
            raise OSError(IZIN_YOK if sistem.mikrofon_izni() == 'yok' else 'Mikrofon bulunamadı')

    def _parca(s, veri, n, an, durum):
        p = veri[:, 0].copy()
        if s.sifir is not None and s.ver:               # sessizlik değil, tam sıfır: aygıt bağlı ama ses vermiyor
            s.sifir = s.sifir + 1 if not p.any() else None
            if s.sifir and s.sifir > .6 * HIZ / BLOK:
                s.sifir = None
                s.bozuk.add(s.ad)
                threading.Thread(target=s._siradaki, daemon=True).start()
        with s.kisa:
            v = s.ver
            if not v and (s.geldi or p.any()):
                s.geldi.append(p)
        if v:
            v(p)

    def vazgec(s, evet=True):
        """İzin penceresini beklemeyi bırakır, yeni istekte `False` ile geri alınır. Kilit beklemez, her iş parçacığından çağrılır."""
        s.vaz.set() if evet else s.vaz.clear()

    def _siradaki(s):
        with s.k:
            if s.akis:
                try:
                    s.ac(s.ver)
                except OSError:
                    s.ver(('mik_yok',))

    def kapat(s):
        with s.k:
            a, s.akis = s.akis, None
            if a:
                a.close()

    def calisti(s):
        if s.ad and s.ad != s.ayar['son_mikrofon']:
            s.ayar.koy(son_mikrofon=s.ad)


class Algi:
    """Bu 32 ms'de konuşma var mı? (Silero, faster-whisper ile gelen dosya)"""
    oturum = None

    def __init__(s):
        import onnxruntime as ort
        ort.disable_telemetry_events()                  # Windows derlemesinde açık gelir
        if Algi.oturum is None:
            o = ort.SessionOptions()
            o.inter_op_num_threads = o.intra_op_num_threads = 1
            o.log_severity_level = 4
            y = Path(importlib.util.find_spec('faster_whisper').origin).parent / 'assets' / 'silero_vad_v6.onnx'
            Algi.oturum = ort.InferenceSession(str(y), o, providers=['CPUExecutionProvider'])
        s.h = s.c = np.zeros((1, 1, 128), np.float32)
        s.on = np.zeros(64, np.float32)

    def __call__(s, p):
        o, s.h, s.c = s.oturum.run(None, dict(input=np.concatenate([s.on, p])[None], h=s.h, c=s.c))
        s.on = p[-64:]
        return float(np.ravel(o)[0])


def gurluk(p):
    """Ekrandaki izin yüksekliği: 0 sessiz, 1 gür."""
    return min(1., max(0., (20 * math.log10(float(np.sqrt(np.mean(p * p))) + 1e-7) + 52) / 36))


def db(p):
    return 20 * math.log10(float(np.sqrt(np.mean(p * p))) + 1e-7)


def duzey(L):
    """L: blokların (gürlük dB, konuşma olasılığı) çifti. Dönen: konuşmanın ve odanın gürlüğü. Biri ölçülemediyse None."""
    soz, oda = [g for g, q in L if q >= .6], [g for g, q in L if q < .05]
    return float(np.percentile(soz, 70)) if len(soz) >= 5 else None, float(np.percentile(oda, 30)) if len(oda) >= 5 else None


def yorum(soz, oda):
    """Ses nasıl geliyor? Ölçüldü: gürlük -55 dB'ye inene kadar Misola aynı duyuyor. Yazı, söz odadan 12 dB gürken bozulmuyor, 6'da %3, 0'da %20 yanlış."""
    if soz is None:
        return None
    if soz < -55 or soz < -48 and oda is not None and soz - oda < 10:
        return 'kisik'
    return 'gurultu' if oda is not None and soz - oda < 8 else 'iyi'


def dalga(ses, n=96):
    """Notun küçük ses izi: n çubuk, 0 ile 100 arası."""
    if len(ses) < n:
        return [0] * n
    e = np.array([np.sqrt(np.mean(q * q)) for q in np.array_split(ses, n)])
    return [int(v) for v in np.round(100 * (e / (np.percentile(e, 97) + 1e-6)).clip(0, 1) ** .7)]


def opus_yaz(yol, ses):
    import soundfile as sf
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    g = yol.with_suffix('.tmp')
    try:
        x = np.asarray(ses, dtype=np.float32).reshape(-1)
        sf.write(g, np.clip(x, -1, 1), HIZ, format='OGG', subtype='OPUS')
        g.replace(yol)
    finally:
        g.unlink(missing_ok=True)


def opus_oku(yol):
    import soundfile as sf
    try:
        with Path(yol).open('rb') as f:
            x, hiz = sf.read(f, dtype='float32', always_2d=True)
    except sf.LibsndfileError as e:
        raise ValueError('Geçersiz ses dosyası') from e
    x = x.mean(axis=1)
    if hiz == HIZ or not len(x):
        return x
    if hiz == 48000:
        # Eski Opus kayıtlarında hız 48 kHz. Üçte bire indirirken yüksek frekansları süz.
        t = np.arange(-48, 49)
        h = np.sinc(t * .31) * np.hamming(len(t))
        return np.convolve(np.pad(x, 48), (h / h.sum()).astype('f'), 'valid')[::3].copy()
    raise ValueError(f'Beklenmeyen ses hızı: {hiz}')


def mi_sol_la(yol, ters=False):
    """Kayıt başlarken çalan üç nota."""
    yol = Path(yol)
    if not yol.exists():
        t, y = np.arange(int(.34 * 44100)) / 44100, 0
        for k, f in enumerate((659.26, 783.99, 880.)):
            q = np.maximum(0, t - (2 - k if ters else k) * .075)
            y = y + (q > 0) * np.sin(2 * math.pi * f * q) * np.exp(-q * 17) * (1 - np.exp(-q * 900)) * (1 + .18 * np.sin(4 * math.pi * f * q))
        y = y * np.minimum(1, (t[-1] - t) / .03) * .11
        yol.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(yol), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes((y * 32767).astype('<i2').tobytes())
    return yol


def sesleri_eskit(klasor, gun=30, mb=100, koru=()):
    """30 günden eski ya da toplam 100 MB'ı aşan sesleri siler. Notların yazısı kalır. Son bir saatin sesine dokunmaz: notu daha yazılıyor olabilir."""
    d = sorted(((y.stat().st_mtime, y.stat().st_size, y) for y in Path(klasor).glob('*.opus')), reverse=True)
    top, sinir = 0, time.time() - max(3600, gun * 86400)
    for t, b, y in d:
        if y.stem in koru:
            continue
        top += b
        if t < sinir or top > mb * 1e6 and t < time.time() - 3600:
            y.unlink(missing_ok=True)
