"""Sesleri oda yankisi, gurultu ve muzikle karistirir, konusma izlerini (96 sayi, 80 ms'de bir) cikarir.
Kullanim: ozellik.py <oww klasoru> <parca> <kac parca> <kac cesit>   ->  <oww>/iz_<parca>.npz"""
import sys, json, glob, zlib
import numpy as np
import onnxruntime as ort
ort.disable_telemetry_events()
ORAN = 16000

def ag(yol, n=1):
    o = ort.SessionOptions(); o.intra_op_num_threads = n; o.inter_op_num_threads = 1; o.log_severity_level = 3
    return ort.InferenceSession(yol, o, providers=['CPUExecutionProvider'])

class Iz:
    """Ses (int16 olceginde float) -> [T, 96]. i. izin bittigi an: bitis(i) saniye."""
    def __init__(s, k, n=1): s.m, s.e = ag(k + '/melspectrogram.onnx', n), ag(k + '/embedding_model.onnx', n)
    def mel(s, y): return np.maximum(s.m.run(None, {'input': y[None].astype(np.float32)})[0][0, 0], 20) / 10 + 2
    def pencere(s, m): return s.e.run(None, {'input_1': m[..., None].astype(np.float32)})[0][:, 0, 0]
    def __call__(s, y):
        m = s.mel(y); n = (len(m) - 76) // 8 + 1
        w = np.lib.stride_tricks.sliding_window_view(m, 76, axis=0)[::8][:n].transpose(0, 2, 1)
        return np.concatenate([s.pencere(w[i:i + 64]) for i in range(0, n, 64)])
def bitis(i): return (8 * i + 76) * .01 + .025

def renkli(R, n, us):                                   # us 0 beyaz, 1 pembe, 2 kahverengi
    f = np.fft.rfftfreq(n, 1 / ORAN); f[0] = f[1]; x = np.fft.irfft(np.fft.rfft(R.standard_normal(n)) / np.maximum(f, 40) ** (us / 2), n); return x / x.std()
