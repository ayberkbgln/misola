"""Hazır konuların öğretilmesi: anlam/konular.npz dosyasını yazar. Notlar GPT'nin yazdığı uydurma notlardır, kullanıcının notu değildir.
Kullanım: konu_egit.py                   (eğitir, kendi içinde sınar, dosyayı yazar)
          konu_egit.py sinav|sozlu       (hiç görmediği notlarla sınar; sinav: GPT'nin kısa ve zor notları, sozlu: Claude'un konuşma gibi cümleleri)"""
import collections, json, sys
from pathlib import Path
from ortak import GECICI
import numpy as np
from misola.anlam import KLASOR, Anlam
from misola.hazir import KONU, SAY, Hazir, izler
V = Path(__file__).parent / 'veri'; AD = [*KONU, 'yok']; A = Anlam(GECICI)
def oku(f):
    D = json.load(open(V / f, encoding='utf-8')); return D, A.yon([n['m'] for n in D])
def hedef(D):
    """İki konuya da uyan notta ikinci konu da biraz doğru sayılır."""
    Y = np.zeros((len(D), len(AD)))
    for i, n in enumerate(D):
        k2 = n.get('k2'); Y[i, AD.index(n['k'])] = .7 if k2 in AD else 1
        if k2 in AD: Y[i, AD.index(k2)] = .3
    return Y
def bir(X): return X / np.linalg.norm(X, axis=1, keepdims=True)
def seyrek(D):
    """Hangi notta hangi kelime izi var: (not, iz, ağırlık)."""
    L = [izler(n['m']) for n in D]; return np.repeat(np.arange(len(L)), [len(q) for q in L]), np.array([j for q in L for j in q], int), np.repeat([1 / max(1, len(q)) ** .5 for q in L], [len(q) for q in L])
def kes(S, m): k = m[S[0]]; return (np.cumsum(m) - 1)[S[0][k]], S[1][k], S[2][k]
def topla(x, i, n):
    o = np.zeros((n, x.shape[1])); sr = np.argsort(i, kind='stable'); u, ilk = np.unique(i[sr], return_index=True); o[u] = np.add.reduceat(x[sr], ilk, 0); return o
def p(X, S, A, K): z = X @ A[:-1] + A[-1] + topla(K[S[1]] * S[2][:, None], S[0], len(X)); z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
def egit(X, S, Y, ceza, adim=180):
    """Anlam ve kelime ağırlıkları birlikte öğrenilir."""
    P = [np.zeros((X.shape[1] + 1, Y.shape[1])), np.zeros((SAY, Y.shape[1]))]; M = [[0, 0], [0, 0]]
    for t in range(1, adim + 1):
        d = (p(X, S, *P) - Y) / len(X); G = np.r_[X.T @ d + ceza * P[0][:-1], d.sum(0)[None]], topla(d[S[0]] * S[2][:, None], S[1], SAY) + ceza * P[1]
        for w, g, m, hiz in zip(P, G, M, (.3, .15)): m[0] = .9 * m[0] + .1 * g; m[1] = .999 * m[1] + .001 * g * g; w -= hiz * (1 - t / adim) * (m[0] / (1 - .9 ** t)) / (np.sqrt(m[1] / (1 - .999 ** t)) + 1e-8)
    return P
def yaz(ad, D, P):
    k = [n['k'] for n in D]; k2 = [n.get('k2') for n in D]; e = P.argmax(1); var = [i for i in range(len(D)) if k[i] != 'yok']; yok = [i for i in range(len(D)) if k[i] == 'yok']; b = lambda i: AD[e[i]] in (k[i], k2[i])
    print(f'{ad}: {len(D)} not, konusu olanlarda ilk öneri doğru %{100 * np.mean([b(i) for i in var]):.0f}, ilk ikiden biri doğru %{100 * np.mean([any(AD[j] in (k[i], k2[i]) for j in np.argsort(-P[i])[:2]) for i in var]):.0f}')
    for esik in (.3, .4, .5, .6, .7, .8, .9):
        g = [i for i in range(len(D)) if AD[e[i]] != 'yok' and P[i].max() >= esik]; print(f'   eşik {esik}: konulu notların %{100 * np.mean([i in g for i in var]):.0f} kadarına öneri, yanlış %{100 * np.mean([not b(i) for i in g]) if g else 0:.1f}, konusuz nota öneri %{100 * np.mean([i in g for i in yok]):.0f}')
if __name__ == '__main__':
    if sys.argv[1:2] in (['sinav'], ['sozlu'], ['son'], ['kor'], ['urun']):
        D, X = oku(f'konu_{sys.argv[1]}.json'); H = Hazir(); P = np.array([[dict(H.puan(x, n['m']))[a] for a in AD] for x, n in zip(X, D)]); yaz('SINAV', D, P)
        for d in ('tr', 'en', 'de', 'es', 'fr'): i = [i for i, n in enumerate(D) if n['d'] == d]; yaz(d, [D[j] for j in i], P[i])
        if 'goster' in sys.argv: [print('  ', D[i]['d'], D[i]['k'], '->', AD[P[i].argmax()], round(float(P[i].max()), 2), D[i]['m']) for i in range(len(D)) if AD[P[i].argmax()] not in (D[i]['k'], D[i].get('k2'))]
    else:
        D, X = oku('konu_egitim.json'); o = X.mean(0); X = bir(X - o); Y = hedef(D); S = seyrek(D); par = np.random.default_rng(0).permutation(len(D)) % 3; print(collections.Counter(n['d'] for n in D))
        en = None
        for ceza in (2e-5, 3e-5):
            P = np.zeros_like(Y)
            for q in range(3): e = par != q; P[~e] = p(X[~e], kes(S, ~e), *egit(X[e], kes(S, e), Y[e], ceza))
            k = -(Y * np.log(P + 1e-9)).sum(1).mean(); print('ceza', ceza, 'kayıp', round(k, 3), 'ilk doğru', round(float(np.mean(P.argmax(1) == Y.argmax(1))), 3), flush=True)
            if en is None or k < en[0]: en = k, ceza, P
        yaz('kendi içinde', D, en[2]); W, K = egit(X, S, Y, en[1]); np.savez_compressed(KLASOR / 'konular.npz', W=W[:-1].astype(np.float32), b=W[-1].astype(np.float32), K=K.astype(np.float16), orta=o.astype(np.float32), ad=np.array(AD)); print('yazıldı', (KLASOR / 'konular.npz').stat().st_size // 1024, 'KB, ceza', en[1])
