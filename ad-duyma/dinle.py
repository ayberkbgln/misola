"""Misola'nin kulagi. Sesi parca parca alir, adini duyunca haber verir. Yalniz numpy ve onnxruntime."""
import numpy as np
from ozellik import Iz

class Karar:
    def __init__(s, yol):
        z = np.load(yol); s.N, s.ort, s.sap = int(z['N']), z['ort'], z['sap']; s.W, s.B = [z[f'W{i}'] for i in range(3)], [z[f'B{i}'] for i in range(3)]; s.esik = float(z['esik']) if 'esik' in z.files else 1.; s.emin = float(z['emin']) if 'emin' in z.files else 2.5
    def __call__(s, X):                                  # [T, 96] -> [T-N+1] puan
        X = ((X - s.ort) / s.sap).astype(np.float32); x = X[np.arange(s.N - 1, len(X))[:, None] + np.arange(1 - s.N, 1)].reshape(-1, s.N * 96)
        for w, b in zip(s.W[:2], s.B[:2]): x = np.maximum(x @ w + b, 0)
        return (x @ s.W[2] + s.B[2])[:, 0]

class Kulak:
    """ver(int16 olceginde ses) -> 'emin' (hemen uyan), 'supheli' (guclu modele sor) ya da None"""
    def __init__(s, iz, karar, esik=None, emin=None):
        s.iz, s.k, s.esik, s.emin = iz, karar, karar.esik if esik is None else esik, karar.emin if emin is None else emin; R = np.random.default_rng(0)
        s.kal = np.zeros(0, np.float32); s.on = R.standard_normal(480) * 4; m = iz.mel(R.standard_normal(480 + 1280 * 40) * 4); s.m = m[-76:]
        s.x = iz.pencere(np.stack([m[-76 - 8 * j:len(m) - 8 * j] for j in range(karar.N - 1, -1, -1)])); s.onceki, s.sus, s.sor, s.puan = -9., 0, 0, -9.
    def ver(s, p):
        s.kal = np.concatenate([s.kal, p.astype(np.float32)]); c = None
        while len(s.kal) >= 1280:
            y, s.kal = np.concatenate([s.on, s.kal[:1280]]), s.kal[1280:]; s.on = y[-480:]
            s.m = np.concatenate([s.m, s.iz.mel(y)])[-76:]; s.x = np.concatenate([s.x, s.iz.pencere(s.m[None])])[-s.k.N:]
            q = float(s.k(s.x)[0]); s.puan, s.onceki = (q + s.onceki) / 2, q; s.sus -= 1; s.sor -= 1
            if s.sus > 0: continue
            if s.puan > s.emin: s.sus = s.sor = 15; c = 'emin'                  # 1,2 saniye icinde ikinci kez uyanmaz
            elif s.puan > s.esik and s.sor <= 0 and c is None: s.sor = 15; c = 'supheli'
        return c
