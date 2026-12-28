"""Konuşmayı yazıya çevirir. Ekran kartı varsa orada, yoksa işlemcide çalışır. Ağ kullanmaz."""
import os, sys, threading, time
from pathlib import Path

KOK = Path(__file__).resolve().parent
os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
MODELLER = Path(os.environ.get('MISOLA_MODELLER') or KOK / 'modeller')
MODEL = MODELLER / 'whisper-turbo'          # ekran kartında
KUCUK = MODELLER / 'whisper-small'          # ekran kartı yoksa: daha az isabetli ama kullanılabilir hızda
GEREKEN = 1700                             # MB, model ve çalışma payı
SABIR, MOLA, UNUT = 3, 60, 300                         # sn. Kart bu sürede yanıt vermezse söz işlemcide çözülür, kart bir süre dinlendirilir
DONUS, PAY = 60, 800                                    # sn ve MB. Kart doluyken açıldıysa bu aralıkla bakılır, bu kadar fazladan yer varsa karta geçilir
SOZLUK = ''                                              # kullanıcının eklediği kelimeler buraya gelir


def cuda_yolu():
    """NVIDIA kitaplıklarını bu ortamdan yükler. Sistem PATH'i değişmez."""
    if sys.platform != 'win32':
        return
    for d in (Path(sys.prefix) / 'Lib/site-packages/nvidia').glob('*/bin'):
        os.add_dll_directory(str(d))
        os.environ['PATH'] = str(d) + os.pathsep + os.environ['PATH']


def bos_kart():
    """Ekran kartındaki boş bellek, MB. Öğrenilemezse None. Kart doluyken Windows modeli ana belleğe taşırır ve tanıma dakikalarca sürer."""
    try:
        import ctypes
        n, h, b = ctypes.WinDLL('nvml.dll'), ctypes.c_void_p(), (ctypes.c_ulonglong * 3)()
        if n.nvmlInit_v2() or n.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)) or n.nvmlDeviceGetMemoryInfo(h, b):
            return None
        return b[1] // 2 ** 20
    except (OSError, AttributeError):
        return None


