"""Kucuk modeli egitir (yalniz numpy). Kullanim: egit.py <oww klasoru> <cikti.npz> <pencere> <adim> <tohum>"""
import sys, glob, time
import numpy as np
from ozellik import bitis
K, cikti, N, ADIM, TOH = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); R = np.random.default_rng(TOH); t0 = time.time()
X, bas, M, o = [], [], [], 0
for f in sorted(glob.glob(K + '/iz_*.npz')):
    z = np.load(f); X.append(z['X'].astype(np.float32)); n = z['n']; bas += [(o + a, b) for a, b in zip(np.cumsum(n) - n, n)]; o += n.sum(); M.append(z['M'])
X, M = np.concatenate(X), np.concatenate(M); ort, sap = X.mean(0), X.std(0) + 1e-3; X = (X - ort) / sap
idx, et, tur, kum, akis = [], [], [], [], []
for q, ((a, n), (s, t, k, b)) in enumerate(zip(bas, M)):
    i = np.arange(N - 1, n); u = bitis(i) - b
    e = np.where((u > -.05) & (u < .33), 1, np.where(u < -.32, 0, -1)) if t == 0 else np.zeros(len(i), int)
    v = e >= 0; idx.append(a + i[v]); et.append(e[v]); tur.append(np.full(v.sum(), t)); kum.append(np.full(v.sum(), k)); akis.append(np.full(v.sum(), q))
idx, et, tur, kum, akis = map(np.concatenate, (idx, et, tur, kum, akis))
def al(i): return X[(idx[i][:, None] + np.arange(1 - N, 1))].reshape(len(i), -1)
D = [N * 96, 96, 48, 1]; W = [R.standard_normal((a, b)) * np.sqrt(2 / a) for a, b in zip(D, D[1:])]; W[2] *= .1; B = [np.zeros(b) for b in D[1:]]
W, B = [w.astype(np.float32) for w in W], [b.astype(np.float32) for b in B]; P = W + B; m1, m2 = [np.zeros_like(p) for p in P], [np.zeros_like(p) for p in P]
def ileri(x): 
    for w, b in zip(W[:2], B[:2]): x = np.maximum(x @ w + b, 0)
    return (x @ W[2] + B[2])[:, 0]
def hepsi(i): return np.concatenate([ileri(al(i[a:a + 8192])) for a in range(0, len(i), 8192)]) if len(i) else np.zeros(0)
eg = kum == 0; po = np.flatnonzero(eg & (et == 1)); ne = [np.flatnonzero(eg & (et == 0) & (tur == t)) for t in range(4)]; zor = None
print('ornek ad', len(po), 'ad degil', [len(x) for x in ne], flush=True); G = 256
for k in range(ADIM):
    if k and k % (ADIM // 5) == 0:                      # modelin en cok yanildigi sesler daha sik gosterilir
        h = np.concatenate([R.choice(x, min(len(x), 60000), False) for x in ne]); zor = h[np.argsort(-hepsi(h))[:8000]]
    i = np.concatenate([R.choice(po, G)] + [R.choice(x, n) for x, n in zip(ne, (128, 256, 192, 64))] + ([R.choice(zor, 384)] if zor is not None else [])); y = et[i].astype(np.float32); x0 = al(i)
    x0 = x0 + R.standard_normal(x0.shape, np.float32) * .15; mk = (R.random((len(i), N, 1)) > .04); x0 = (x0.reshape(len(i), N, 96) * mk).reshape(len(i), -1)
    a1 = np.maximum(x0 @ W[0] + B[0], 0); d1 = (R.random(a1.shape) > .3) / .7; h1 = (a1 * d1).astype(np.float32); a2 = np.maximum(h1 @ W[1] + B[1], 0); d2 = (R.random(a2.shape) > .2) / .8; h2 = (a2 * d2).astype(np.float32)
    p = 1 / (1 + np.exp(-(h2 @ W[2] + B[2])[:, 0])); ag = np.where(y == 1, 1.6, 1.); g = ((p - (y * .98 + .01)) * ag / len(i)).astype(np.float32)[:, None]
    g2 = (g @ W[2].T) * d2 * (a2 > 0); g1 = (g2 @ W[1].T) * d1 * (a1 > 0); gr = [x0.T @ g1, h1.T @ g2, h2.T @ g, g1.sum(0), g2.sum(0), g.sum(0)]
    lr = 1.2e-3 * min(1, (k + 1) / 100) * .5 * (1 + np.cos(np.pi * k / ADIM)) + 1e-5
    for j, (q, d) in enumerate(zip(P, gr)):
        m1[j] = .9 * m1[j] + .1 * d; m2[j] = .999 * m2[j] + .001 * d * d; q -= (lr * ((m1[j] / (1 - .9 ** (k + 1))) / (np.sqrt(m2[j] / (1 - .999 ** (k + 1))) + 1e-8) + (.02 * q if j < 3 else 0))).astype(np.float32)
np.savez(cikti, ort=ort, sap=sap, N=N, **{f'W{i}': w for i, w in enumerate(W)}, **{f'B{i}': b for i, b in enumerate(B)})
def tepe(k, t):                                        # her akisin en yuksek puani (iki izin ortalamasi)
    v = np.flatnonzero((kum == k) & (tur == t) & ((et == 1) | (t != 0))); 
    if not len(v): return np.zeros(0)
    s = hepsi(v); c = np.where(np.r_[True, akis[v][1:] != akis[v][:-1]], s, (s + np.r_[0, s[:-1]]) / 2); u = np.unique(akis[v], return_inverse=True)[1]; r = np.full(u.max() + 1, -99.); np.maximum.at(r, u, c); return r
for e in (0, 1, 2, 3): print('esik', e, *(f"{ad}: ad {np.mean(tepe(k, 0) > e):.3f} benzer {np.mean(tepe(k, 1) > e):.3f} konusma {np.mean(tepe(k, 2) > e):.3f} ({len(tepe(k, 0))}/{len(tepe(k, 1))}/{len(tepe(k, 2))}) |" for ad, k in (('ayar', 1), ('yeni sesler', 2))), 'muzik', round(float(np.mean(tepe(0, 3) > e)), 3))
print(round(time.time() - t0), 'sn', flush=True)
