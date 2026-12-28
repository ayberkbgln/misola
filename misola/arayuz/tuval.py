"""Pencere parçaları: çizilen yüzey, tıklanan bölgeler, açılır seçici."""
import re
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen, QTextLayout, QTextOption
from PySide6.QtWidgets import QFrame, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from ..defter import kat
from .ortak import BELIRSIZ, CIZGI, IKINCI, KUSKU, SOLUK, YAZI, karis, kutu, renk, tip

BICIM = '''QScrollArea,QScrollArea>QWidget>QWidget{background:transparent;border:0}
QScrollBar:vertical{background:transparent;width:10px;margin:4px 2px}QScrollBar::handle:vertical{background:#2A2E37;border-radius:3px;min-height:40px}QScrollBar::handle:vertical:hover{background:#434956}
QScrollBar::add-line,QScrollBar::sub-line,QScrollBar::add-page,QScrollBar::sub-page{background:none;height:0}
QLineEdit{background:rgba(255,255,255,13);border:1px solid rgba(255,255,255,18);border-radius:12px;color:#ECEEF3;padding:0 16px;selection-background-color:#35507E}QLineEdit:focus{border-color:rgba(143,184,255,150)}
QPlainTextEdit{background:transparent;border:0;color:#ECEEF3;selection-background-color:#35507E}'''


def sar(yazi, f, en, en_cok=2):
    """Yazıyı satırlara böler, sığmayanı üç noktayla keser."""
    o, m = [], QFontMetricsF(f)
    yazi = ' '.join(yazi.split())
    d = QTextLayout(yazi, f)
    d.setTextOption(QTextOption(Qt.AlignmentFlag.AlignLeft))
    d.beginLayout()
    while True:
        s = d.createLine()
        if not s.isValid():
            break
        s.setLineWidth(en)
        a, n = s.textStart(), s.textLength()
        if len(o) == en_cok - 1 and a + n < len(yazi):
            o.append(m.elidedText(yazi[a:], Qt.TextElideMode.ElideRight, en))
            break
        o.append(yazi[a:a + n].rstrip())
    d.endLayout()
    return o


class Tuval(QWidget):
    """Kendini çizen yüzey. `ciz` her çağrıda tıklanabilir bölgeleri yeniden kurar."""
    def __init__(s, ust=None):
        super().__init__(ust)
        s.setMouseTracking(True)
        s.bolge, s.uz, s.basili = [], None, None

    def paintEvent(s, e):
        p = QPainter(s)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s.bolge = []
        s.ciz(p)
        p.end()

    def bul(s, q):
        return next(((r, f) for r, f in reversed(s.bolge) if r.contains(q)), None) if q is not None else None

    def ustunde(s, r):
        return s.uz is not None and QRectF(r).contains(s.uz) and s.isEnabled()

    def mouseMoveEvent(s, e):
        s.uz = e.position()
        s.setCursor(Qt.CursorShape.PointingHandCursor if s.bul(s.uz) else Qt.CursorShape.ArrowCursor)
        s.update()

    def leaveEvent(s, e):
        s.uz = None
        s.update()

    def mousePressEvent(s, e):
        s.setFocus()
        b = s.bul(e.position()) if e.button() == Qt.MouseButton.LeftButton else None
        if b:
            s.tus = e.modifiers()
            b[1]()

    def yazi(s, p, x, y, t, f, c=YAZI, o=1.):
        p.setFont(f)
        p.setPen(renk(c, o))
        p.drawText(QPointF(x, y), t)
        return QFontMetricsF(f).horizontalAdvance(t)

    def dugme(s, p, x, y, t, f, c=YAZI, cerceve=None, sag=False, dolu=None, px=15, boy=44):
        """Sol üst köşesi x, y olan düğme (sag=True ise sağ üst). Dönen: genişlik."""
        a = tip(px, 500)
        en = QFontMetricsF(a).horizontalAdvance(t) + 28
        r = QRectF(x - en if sag else x, y, en, boy)
        if dolu or cerceve or s.ustunde(r):
            kutu(p, r, 12, renk(dolu or c, .16 if dolu and s.ustunde(r) else .1) if dolu or s.ustunde(r) else None, renk(cerceve, .5) if cerceve else None)
        p.setFont(a)
        p.setPen(QColor(c))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, t)
        s.bolge.append((r, f))
        return en


def dalga_ciz(p, x, y, en, d, c, boy=34, o=1.):
    """Notun ses izi, küçük çubuklarla. Sesi olmayan notta düz ince çizgi."""
    p.setPen(Qt.PenStyle.NoPen)
    if not d:
        p.setBrush(renk(c, .35 * o))
        p.drawRoundedRect(QRectF(x, y - .75, en, 1.5), .75, .75)
        return
    a = en / len(d)
    p.setBrush(renk(c, o))
    for i, v in enumerate(d):
        h = 2 + (boy - 4) * v / 100
        p.drawRoundedRect(QRectF(x + i * a + (a - 2) / 2, y - h / 2, 2, h), 1, 1)


