"""Öneriler ne kadar yerinde? Hiç görülmemiş notlar, değişik konuları açık kullanıcılara verilir.
Kullanım: sinav_oneri.py sozlu|sinav|son|kor|urun [goster]"""
import json, sys
from pathlib import Path
from ortak import GECICI
from misola.anlam import Anlam, oz
from misola.hazir import KONU
from misola.konu import Yer
V = Path(__file__).parent / 'veri'; oku = lambda f: json.load(open(V / f'konu_{f}.json', encoding='utf-8')); D = [n for n in oku(sys.argv[1]) if n['d'] == 'tr']; E = [n for n in oku('egitim') if n['d'] == 'tr']; A = Anlam(GECICI); AD = {b['tr']: a for a, b in KONU.items()}; BENIM = {'Mutfak tamiri': 'ev', 'Balkon bostanı': 'bahce', 'Sahaf gezileri': 'kultur', 'Bisiklet': 'spor'}
gun = lambda ad, n: [(ad, q['m']) for q in E if q['k'] == AD[ad]][-n:]; kisi = [(n['konu'], n['metin']) for n in oku('kisi')[0]['notlar'] if n['konu'] != '?']
HAL = {'hiç konu yok': [], 'yalnız Araba': gun('Araba', 3), 'Araba, Alışveriş, Aile, Teknoloji': [q for k in ('Araba', 'Alışveriş', 'Aile ve arkadaşlar', 'Teknoloji') for q in gun(k, 3)], 'on günlük konu': [q for k in [*AD][:10] for q in gun(k, 5)], 'kendi adlarıyla sekiz konu': kisi + gun('Araba', 4)}
A.y = {oz(m): v for L in [list({m: 1 for q in HAL.values() for k, n in q for m in (k, n)} | {n['m']: 1 for n in D})] for m, v in zip(L, A.yon(L))}
for ad, g in HAL.items():
    y = Yer(None, A); y.kur(g, sorted({k for k, _ in g})); dog = lambda n, a: (AD | BENIM).get(a, '-') in (n['k'], n.get('k2')); yer = yan = ilk = iki = bos = on = kot = yok = yokyer = 0; kotu = []
    for n in D:
        konu, _, o = y.yerlestir(n['m'], A.y[oz(n['m'])])
        if n['k'] == 'yok': yok += bool(o); yokyer += bool(konu); kotu += [(n['m'], n['k'], konu, o)] if konu or o else []; continue
        if konu: yer += 1; yan += not dog(n, konu); kotu += [(n['m'], n['k'], konu, o)] * (not dog(n, konu)); continue
        on += len(o); kot += sum(not dog(n, a) for a in o); ilk += bool(o) and dog(n, o[0]); iki += any(dog(n, a) for a in o); bos += not o
        if o and not dog(n, o[0]): kotu.append((n['m'], n['k'], konu, o))
    var = sum(n['k'] != 'yok' for n in D)
    print(f'{ad}: {var} konulu not | kendiliğinden yerleşen {yer}, yanlış {yan} | kalan {var - yer}: ilk öneri doğru {ilk}, ikisinden biri {iki}, önerisiz {bos} | {on} önerinin {kot} tanesi ilgisiz | konusuz {len(D) - var} notta öneri {yok}, yerleşen {yokyer}')
    if 'goster' in sys.argv: [print('     ', *q) for q in kotu]
