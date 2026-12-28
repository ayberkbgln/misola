"""Renk, yazı tipi ve küçük çizim yardımcıları. Kurallar DESIGN.md'de."""
import math, re
from pathlib import Path
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPen, QRadialGradient

from ..ayar import KOK
from ..defter import KUTU

ZEMIN, YAZI, IKINCI, SOLUK, CIZGI, BELIRSIZ, UC = '#08090D', '#ECEEF3', '#AEB4BF', '#9AA1AE', '#2A2E37', '#A9C8FF', '#E4F5FF'
KUSKU = '#F0C98A'                                       # Misola'nın emin olmadığı şeyler
GERI_ALINMADI = dict(degismis='Not sonradan değişmiş, dokunmadım.', kilitli='Dosya başka bir programda açık, geri alamadım.', olmadi='Geri alamadım, notlar olduğu yerde duruyor.')
_aile = {}


def yazitipleri():
    """`yazitipi` klasöründeki Geologica ve Hanken Grotesk varsa onlar, yoksa Windows'un kendi yazı tipi."""
    for y in sorted((KOK / 'yazitipi').glob('*.ttf')):
        n = QFontDatabase.addApplicationFont(str(y))
        L = QFontDatabase.applicationFontFamilies(n) if n >= 0 else []
        if L:
            a = min(L, key=len)                         # liste her kalınlığı ayrı aile gibi de sayıyor, yalın adı en kısası
            _aile['baslik' if 'Geologica' in a else 'govde'] = a


def tip(px, kalin=400, baslik=False, aralik=0.):
    f = QFont(_aile.get('baslik' if baslik else 'govde', 'Segoe UI Variable'))
    f.setPixelSize(round(px))
    f.setWeight(QFont.Weight(kalin))
    if f.family() == 'Segoe UI Variable':
        f.setVariableAxis(QFont.Tag('opsz'), min(36., max(5., px * .75)))
        f.setVariableAxis(QFont.Tag('wght'), float(kalin))
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, px * (aralik or (-.018 if baslik else 0)))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def renk(h, o=1.):
    c = QColor(h)
    c.setAlphaF(max(0., min(1., o)))
    return c


def karis(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * t) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))).name()


def gec(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def yay(t):
    """cubic-bezier(.2,.8,.2,1): hızlı başlar, yumuşak durur."""
    lo, hi = 0., 1.
    for _ in range(14):
        m = (lo + hi) / 2
        if 3 * .2 * m * (1 - m) ** 2 + 3 * .2 * m * m * (1 - m) + m ** 3 < t:
            lo = m
        else:
            hi = m
    m = (lo + hi) / 2
    return 0. if t <= 0 else 1. if t >= 1 else 3 * .8 * m * (1 - m) ** 2 + 3 * m * m * (1 - m) + m ** 3


def isik(p, x, y, r, c, o):
    g = QRadialGradient(x, y, r)
    g.setColorAt(0, renk(c, o))
    g.setColorAt(1, renk(c, 0))
    p.fillRect(QRectF(x - r, y - r, 2 * r, 2 * r), g)


def kutu(p, r, yari, dolgu=None, cizgi=None):
    y = QPainterPath()
    y.addRoundedRect(QRectF(r).adjusted(.5, .5, -.5, -.5), yari, yari)
    if dolgu is not None:
        p.fillPath(y, QColor(dolgu))
    if cizgi is not None:
        p.strokePath(y, QPen(QColor(cizgi), 1))


def ek(ad, tur='e'):
    """Bahçe’ye, Yeni ev’e, Araba’ya, Gelen Kutusu’na."""
    if ad == KUTU:
        return ad + '’na'
    s = [c for c in ad.lower() if c in 'aıoueiöü']
    if not s or not ad[-1].isalpha():
        return ad + ' konusuna'
    return f"{ad}’{'y' if ad[-1].lower() in 'aıoueiöü' else ''}{'a' if s[-1] in 'aıou' else 'e'}"


def isaret(p, x, y, c=YAZI, o=1., b=1., kalin=1.6):
    """Misola'nın işareti: üç tel tek uca toplanır."""
    p.save()
    p.translate(x, y)
    p.scale(b, b)
    p.setPen(QPen(renk(c, o), kalin, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for d in ('M1 3 C5 3 5 8 9 8 S13 3 17 5 S22 11 33 11', 'M1 11 C5 8 6 14 10 13 S14 11 18 11 L33 11', 'M1 19 C5 19 5 14 9 15 S13 18 17 15 S22 11 33 11'):
        p.drawPath(svg(d))
    p.restore()


def svg(d):
    """M, L, C, S komutları yeter."""
    y, son = QPainterPath(), None
    for k, s in re.findall(r'([MLCS])([^MLCS]*)', d):
        n = [float(q) for q in re.findall(r'-?[\d.]+', s)]
        q = [QPointF(a, b) for a, b in zip(n[::2], n[1::2])]
        if k == 'M':
            y.moveTo(q[0])
            q = q[1:]
            k = 'L'
        if k == 'L':
            for a in q:
                y.lineTo(a)
            son = None
        else:
            i = 0
            while i < len(q):
                if k == 'C':
                    a, b, c = q[i:i + 3]
                    i += 3
                else:
                    u = y.currentPosition()
                    a, (b, c) = (u * 2 - son if son is not None else u), q[i:i + 2]
                    i += 2
                y.cubicTo(a, b, c)
                son = b
    return y