def muzik(R, sn=10):
    n = int(sn * ORAN); y = np.zeros(n); vur = 60 / R.uniform(70, 165); kok = R.uniform(98, 220); t0 = np.arange(n) / ORAN
    dizi = [[0, 4, 7], [5, 9, 12], [7, 11, 14], [9, 12, 16], [2, 5, 9]]; parlak = R.uniform(1, 2.5)
    def nota(f, bas, sure, g, har):
        a, b = int(bas * ORAN), min(n, int((bas + sure) * ORAN))
        if b <= a: return
        t = np.arange(b - a) / ORAN; f = f * (1 + .004 * np.sin(2 * np.pi * 5.5 * t) * har[1]); fz = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / ORAN
        y[a:b] += g * sum(np.sin(k * fz) / k ** parlak for k in range(1, har[0])) * np.minimum(1, t / .01) * np.exp(-t / (sure * R.uniform(.4, 1.5)))
    v = 0
    while v * vur < sn:
        ak = dizi[(v // 4) % 5 if R.random() < .8 else R.integers(5)]
        if v % 2 == 0: [nota(kok * 2 ** (q / 12), v * vur, vur * 2, .25, (7, 0)) for q in ak]
        nota(kok / 2 * 2 ** (ak[0] / 12), v * vur, vur, .5, (5, 0)); nota(kok * 2 * 2 ** (R.choice([0, 2, 4, 5, 7, 9, 11, 12]) / 12), (v + R.choice([0, .5])) * vur, vur * R.uniform(.4, 1.4), .45, (9, 1)); v += 1
    d = np.zeros(n)
    for q in np.arange(0, sn, vur / 2):
        a = int(q * ORAN); k = min(n - a, 3200); t = np.arange(k) / ORAN; i = int(round(q / vur * 2))
        if i % 4 == 0: d[a:a + k] += np.sin(2 * np.pi * (50 * t + 8 * (1 - np.exp(-t * 30)))) * np.exp(-t * 18) * 1.6
        elif i % 4 == 2: d[a:a + k] += R.standard_normal(k) * np.exp(-t * 28) * .7
        d[a:a + k] += np.diff(R.standard_normal(k + 1)) * np.exp(-t * 90) * .25
    y = y / y.std() + d / d.std() * R.uniform(0, 1); return y / y.std()
def yanki(R, y):
    rt = R.uniform(.12, .75); n = int(rt * ORAN); h = R.standard_normal(n) * 10 ** (-3 * np.arange(n) / n); h[:int(R.uniform(.001, .008) * ORAN)] = 0
    h = h / np.sqrt((h ** 2).sum()) * R.uniform(.2, 1.3); h[0] = 1; L = len(y) + n; return np.fft.irfft(np.fft.rfft(y, L) * np.fft.rfft(h, L), L)[:len(y)]
def ton(R, y):
    f = np.fft.rfftfreq(len(y), 1 / ORAN); d = np.interp(np.log2(np.maximum(f, 50)), np.log2([50, 150, 400, 1000, 2500, 5000, 8000]), R.uniform(-6, 6, 7))
    g = 10 ** (d / 20)
    if R.random() < .25: g = g / (1 + (f / R.uniform(3000, 7000)) ** 8)
    if R.random() < .4: g = g * (f > R.uniform(60, 280))
    return np.fft.irfft(np.fft.rfft(y) * g, len(y))
def hizla(y, k): n = int(len(y) / k); return np.interp(np.arange(n) * k, np.arange(len(y)), y)

if __name__ == '__main__':
    K, p, kac, cesit = sys.argv[1], *map(int, sys.argv[2:5]); TUR = int(sys.argv[5]) if len(sys.argv) > 5 else 0; R = np.random.default_rng(100 + p + 1000 * TUR); E = Iz(K + '/indir')
    soz = {x['s']: x for f in sorted(glob.glob(K + '/soz*.json')) for x in json.load(open(f, encoding='utf-8'))}; SON = {int(a): b for a, b in json.load(open(K + '/son.json')).items()}; AT = set(json.load(open(K + '/at.json'))); ses = {}
    for f in glob.glob(K + '/ses*/*.npz'):
        try: z = np.load(f); ses.update({int(k): z[k].astype(np.float32) for k in z.files})
        except Exception as h: print('atlandi', f, h)
    gun = {k: [s for s in ses if soz[s]['t'] == 'gunluk' and soz[s]['k'] == k] for k in ('egitim', 'sinav')}; yak = [s for s in ses if soz[s]['t'] == 'yakin' and soz[s]['k'] == 'egitim']
    MUZ = [muzik(R) for _ in range(25)]; UST = []
    for _ in range(12):
        b = np.zeros(10 * ORAN)
        for _ in range(R.integers(2, 6)):
            q = np.concatenate([ses[R.choice(gun['egitim'])] for _ in range(5)]); b[:min(len(q), len(b))] += q[:len(b)] * R.uniform(.4, 1)
        UST.append(b / b.std())
    def kes(x, n): a = R.integers(0, max(1, len(x) - n)); x = x[a:a + n]; return np.pad(x, (0, n - len(x)), 'wrap')
    def konus(k, n=None):
        y = ses[R.choice(gun[k])]; return y if n is None else y[R.integers(0, max(1, len(y) - n)):][:n]
    def karistir(y, ref):
        if R.random() < .55: y = yanki(R, y)
        y = ton(R, y); g = np.sqrt((y[ref[0]:ref[1]] ** 2).mean()) + 1e-6; y = y / g; n = len(y); z = R.random()
        if z < .3: b, snr = renkli(R, n, R.uniform(0, 2)), R.uniform(22, 45)
        elif z < .5: b, snr = renkli(R, n, R.uniform(0, 2)), R.uniform(2, 22)
        elif z < .75: b, snr = kes(MUZ[R.integers(len(MUZ))], n), R.uniform(-2, 20)
        else: b, snr = kes(UST[R.integers(len(UST))], n), R.uniform(0, 20)
        if snr < 22 and R.random() < .4: b = yanki(R, b)
        y = y + b * 10 ** (-snr / 20) + renkli(R, n, 1) * 10 ** (-R.uniform(35, 55) / 20)
        y = y * 32768 * 10 ** (R.uniform(-38, -12) / 20)
        return np.clip(y, -32768, 32767)
    X, M = [], []; EN = int(sys.argv[6]) if len(sys.argv) > 6 else 0; L = sorted(s for s in ses if s % kac == p and s >= EN); sus = lambda a, b: np.zeros(int(R.uniform(a, b) * ORAN), np.float32)
    for s in L:
        x = soz[s]; k = 'sinav' if x['k'] == 'sinav' else 'ayar' if zlib.crc32(str(s).encode()) % 10 == 0 else 'egitim'
        for c in range(cesit if x['t'] != 'gunluk' else max(1, cesit - 1)) if k == 'egitim' else range(1):
            if s in AT: continue
            y = ses[s]; uc = SON.get(s, len(y) / ORAN); h = R.uniform(.87, 1.24 if x['t'] == 'ad' else 1.14) if R.random() < .6 and k == 'egitim' else 1
            if h != 1: y = hizla(y, h)
            if 10000 <= s < 20000 and x['t'] == 'ad' and s not in SON: continue
            if x['t'] == 'ad':
                z = R.random(); on = sus(1.5, 1.7) if z < .5 else np.concatenate([sus(.5, .6), (konus(x['k'], 20000) if z < .85 or x['k'] == 'sinav' else ses[R.choice(yak)][-20000:]) * R.uniform(.5, 1.2), sus(.03, .5)])
                if len(on) < 24000: on = np.concatenate([np.zeros(24000 - len(on), np.float32), on])
                ar = np.concatenate([sus(.02, .35), konus(x['k'])[:9000]]) if R.random() < .5 else sus(.6, .7); a, b = len(on), len(on) + int(uc / h * ORAN); y = np.concatenate([on, y, ar])[:b + 14000]
            else: a, b = 24000, 24000 + len(y); y = np.concatenate([sus(1.5, 1.5) if R.random() < .6 else np.pad(konus(x['k'], 20000), (24000, 0))[-24000:], y, sus(.4, .5)])
            X.append(E(karistir(y, (a, b))).astype(np.float16)); M.append((s, dict(ad=0, yakin=1, gunluk=2)[x['t']], dict(egitim=0, ayar=1, sinav=2)[k], b / ORAN))
    for i in range(int(len(L) / 40) + 6):                # yalniz muzik, yalniz gurultu, ust uste konusma
        b = [MUZ[R.integers(len(MUZ))], renkli(R, 10 * ORAN, R.uniform(0, 2)), UST[R.integers(len(UST))]][i % 3]; X.append(E(ton(R, b) * 32768 * 10 ** (R.uniform(-45, -14) / 20) + renkli(R, len(b), 1) * 3).astype(np.float16)); M.append((-1, 3, 1 if i % 10 == 0 else 0, 0))
    np.savez(f'{K}/iz_{TUR}{p}.npz', X=np.concatenate(X), n=np.array([len(x) for x in X]), M=np.array(M)); print(p, 'ses', len(L), 'akis', len(X), 'iz', sum(map(len, X)), flush=True)
