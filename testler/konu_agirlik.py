"""Kullanıcının kendi açtığı konulara benzerlik ölçüsünün öğretilmesi. veri/konu_kisi.json: dokuz uydurma kişi, konuları kendi adlarıyla.
Notlar sırayla gelir, konu ilk notuyla açılır; her notun yanında o kişinin konularıyla ilgisi olmayan bir günlük not da gelir. Her kişi, ötekilerden öğrenilen ağırlıkla sınanır. Yazdığı satır konu.py içindeki AGIRLIK olur."""
import json, random
from pathlib import Path
from ortak import GECICI
import numpy as np
from misola.anlam import Anlam, oz
from misola.konu import Yer
D = json.load(open(Path(__file__).parent / 'veri/konu_kisi.json', encoding='utf-8')); A = Anlam(GECICI); O = {}
ILGISIZ = dict(zip([p['kisi'] for p in D], [q.split() for q in ('saglik para aile hayvan teknoloji seyahat okul yok', 'araba saglik para seyahat teknoloji bahce okul aile yok', 'araba saglik hayvan aile okul bahce teknoloji yok', 'araba saglik para okul is teknoloji seyahat yok',
    'saglik spor hayvan teknoloji kultur is yok', 'saglik alisveris ev para aile bahce hayvan okul yok', 'araba saglik aile hayvan teknoloji bahce okul yok', 'saglik para alisveris hayvan teknoloji bahce is yok', 'araba saglik para aile hayvan teknoloji spor yok')]))
E = json.load(open(Path(__file__).parent / 'veri/konu_egitim.json', encoding='utf-8')); random.seed(4)
for p in D:
    Q = [q['m'] for q in E if q['d'] == p['dil'] and q['k'] in ILGISIZ[p['kisi']] and not q.get('k2')]; p['notlar'] = [x for n, m in zip(p['notlar'], random.sample(Q, len(p['notlar']))) for x in (n, dict(konu='-', metin=m))]
for p in D:
    T = list({t: 1 for n in p['notlar'] for t in (n['metin'], n['konu'])}); A.y = {oz(t): v for t, v in zip(T, A.yon(T))}; y = Yer(None, A); g, ad = [], []; O[p['kisi']] = []
    for n in p['notlar']:
        if ad: y.kur(g, ad); t = n['metin']; O[p['kisi']].append((y.olcu(t, A.y[oz(t)], y.puan(t)), np.array([float(a == n['konu']) for a in ad]), n['konu'] == '-'))
        if n['konu'] not in '?-': g.append((n['konu'], n['metin'])); ad = ad if n['konu'] in ad else [*ad, n['konu']]
def ogren(L, ceza=3e-3):
    X, Y = np.concatenate([q[0] for q in L]), np.concatenate([q[1] for q in L]); o, s = X.mean(0), X.std(0) + 1e-9; Z = np.c_[(X - o) / s, np.ones(len(X))]; w = np.zeros(Z.shape[1])
    for _ in range(30): p = 1 / (1 + np.exp(-Z @ w)); w -= np.linalg.solve((Z.T * (p * (1 - p))) @ Z / len(Z) + ceza * np.eye(len(w)), Z.T @ (p - Y) / len(Z) + ceza * w)
    return np.r_[w[:-1] / s, w[-1] - (w[:-1] * o / s).sum()]
T = []
for ad, L in O.items():
    w = ogren([q for a, x in O.items() if a != ad for q in x]); G = [(1 / (1 + np.exp(-(X @ w[:-1] + w[-1]))), Y, z) for X, Y, z in L]; T += [(*q, ad) for q in G]
for ad, F in {'günlük': lambda a: a[0] != 'K' or a == 'Kıvrık', 'zor': lambda a: a[0] == 'K' and a != 'Kıvrık'}.items():
    G = [q for q in T if F(q[3])]; var, ilg = [q for q in G if q[1].any()], [q for q in G if q[2]]
    print(f'{ad}: konusu açık {len(var)} notta ilk sıra doğru %{100 * np.mean([y[g.argmax()] for g, y, *_ in var]):.0f}', *(f"   eşik {e}: doğru konu ilk ikide %{100 * np.mean([any(y[i] and g[i] >= e for i in np.argsort(-g)[:2]) for g, y, *_ in var]):.0f}, ilk öneri yanlış %{100 * np.mean([g.max() >= e and not y[g.argmax()] for g, y, *_ in var]):.0f}, ilgisiz nota öneri %{100 * np.mean([g.max() >= e for g, *_ in ilg]):.0f}" for e in (.1, .15, .2, .25, .3, .4, .5)), sep='\n')
print('AGIRLIK', np.round(ogren([q for x in O.values() for q in x]), 2).tolist())