def kusku_ciz(p, x, y, t, f, kusku):
    """Doğru duyulduğundan emin olunmayan sözlerin altı noktalı çizilir. x, y: yazının başladığı yer."""
    m = QFontMetricsF(f)
    k = QPen(QColor(KUSKU), 1.8, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap)
    k.setDashPattern([.01, 2.4])
    p.setPen(k)
    for a, b in kusku_yeri(t, kusku):
        p.drawLine(QPointF(x + m.horizontalAdvance(t[:a]), y + 6), QPointF(x + m.horizontalAdvance(t[:b]), y + 6))


def kusku_yeri(t, kusku):
    """Kuşkulu sözlerin yazıdaki yerleri. Aynı söz iki kez geçiyorsa hangisi olduğu bilinmez, ikisi de işaretlenmez."""
    L = [list(re.finditer(rf'(?<!\w){re.escape(a)}(?!\w)', t, re.I)) for a, _ in kusku]
    return [m[0].span() for m in L if len(m) == 1]


def kaydir(w, ust=None):
    k = QScrollArea(ust)
    k.setWidget(w)
    k.setWidgetResizable(True)
    k.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    k.setFrameShape(QFrame.Shape.NoFrame)
    k.viewport().setAutoFillBackground(False)
    return k


class _Liste(Tuval):
    def __init__(s, sec):
        super().__init__()
        s.sec, s.L, s.i = sec, [], 0

    def koy(s, L):
        s.L, s.i = L, 0
        s.setMinimumHeight(len(L) * 44)
        s.update()

    def ciz(s, p):
        for i, (ad, c, deger) in enumerate(s.L):
            r = QRectF(0, i * 44, s.width(), 44)
            if s.ustunde(r) or i == s.i:
                kutu(p, r, 8, QColor('#1E242E'))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c))
            p.drawEllipse(QRectF(14, r.y() + 18, 8, 8))
            s.yazi(p, 34, r.y() + 28, QFontMetricsF(tip(16)).elidedText(ad, Qt.TextElideMode.ElideRight, s.width() - 46), tip(16))
            s.bolge.append((r, lambda d=deger: s.sec(d)))


class Secici(QWidget):
    """Konu seçer ya da yeni ad yazdırır."""
    secildi = Signal(str)

    def __init__(s, ust, konular, yer, yeni='“{}” konusunu aç', ipucu='Konu ara ya da yeni ad yaz'):
        super().__init__(ust, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        s.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        s.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        s.konular, s.yeni = konular, yeni
        s.setStyleSheet(BICIM)
        d = QVBoxLayout(s)
        d.setContentsMargins(12, 12, 12, 12)
        s.alan = QLineEdit(placeholderText=ipucu)
        s.alan.setFixedHeight(44)
        s.alan.setFont(tip(15))
        s.liste = _Liste(s._sec)
        k = kaydir(s.liste)
        d.addWidget(s.alan)
        d.addWidget(k)
        s.alan.textChanged.connect(s._suz)
        s.alan.returnPressed.connect(lambda: s.liste.L and s._sec(s.liste.L[s.liste.i][2]))
        s.alan.installEventFilter(s)
        s._suz('')
        s.resize(320, min(420, 80 + 44 * max(1, len(s.liste.L))))
        e = ust.screen().availableGeometry()
        s.move(max(e.left() + 8, min(yer.x(), e.right() - s.width() - 8)), yer.y() if yer.y() + s.height() < e.bottom() else max(e.top() + 8, yer.y() - s.height() - 52))
        s.show()
        s.alan.setFocus()

    def _suz(s, t):
        t, k = t.strip(), kat(t.strip())
        L = [(ad, c, ad) for ad, c in s.konular if k in kat(ad)]
        if s.yeni and t and not any(kat(ad) == k for ad, _ in s.konular):
            L.append((s.yeni.format(t), IKINCI, t))
        s.liste.koy(L)

    def _sec(s, ad):
        s.secildi.emit(ad)
        s.close()

    def eventFilter(s, o, e):
        if e.type() == e.Type.KeyPress and e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down) and s.liste.L:
            s.liste.i = (s.liste.i + (1 if e.key() == Qt.Key.Key_Down else -1)) % len(s.liste.L)
            s.liste.update()
            return True
        return False

    def paintEvent(s, e):
        p = QPainter(s)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        kutu(p, s.rect(), 16, QColor('#12161D'), QColor(CIZGI))
