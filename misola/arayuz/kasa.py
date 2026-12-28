"""Pencerenin üstünü örten panel: kurtarma anahtarını gösterir, sorar ya da kullanıcıdan karar ister."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF
from PySide6.QtWidgets import QLineEdit

from .ortak import KUSKU, CIZGI, IKINCI, YAZI, kutu, tip
from .tuval import Tuval, sar

EN, BOY = 560, 330


class Kasa(Tuval):
    def __init__(s, pencere):
        super().__init__(pencere)
        s.p, s.hata = pencere, ''
        s.alan = QLineEdit(s, placeholderText='Kurtarma anahtarı')
        s.alan.setFont(tip(16))
        s.alan.returnPressed.connect(lambda: s._bagla())
        s.hide()

    def yerles(s):
        s.setGeometry(s.p.rect())
        s.r = QRectF((s.width() - EN) / 2, (s.height() - BOY) / 2, EN, BOY)
        s.alan.setGeometry(int(s.r.x()) + 32, int(s.r.y()) + 130, EN - 64, 52)

    def hideEvent(s, e):
        s.p.yigin.currentWidget().widget().setFocus()

    def _ac(s, anahtar, bagla):
        s.anahtar, s.bagla, s.hata, s.soru = anahtar, bagla, '', None
        s.alan.clear()
        s.alan.setVisible(bagla is not None)
        s.yerles()
        s.show()
        s.raise_()
        (s.alan if bagla else s).setFocus()

    def goster(s, anahtar):
        s._ac(anahtar, None)

    def karar(s, baslik, yazi, dugmeler):
        """dugmeler: [(ad, iş)], ilki önerilen."""
        s._ac(None, None)
        s.soru = baslik, yazi, dugmeler

    def sor(s, bagla):
        """bagla(yazı): hata yazısı ya da None döner."""
        s._ac(None, bagla)

    def _bagla(s):
        s.hata = s.bagla(s.alan.text()) or ''
        if not s.hata:
            s.hide()
        s.update()

    def ciz(s, p):
        p.fillRect(s.rect(), QColor(4, 5, 8, 190))
        s.bolge.append((QRectF(s.rect()), lambda: None))
        x, y = s.r.x() + 32, s.r.y()
        kutu(p, s.r, 24, QColor('#10141B'), QColor(CIZGI))
        if s.soru:
            baslik, yazi, dugmeler = s.soru
            s.yazi(p, x, y + 58, baslik, tip(26, 300, True))
            for i, t in enumerate(sar(yazi, tip(17), EN - 64, 5)):
                s.yazi(p, x, y + 104 + 27 * i, t, tip(17), IKINCI)
            sx = s.r.right() - 24
            for i, (ad, f) in enumerate(dugmeler):
                sx -= s.dugme(p, sx, s.r.bottom() - 68, ad, lambda f=f: (s.hide(), f()), IKINCI if i else '#C4D9FF', None if i else '#8FB8FF', sag=True, px=16) + 8
            return
        s.yazi(p, x, y + 58, 'Kurtarma anahtarın' if s.anahtar else 'Bu klasörde notların var', tip(26, 300, True))
        if s.anahtar:
            g, f = s.anahtar.split('-'), tip(24, 500)
            a = (EN - 64) / 4
            for i, t in enumerate(g):
                s.yazi(p, x + a * (i % 4), y + 118 + 42 * (i // 4), t, f, '#C4D9FF')
            for i, t in enumerate(sar('Öteki cihazında bunu gireceksin. Bir yere yaz: kaybolursa bu klasör açılamaz.', tip(16), EN - 64, 2)):
                s.yazi(p, x, y + 208 + 24 * i, t, tip(16), IKINCI)
        else:
            s.yazi(p, x, y + 98, 'Öteki cihazında görünen anahtarı gir.', tip(16), IKINCI)
            s.yazi(p, x, y + 216, s.hata, tip(16), KUSKU)
        sx = s.r.right() - 24
        sx -= s.dugme(p, sx, s.r.bottom() - 68, 'Tamam' if s.anahtar else 'Bağlan', s.hide if s.anahtar else s._bagla, '#C4D9FF', '#8FB8FF', sag=True, px=16) + 8
        s.dugme(p, sx, s.r.bottom() - 68, 'Kopyala' if s.anahtar else 'Vazgeç', (lambda: (s.p.u.q.clipboard().setText(s.anahtar), s.p.bildir.goster('Kopyalandı'))) if s.anahtar else s.hide, YAZI if s.anahtar else IKINCI, sag=True, px=16)
