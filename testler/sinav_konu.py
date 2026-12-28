"""Konu yerleştirme sınavı. Notlar sırayla gelir, her not yalnız kendinden öncekilere bakılarak yerleştirilir.
Kullanım: sinav_konu.py <sinav.json> ayar|sinav [kelime]   (kelime: anlam modeli olmadan)"""
import json, sys
from ortak import GECICI
from misola.anlam import Anlam, oz
from misola.konu import Yer
D = json.load(open(sys.argv[1], encoding='utf-8')); D = [D[0], D[3]] if sys.argv[2] == 'ayar' else [x for i, x in enumerate(D) if i not in (0, 3)]
A = None if 'kelime' in sys.argv else Anlam(GECICI)
if A:
    H = list({t: 1 for p in D for n in p['notlar'] for t in (n['metin'], n['konu'])}); A.y = {oz(t): v for t, v in zip(H, A.yon(H))}
def kos(p):
    y, g, o = Yer(None, A), [], []; adlar = sorted({n['konu'] for n in p['notlar']} - {'?'})
    for n in p['notlar']:
        y.kur(g, adlar); v = A and A.bul(n['metin']); konu, _, oner = y.yerlestir(n['metin'], v); o.append((n['konu'], konu, oner or [konu]))
        if n['konu'] != '?': g.append((n['konu'], n['metin']))
    return o
O = [(p['kisi'], p['dil'], kos(p)) for p in D]
for ad, dil, o in O + [('TOPLAM', '', [x for _, _, o in O for x in o])]:
    Y = [x for x in o if x[1]]; B = [x for x in o if x[0] != '?']; d = sum(x[0] == x[1] for x in Y)
    print(f"{ad} {dil}: yerleşen {len(Y)}/{len(o)} = %{100 * len(Y) / len(o):.0f}, yanlış {len(Y) - d}; iki öneriden biri doğru %{100 * sum(x[0] in x[2] for x in B) / len(B):.0f}")
