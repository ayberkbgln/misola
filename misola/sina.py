"""Paketi dener: mikrofon yerine hazır sesi verir, sesten nota kadar bütün yolu gerçekten çalıştırır.
Kullanım: MISOLA_VERI=<geçici klasör> Misola.exe --sina <16 kHz ses.wav> <sonuç.json>"""
import collections, ctypes, json, os, queue, threading, time, wave
from ctypes import wintypes
from pathlib import Path
import numpy as np

from . import SURUM, ses as S


class Kaynak:
    def __init__(s):
        s.q, s.dur = collections.deque(), True

    def ac(s, ver):
        s.dur = False
        threading.Thread(target=s._don, args=(ver,), daemon=True).start()

    def kapat(s):
        s.dur = True

    def _don(s, ver):
        t, n, R = time.monotonic(), 0, np.random.default_rng(1)
        while not s.dur:
            p = s.q.popleft() if s.q else np.zeros(S.BLOK, np.float32)
            ver((p + R.standard_normal(S.BLOK) * .0006).astype(np.float32))
            n += 1
            time.sleep(max(0, t + n * S.BLOK / S.HIZ - time.monotonic()))


def disaridan(kok):
    """Windows'un ve paketin dışından yüklenen kitaplıklar. Boş değilse paket başka bilgisayarda çalışmaz."""
    k, p = ctypes.WinDLL('kernel32'), ctypes.WinDLL('psapi')
    k.GetCurrentProcess.restype = wintypes.HANDLE
    m, g, b = (wintypes.HMODULE * 2048)(), wintypes.DWORD(), ctypes.create_unicode_buffer(1024)
    p.EnumProcessModules(wintypes.HANDLE(k.GetCurrentProcess()), m, ctypes.sizeof(m), ctypes.byref(g))
    o = []
    for h in m[:g.value // ctypes.sizeof(wintypes.HMODULE)]:
        k.GetModuleFileNameW(wintypes.HMODULE(h), b, 1024)
        if not b.value.lower().startswith((str(kok).lower(), os.environ['WINDIR'].lower())):
            o.append(b.value)
    return o


def sina(yol, cikti):
    if not os.environ.get('MISOLA_VERI'):               # gerçek notların yanında deneme yapılmaz
        return 2
    from .anlam import Anlam
    from .ayar import KOK, Ayar, belgeler
    from .cekirdek import Cekirdek
    from .defter import Defter
    from .esit import Esit
    from .konu import Yer
    r, olay, K = dict(surum=SURUM, kok=str(KOK), belgeler=str(belgeler())), queue.Queue(), Kaynak()
    try:
        a = Ayar()
        a.koy(notlar=str(a.veri / 'notlar'), nota=False)
        d = Defter(a['notlar'], a.veri, a['cihaz'])
        for t, k in (('Hortumu ve damlama borusunu kontrol et', 'Bahçe'), ('Domates fidelerinin toprağını kabart', 'Bahçe'), ('Damlama borusunu temizle', 'Bahçe'), ('Kapı kolunu sıkılaştır', 'Yeni ev')):
            d.ekle(t, k)
        m = Anlam(a.veri)
        y = Yer(d, m)
        c = Cekirdek(a, d, lambda t, **v: olay.put((t, v)), yerlestir=y.bul, kaynak=K)

        def bekle(*tur, sn=60):
            son = time.monotonic() + sn
            while time.monotonic() < son:
                try:
                    t, v = olay.get(timeout=.2)
                except queue.Empty:
                    continue
                if t == 'hata':
                    r.setdefault('hatalar', []).append(v['yazi'])
                if t in tur:
                    return t, v
            return 'zaman doldu', {}
        with wave.open(yol, 'rb') as w:
            ses = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        ses = np.pad(ses, (S.HIZ, -len(ses) % S.BLOK + S.HIZ)).astype(np.float32)
        t0 = time.monotonic()
        c.basla()
        bekle('hazir')
        r.update(motor=c.yazi.d.cihaz, motor_hata=c.yazi.d.hata, acilis=round(time.monotonic() - t0, 1), anlam=m.var, anlam_boy=int(len(m.yon(['deneme'])[0])))
        for neden in ('ad', 'tik'):
            if neden == 'ad':
                c.dinle(True)
                bekle('dinliyor')
                time.sleep(1.5)
            else:
                c.dinle(False)
                bekle('dinliyor')
                c.kayda_basla('tik')
            K.q.extend(ses[:len(ses) // S.BLOK * S.BLOK].reshape(-1, S.BLOK))
            t, v = bekle('bitti', 'bos', 'sor', sn=30)
            r[neden] = {b: q for b, q in d.not_(v['id']).items() if b in ('metin', 'konu', 'oner', 'neden')} | dict(kayit=round(c.olcu['kayit'], 2), opus=len(S.opus_oku(a.veri / 'ses' / f"{v['id']}.opus"))) if t == 'bitti' else dict(sonuc=t)
        e = Esit(d, a)
        (a.veri / 'bulut').mkdir()
        r['esit'] = bool(e.kur(str(a.veri / 'bulut')))
        r['disaridan'] = disaridan(KOK.parent)
        c.kapat()
        d.kapat()
        r['tamam'] = all('metin' in r[q] for q in ('ad', 'tik'))
    except Exception:
        import traceback
        r['hata'] = traceback.format_exc()
    Path(cikti).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), 'utf-8')
    return 0 if r.get('tamam') else 1
