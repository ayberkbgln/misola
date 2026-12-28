"""Çekirdeği hazır seslerle, gerçek zamanlı dener. Kullanım: dene_cekirdek.py <ses klasörü> <soz.json> tik|ad|uzun"""
import collections, json, queue, re, sys, threading, time
from ortak import GECICI
import numpy as np
from misola.ayar import Ayar
from misola.defter import Defter, kat
from misola.cekirdek import Cekirdek
from misola import ses as S

class Kaynak:
    """Mikrofon yerine geçer: verilen sesi gerçek hızında yollar, arada odanın hafif uğultusu var."""
    def __init__(s): s.ver, s.q, s.dur, s.R, s.gonderilen, s.oda = None, collections.deque(), True, np.random.default_rng(1), None, .0006
    def ac(s, ver):
        s.ver, s.dur = ver, False; threading.Thread(target=s.don, daemon=True).start()
    def kapat(s): s.dur = True
    def don(s):
        t, n = time.monotonic(), 0
        while not s.dur:
            p = s.q.popleft() if s.q else np.zeros(S.BLOK, np.float32); s.ver((p + s.R.standard_normal(S.BLOK) * s.oda).astype(np.float32)); n += 1
            if s.q == collections.deque() and s.gonderilen is None and p.any(): s.gonderilen = time.monotonic()
            time.sleep(max(0, t + n * S.BLOK / S.HIZ - time.monotonic()))
    def soyle(s, y): s.gonderilen = None; y = np.pad(y, (0, -len(y) % S.BLOK)); s.q.extend(y.reshape(-1, S.BLOK))

def kelime(t): return re.sub(r"[^\w ]", '', kat(t.replace('’', '').replace("'", ''))).split()
def wer(a, b):
    a, b = kelime(a), kelime(b); D = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        o, D[0] = D[0], i
        for j, y in enumerate(b, 1): o, D[j] = D[j], min(D[j] + 1, D[j - 1] + 1, o + (x != y))
    return D[-1], len(a)

if __name__ == '__main__':
    z = {}
    from pathlib import Path
    for f in Path(sys.argv[1]).glob('*.npz'): z.update({int(k): v.astype(np.float32) / 32768 * .5 for k, v in np.load(f).items()})
    soz = {x['s']: x for x in json.load(open(sys.argv[2], encoding='utf-8'))}; ne = sys.argv[3]; ol = queue.Queue(); K = Kaynak()
    a = Ayar(); a.koy(nota=False, notlar=str(GECICI / 'notlar'), sozluk=[]); d = Defter(a['notlar'], a.veri, a['cihaz'])
    c = Cekirdek(a, d, lambda t, **v: ol.put((time.monotonic(), t, v)), kaynak=K); c.basla()
    def bekle(*tur, sn=25):
        son = time.monotonic() + sn; ara = []
        while time.monotonic() < son:
            try: t, u, v = ol.get(timeout=.2)
            except queue.Empty: continue
            if u in ('ara', 'hata'): ara.append((t, v.get('metin') or v.get('yazi')))
            if u in tur: return t, u, v, ara
        return None, 'zaman doldu', {}, ara
    t0 = time.monotonic(); bekle('hazir', sn=40); print('motor', c.yazi.d.cihaz, f'{time.monotonic() - t0:.1f} sn'); hata = top = 0; sure = []
    if ne == 'ad':
        c.dinle(True); bekle('dinliyor')
    G = [i for i in soz if i < 16 and (soz[i]['c'].startswith('Misola') == (ne == 'ad'))] if ne != 'uzun' else [0]
    for i in G:
        a.koy(dil=soz[i]['d'] if i else 'tr'); time.sleep(.5 if ne != 'ad' else 1.5)
        y = z[i] if i else np.concatenate([np.r_[z[k], np.zeros(int(s * 16000), np.float32)] for k, s in ((16, .9), (17, 1.2), (18, 0))]); beklenen = soz[i]['c'] if i else ' '.join(soz[k]['c'] for k in (16, 17, 18))
        beklenen = re.sub('^Misola, ', '', beklenen); t1 = time.monotonic()
        if ne != 'ad': c.kayda_basla('tik'); time.sleep(.3)
        K.soyle(y); r = bekle('bitti', 'bos', 'sor', sn=len(y) / 16000 + 8)
        if r[1] != 'bitti': print(i, r[1], r[2]); hata += len(kelime(beklenen)); top += len(kelime(beklenen)); continue
        n = d.not_(r[2]['id']); h, b = wer(beklenen, n['metin']); hata += h; top += b; sure.append((r[0] - K.gonderilen, c.olcu['kayit']))
        print(i, soz[i]['d'] if i else 'tr', f'söz bitince {sure[-1][0]:.2f} sn, karardan sonra {sure[-1][1]:.2f} sn, canlı yazı {len(r[3])} kez, hata {h}/{b}', '|', n['metin'])
    print(ne, 'KELİME HATASI', f'{hata}/{top} = %{100 * hata / max(1, top):.1f}', 'en uzun kayıt süresi', round(max(q[1] for q in sure), 2) if sure else '')
    time.sleep(.5); c.kapat(); print('kalan ham ses', len(list((a.veri / 'kayit').glob('*'))), 'opus', [round(p.stat().st_size / 1024, 1) for p in (a.veri / 'ses').glob('*.opus')][:4], 'KB')
