"""Seslendiricinin bozdugu ad kayitlarini ayiklar (kesik, bos, baska soz). Kullanim: ele.py <oww> <model.npz>  ->  <oww>/at.json"""
import sys, json, glob
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from ozellik import Iz
from dinle import Karar
K = sys.argv[1]; E, k = Iz(K + '/indir'), Karar(sys.argv[2]); T = {x['s']: x for f in glob.glob(K + '/soz*.json') for x in json.load(open(f, encoding='utf-8'))}
L = [(int(a), z[a]) for g in glob.glob(K + '/ses*/*.npz') for z in [np.load(g)] for a in z.files if T[int(a)]['t'] == 'ad' and not 10000 <= int(a) < 20000]
def puan(a):
    s, y = a; n = len(y) / 16000
    if not .3 <= n <= .95: return s, -9.
    if T[s]['k'] == 'sinav': return s, 9.                 # sinav sesleri modele gore secilmez, yalniz boyuna bakilir
    q = k(E(np.concatenate([np.zeros(32000), y, np.zeros(9600)]) + np.random.default_rng(1).standard_normal(len(y) + 41600) * 6)); return s, float(((q[1:] + q[:-1]) / 2).max())
with ThreadPoolExecutor(6) as h: R = list(h.map(puan, L))
at = [s for s, q in R if q < .5]; json.dump(at, open(K + '/at.json', 'w')); print('ad', len(R), 'atilan', len(at), 'yavas listede', sum(s >= 20000 for s in at), 'uzunlugu dogru ama puani dusuk', sum(-9 < q < .5 for _, q in R))