class Duy:
    kez, hak, bak_an, yedek_kilit = 0, 0, 0.0, threading.Lock()

    def __init__(self, cihaz='auto', model=None, is_parcacigi=4):
        self.model, self.is_parcacigi = model, is_parcacigi
        self.asili, self.mola, self.yedek = None, 0.0, None
        self.hak, self.bak_an = 3 if cihaz == 'auto' else 0, time.monotonic() + DONUS
        self.ac(['cuda', 'cpu'] if cihaz == 'auto' else [cihaz])
        if self._cihaz == 'cuda' and cihaz == 'auto':
            threading.Thread(target=self._yedek_ac, daemon=True).start()      # kart kilitlendiği anda yüklemek, dolu bilgisayarda uzun sürüyordu

    def ac(self, sira):
        cuda_yolu()
        import ctranslate2, numpy as np
        from faster_whisper import WhisperModel
        self.hata = None
        for c in sira:
            try:
                if c == 'cuda' and not ctranslate2.get_cuda_device_count():
                    raise RuntimeError('Uygun ekran kartı yok')
                bos = bos_kart() if c == 'cuda' and len(sira) > 1 else None
                if bos is not None and bos < GEREKEN:
                    raise RuntimeError(f'Ekran kartı başka programlarla dolu, {bos} MB boş. Tanıma işlemcide, daha yavaş çalışacak')
                m = WhisperModel(str(self.model or (MODEL if c == 'cuda' else KUCUK)), device=c, compute_type='int8_float16' if c == 'cuda' else 'int8',
                                      cpu_threads=self.is_parcacigi, local_files_only=True)
                # İlk çağrı kitaplıkları gerçekten yükler. Bozuksa burada işlemciye düşeriz.
                list(m.transcribe(np.zeros(16000, 'float32'), language='tr', beam_size=1, temperature=0.0, max_new_tokens=4)[0])
                self.m, self._cihaz = m, c
                return
            except Exception as e:
                self.hata = f'{c}: {type(e).__name__}: {e}'[:300]
        raise RuntimeError(self.hata)

    @property
    def cihaz(self):
        """Şu an kullanılan: kart asılı kaldıysa geçici olarak işlemci."""
        if self.asili and self.asili.is_set() and time.monotonic() > self.mola:
            self.asili = None                           # kart yeniden boşaldı
        return 'cpu' if self.asili else self._cihaz

    def coz(self, ses, dil=None, sozluk=SOZLUK, onceki='', hizli=False):
        """ses: 16 kHz float32. Dönen: metin, dil, güven, şüpheli. Ekran kartı dolar ya da kilitlenirse işlemciye geçer, söz kaybolmaz."""
        a = (ses, dil, sozluk, onceki)
        self._karta_don()
        if self.cihaz != 'cuda':
            return self._yedekle(a, hizli) if self.asili else self._coz(self.m, False, *a)
        k, bitti = {}, threading.Event()

        def is_(m=self.m):
            try:
                k['r'] = self._coz(m, not hizli, *a)
            except Exception as e:
                k['e'] = e
            bitti.set()
        threading.Thread(target=is_, daemon=True).start()
        if not bitti.wait(SABIR + len(ses) / 160000):
            self.kez = self.kez + 1 if time.monotonic() < self.mola + UNUT else 1
            self.asili, self.mola = bitti, time.monotonic() + MOLA * min(8, 2 ** (self.kez - 1))      # sık sık kilitleniyorsa her seferinde beklenmesin
            return self._yedekle(a, hizli) | dict(uyari='Ekran kartı başka bir programla meşgul. Seni bir süre işlemcide dinleyeceğim, biraz yavaş olacak.')
        if isinstance(k.get('e'), RuntimeError):
            neden = str(k['e'])[:200]
            self.m = None
            self.ac(['cpu'])
            self.bak_an = time.monotonic() + 5 * DONUS
            self.hata = 'Ekran kartı kullanılamadı, işlemciye geçildi: ' + neden
            return self._coz(self.m, False, *a) | dict(uyari=self.hata)
        if 'e' in k:
            raise k['e']
        return k['r']

    def _yedekle(self, a, hizli):
        if hizli:                                       # geçici yazı için işlemciyi yorma
            return dict(metin='', dil='', guven=-9.0, supheli=True)
        self._yedek_ac()
        return self._coz(self.yedek, False, *a)

    def _yedek_ac(self):
        with self.yedek_kilit:
            if self.yedek is None:
                from faster_whisper import WhisperModel
                self.yedek = WhisperModel(str(KUCUK), device='cpu', compute_type='int8', cpu_threads=self.is_parcacigi, local_files_only=True)

    def _karta_don(self):
        """Program ekran kartı doluyken açıldıysa oturum boyunca yavaş kalmasın: kart boşalınca arkada büyük modele geçer."""
        if self._cihaz == 'cuda' or self.hak < 1 or time.monotonic() < self.bak_an:
            return
        self.bak_an = time.monotonic() + DONUS
        if (bos_kart() or 0) < GEREKEN + PAY:
            return
        self.hak -= 1

        def gec(eski=self.m):
            try:
                self.ac(['cuda'])
                self.yedek = self.yedek or eski
            except Exception:
                pass                                    # olmadıysa işlemcide sürer
        threading.Thread(target=gec, daemon=True).start()

    def _coz(self, m, tam, ses, dil, sozluk, onceki):
        """Küçük model arka arkaya söylenen cümlelerin sonuncusunu yutabiliyor. Bıraktığı yerden sonra ses varsa orası ayrıca çözülür."""
        kucuk = self._cihaz != 'cuda' or m is not self.m
        parca, bilgi = self._yaz(m, tam, ses, dil, sozluk, onceki, kucuk)
        son = 0
        for _ in range(3 if kucuk and parca else 0):
            bit = son + int((getattr(parca[-1], 'end', None) or 1e6) * 16000)
            if bit <= son or len(ses) - bit < 1.2 * 16000 or not self._sesli(ses, bit):
                break
            son = bit
            ek = self._yaz(m, tam, ses[son:], dil or bilgi.language, sozluk, onceki, True)[0]
            if not ek:
                break
            parca = parca + ek
        parca = [p for p in parca if not (p.no_speech_prob > .6 and p.avg_logprob < -.6)]
        metin = ' '.join(p.text.strip() for p in parca).strip()
        guven = min((p.avg_logprob for p in parca), default=-9.0)
        return dict(metin=metin, dil=bilgi.language, guven=round(guven, 3),
                    supheli=not metin or guven < -.75 or any(p.compression_ratio > 2.4 for p in parca))

    @staticmethod
    def _sesli(ses, son):
        """Kalan bölümde yarım saniyeden çok, sözün kendisi kadar güçlü ses var mı?"""
        n = len(ses) // 1600
        g = (ses[:n * 1600].reshape(n, 1600) ** 2).mean(1) ** .5
        return int((g[son // 1600 + 1:] > .25 * float(sorted(g)[int(n * .8)])).sum()) > 5

    def _yaz(self, m, tam, ses, dil, sozluk, onceki, kucuk):
        parca, bilgi = m.transcribe(
            ses, language=dil, beam_size=5 if tam else 1, temperature=[0.0, 0.2, 0.4] if tam else 0.0,
            condition_on_previous_text=False, vad_filter=False, hotwords=sozluk or None,
            initial_prompt=onceki[-200:] or None, without_timestamps=not kucuk and len(ses) < 28 * 16000,
            max_new_tokens=min(220, 24 + int(len(ses) / 16000 * 14)))       # kısa ve bozuk seste model kısır döngüye girip saniyelerce yazı uydurmasın
        return list(parca), bilgi
