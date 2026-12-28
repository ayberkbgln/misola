"""Cumle icinde adin nerede bittigini ilk modelle bulur. Kullanim: hizala.py <oww> <model.npz>  ->  <oww>/son.json"""
import sys, json, glob
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from ozellik import Iz, bitis
from dinle import Karar
K = sys.argv[1]; E, k = Iz(K + '/indir'), Karar(sys.argv[2]); T = {x['s']: x['t'] for f in glob.glob(K + '/soz*.json') for x in json.load(open(f, encoding='utf-8'))}
def tepe(y):
    y = np.concatenate([np.zeros(28800), y, np.zeros(9600)]) + np.random.default_rng(1).standard_normal(len(y) + 38400) * 5; q = k(E(y)); q = np.r_[-9, (q[1:] + q[:-1]) / 2]; i = int(np.argmax(q)); return bitis(i + k.N - 1) - 1.8, q[i]
def oku(d, f): return [(int(a), z[a]) for g in sorted(glob.glob(K + d)) for z in [np.load(g)] for a in z.files if f(int(a))]
with ThreadPoolExecutor(4) as h:
    A = oku('/ses/0_00[02]*.npz', lambda s: T[s] == 'ad')[:150]; kay = float(np.median([t - len(y) / 16000 for (_, y), (t, q) in zip(A, h.map(lambda a: tepe(a[1]), A)) if q > 1]))
    C = oku('/ses2/*.npz', lambda s: T[s] == 'ad'); son = {}
    for (s, y), (t, q) in zip(C, h.map(lambda a: tepe(a[1]), C)):
        if q > 0 and .25 < t - kay < 1.5: son[s] = round(t - kay, 3)
json.dump(son, open(K + '/son.json', 'w')); print('kayma', round(kay, 3), 'bulunan', len(son), '/', len(C), 'ad suresi orta', np.median(list(son.values())) if son else None)
