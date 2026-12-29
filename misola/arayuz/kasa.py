"""Pencerenin üstünü örten panel: kurtarma anahtarını ve eşleme kodunu gösterir, anahtar sorar ya da kullanıcıdan karar ister."""
from functools import lru_cache

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF
from PySide6.QtWidgets import QLineEdit

from ..esit import anahtar_oku, kod_a
from ..karekod import matris
from .ortak import KUSKU, CIZGI, IKINCI, YAZI, kutu, tip
from .tuval import Tuval, sar

EN, BOY = 560, 330
KOD_EN, KOD_BOY, KARE = 736, 420, 268                   # kodlu hâli ve kodun kartı

matris = lru_cache(4)(matris)


class Kasa(Tuval):
    def __init__(s, pencere):
        super().__init__(pencere)
        s.p, s.hata, s.kod, s.bagla = pencere, '', None, None
        s.alan = QLineEdit(s, placeholderText='Kurtarma anahtarı')
        s.alan.setFont(tip(16))
        s.alan.returnPressed.connect(lambda: s._bagla())
        s.hide()

    def yerles(s):
        s.setGeometry(s.p.rect())
        en, boy = (KOD_EN, KOD_BOY) if s.kod else (EN, BOY)
        s.r = QRectF((s.width() - en) // 2, (s.height() - boy) // 2, en, boy)
        sol = KARE + 32 if s.kod else 0
        s.alan.setGeometry(int(s.r.x()) + 32 + sol, int(s.r.y()) + (232 if s.kod else 130), en - 64 - sol, 52)

    def hideEvent(s, e):
        if s.bagla and not e.spontaneous():             # eşleşme bitmeden kapandı
            s.hide()
            s.p.u.esles.vazgec()
        s.p.yigin.currentWidget().widget().setFocus()

    def _ac(s, anahtar, bagla, kod=None):
        s.anahtar, s.bagla, s.hata, s.soru, s.kod = anahtar, bagla, '', None, kod
        s.alan.clear()
        s.alan.setVisible(bagla is not None)
        s.yerles()
        s.show()
        s.raise_()
        (s.alan if bagla else s).setFocus()

    def goster(s, anahtar, kod=False):
        """kod: anahtar karekod olarak da durur, telefon onu okur."""
        s._ac(anahtar, None, kod_a(anahtar_oku(anahtar)) if kod else None)

    def okut(s, kod):
        """Öteki cihazın okuyacağı kod. Süresi dolunca yenisi gelir, o ara yazılan anahtar silinmez."""
        if s.isVisible() and s.kod and s.bagla:
            s.kod = kod
            return s.update()
        s._ac(None, s.p.u.esles.anahtar, kod)

    def karar(s, baslik, yazi, dugmeler):
        """dugmeler: [(ad, iş)], ilki önerilen."""
        s._ac(None, None)
        s.soru = baslik, yazi, dugmeler

    def sor(s, bagla):
        """bagla(yazı): hata yazısı ya da None döner. Sonucu ve kapanmayı eşleşme getirir."""
        s._ac(None, bagla)

    def _bagla(s):
        s.hata = s.bagla(s.alan.text()) or ''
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
        if s.kod:
            return s._kodlu(p, x, y)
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
        s._dugmeler(p)

    def _dugmeler(s, p):
        sx = s.r.right() - 24
        sx -= s.dugme(p, sx, s.r.bottom() - 68, 'Tamam' if s.anahtar else 'Bağlan', s.hide if s.anahtar else s._bagla, '#C4D9FF', '#8FB8FF', sag=True, px=16) + 8
        s.dugme(p, sx, s.r.bottom() - 68, 'Kopyala' if s.anahtar else 'Vazgeç', (lambda: (s.p.u.q.clipboard().setText(s.anahtar), s.p.bildir.goster('Kopyalandı'))) if s.anahtar else s.hide, YAZI if s.anahtar else IKINCI, sag=True, px=16)

    def _kodlu(s, p, x, y):
        s.yazi(p, x, y + 58, 'Cihaz ekle' if s.anahtar else 'Notların zaten Drive’da', tip(26, 300, True))
        k = QRectF(x, y + 88, KARE, KARE)
        kutu(p, k, 20, QColor(YAZI))
        m = matris(s.kod)
        a = KARE // (len(m) + 8)                        # kareler tam noktaya oturur
        bas = (KARE - a * len(m)) // 2
        for i, satir in enumerate(m):
            for j, dolu in enumerate(satir):
                if dolu:
                    p.fillRect(QRectF(k.x() + bas + a * j, k.y() + bas + a * i, a, a), QColor('#08090D'))
        x += KARE + 32
        en = s.r.right() - 32 - x
        t = 'Telefonunda Misola’yı aç, Ayarlar’daki Cihazlarım’dan Google ile bağlan ve bu kodu okut.' if s.anahtar else 'Telefonunda Misola’yı aç, Cihazlarım’daki Cihaz ekle’ye bas ve bu kodu okut. Öteki cihazın bilgisayarsa oradaki anahtarı yaz.'
        L = sar(t, tip(16), en, 5)
        for i, q in enumerate(L):
            s.yazi(p, x, y + 104 + 24 * i, q, tip(16), IKINCI)
        if s.anahtar:
            y += 104 + 24 * len(L) + 28
            for i, q in enumerate(s.anahtar.split('-')):
                s.yazi(p, x + en / 4 * (i % 4), y + 34 * (i // 4), q, tip(19, 500), '#C4D9FF')
            for i, q in enumerate(sar('Bu da kurtarma anahtarın. Bir yere yaz: bütün cihazlarını kaybedersen notlarını yalnız bu açar.', tip(15), en, 3)):
                s.yazi(p, x, y + 80 + 22 * i, q, tip(15), IKINCI)
        else:
            s.yazi(p, x, y + 312, s.hata, tip(15), KUSKU)
        s._dugmeler(p)
