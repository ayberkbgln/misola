"""Sozleri seslendirir. Kullanim: uret.py <seslendirici klasoru> <sozler.json> <klasor> <parca> <kac parca> <is parcacigi>"""
import sys, json, os, time, unicodedata
sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from soyle import Supertonic, KOK, i64, f1
soz, yer, p, kac, isci = json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3], *map(int, sys.argv[4:7])
A = Supertonic('F1', 1); A.adim = 6
ST = {}
for v in [c + str(i) for c in 'FM' for i in range(1, 6)]:
    s = json.loads((KOK / f'supertonic3/voice_styles/{v}.json').read_text('utf-8')); ST[v] = [np.array(s[k]['data'], np.float32).reshape(s[k]['dims']) for k in ('style_ttl', 'style_dp')]
def soyle(x):
    ttl, dp = (sum(w * ST[v][j] for v, w in x['v'].items()) for j in (0, 1))
    c = f"<{x['d']}>" + unicodedata.normalize('NFKD', x['c']) + f"</{x['d']}>"; ids = i64([A.iz[ord(q)] for q in c if ord(q) < len(A.iz)]); m = np.ones((1, 1, ids.shape[1]), np.float32)
    sure = A.g['duration_predictor'].run(None, dict(text_ids=ids, style_dp=dp, text_mask=m))[0] / (1.05 * x['h'])
    emb = A.g['text_encoder'].run(None, dict(text_ids=ids, style_ttl=ttl, text_mask=m))[0]; n = int(sure[0] * A.oran); T = (n + A.boy - 1) // A.boy
    z = np.random.default_rng(5000 + x['s']).standard_normal((1, A.D, T), dtype=np.float32); lm = np.ones((1, 1, T), np.float32)
    for k in range(A.adim): z = A.g['vector_estimator'].run(None, dict(noisy_latent=z, text_emb=emb, style_ttl=ttl, latent_mask=lm, text_mask=m, current_step=f1(k), total_step=f1(A.adim)))[0]
    y = A.g['vocoder'].run(None, dict(latent=z))[0].reshape(-1)[:n]
    q = int(round(len(y) * 16000 / A.oran)); y = np.fft.irfft(np.fft.rfft(y)[:q // 2 + 1], q) * q / len(y)        # 16 kHz
    e = np.abs(y) > .02 * np.abs(y).max(); i = np.flatnonzero(e); y = y[max(0, i[0] - 160):i[-1] + 320]                # bastaki ve sondaki sessizlik gider
    return (y / np.abs(y).max() * 22000).astype(np.int16)
L = [x for i, x in enumerate(soz) if i % kac == p]; t0 = time.time()
with ThreadPoolExecutor(isci) as h:
    for b in range(0, len(L), 200):
        f = f'{yer}/{p}_{b:05d}.npz'
        if os.path.exists(f): continue
        g = L[b:b + 200]; np.savez(f, **{str(x['s']): y for x, y in zip(g, h.map(soyle, g))}); print(p, b + len(g), '/', len(L), round(time.time() - t0), 'sn', flush=True)
