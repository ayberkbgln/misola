"""Ses izi: dönen bir tel demeti. Sesin gürlüğü demetin doğduğu uçtan ötekine yol alır."""
import math
import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QLinearGradient, QPen, QPolygonF
from shiboken6 import VoidPtr

from .ortak import renk

_U = {}


def cokgen(x, y):
    q = QPolygonF()
    if not len(x):
        return q
    q.resize(len(x))
    m = np.frombuffer(VoidPtr(q.data(), len(x) * 16, True), np.float64).reshape(-1, 2)
    m[:, 0], m[:, 1] = x, y
    return q


def gecis(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sahte_ses(s):
    """Mikrofon yokken konuşma gibi inip çıkan gürlük."""
    h = .5 + .5 * np.sin(s * 6.4 + 1.5 * np.sin(s * 1.7))
    return h ** 1.6 * np.maximum(.2, .6 + .4 * np.sin(s * 2.1 + 2 * np.sin(s * .83)))


def tel(p, X, Y, guc, an, c, sicak=None, n=27, ses=None, bas=0., son=1., tur=1.7, acik=3.3, hiz=1.5, ince=3., kalin=1.9, o=1., hale=1., kacak=None, dugum=False):
    """X, Y: orta çizginin noktaları. guc: her noktadaki yükseklik. ses: her noktadaki gürlük (0..1) ya da None (sakin)."""
    A = len(X) - 1
    i0, i1 = round(bas * A), round(son * A)
    if i1 - i0 < 2 or o <= .003:
        return
    t = np.linspace(0, 1, A + 1)
    dx, dy = np.gradient(X), np.gradient(Y)
    b = np.hypot(dx, dy) + 1e-9
    U, V = -dy / b, dx / b
    G = guc * (.22 + .78 * (.45 if ses is None else ses))
    i = np.arange(A + 1)
    E = (gecis(0, A * .16, i1 - i) if i1 < A else 1) * (gecis(0, A * .12, i - i0) if i0 > 0 else 1)
    u = np.linspace(0, 1, n)[:, None]
    a = u * acik + t * tur * 2 * math.pi - an * hiz
    w = G * (.78 * np.sin(a) + .34 * np.sin(a * 1.7 + t * 5 - an * 2.3 + u * 2.2)) + (u - .5) * ince
    if kacak is not None:
        for k in range(2, n, 6):
            q = 1 + k // 6
            w[k] += kacak * np.sin(t * (3.4 + q * .9) - an * (.55 + q * .12) + q * 2.1)
    w = w * E * (gecis(0, .14, t) if dugum else 1)      # dugum: iki yana açılan demetler ortada tam birleşir
    XX, YY = X + U * w, Y + V * w
    g = QLinearGradient(X[i0], Y[i0], X[i1], Y[i1])

    def firca(al):
        g.setStops([(0, renk(sicak or c, al)), (.45, renk(c, al)), (1, renk(c, al))])
        return g
    cek = {n // 2: 1., int(n * .12): .7}
    ince_ = QPen()                                      # ince teller düz renk ve 1 px: Qt bunları çok daha hızlı çizer
    ince_.setCosmetic(True)
    ince_.setWidthF(1)
    kal = QPen()
    kal.setCapStyle(Qt.PenCapStyle.RoundCap)
    kal.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    for k in range(n):
        yol = cokgen(XX[k, i0:i1 + 1], YY[k, i0:i1 + 1])
        if k not in cek:
            ince_.setColor(renk(c, (.14 + .4 * math.sin(k / (n - 1) * math.pi) ** 1.5) * o))
            p.setPen(ince_)
            p.drawPolyline(yol)
            continue
        for en, al in ((12, .07 * hale), (5, .12 * hale))[k != n // 2:] if hale else ():
            kal.setBrush(renk(c, al * o))
            kal.setWidthF(en)
            p.setPen(kal)
            p.drawPolyline(yol)
        kal.setWidthF(kalin)
        kal.setBrush(firca(cek[k] * o))
        p.setPen(kal)
        p.drawPolyline(yol)
