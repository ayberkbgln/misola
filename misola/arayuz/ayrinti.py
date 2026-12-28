"""Sağdan açılan not: yazı düzenlenir, konu değişir, ses dinlenir, neden burada olduğu ve benzer notlar görünür."""
import sqlite3
from PySide6.QtCore import QPoint, QPropertyAnimation, QEasingCurve, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetricsF, QPen, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit

from ..aktar import tarih_yaz
from ..defter import KUTU, SESTE, Degismis
from ..yazi import kelime_farki
from .ortak import BELIRSIZ, CIZGI, IKINCI, KUSKU, SOLUK, YAZI, ek, karis, kutu, renk, tip
from .tuval import Tuval, dalga_ciz, kusku_yeri, sar

EN = 480


class Ayrinti(Tuval):
    def __init__(s, pencere):
        super().__init__(pencere)
        s.p, s.n, s.fark = pencere, None, None
        s.uyari = None
        s.yazi_ = s.yazi
        s.yazi = QPlainTextEdit(s)
        s.yazi.setFont(tip(20))
        s.yazi.setTabChangesFocus(True)
        s.saat = QTimer(s, singleShot=True, interval=900, timeout=s.kaydet)
        s.yazi.textChanged.connect(lambda: s.n and s.yazi.toPlainText().strip() != s.n['metin'] and s.saat.start())
        s.yazi.textChanged.connect(s._boy)
        s.yazi.textChanged.connect(s._isaretle)
        s.kay = QPropertyAnimation(s, b'pos', duration=240, easingCurve=QEasingCurve.Type.OutCubic)
        s.calan = None
        s.calma = QTimer(s, interval=40, timeout=s._calma)
        s.hide()

    def yerles(s):
        s.setGeometry(s.p.width() - EN if s.isVisible() else s.p.width(), 0, EN, s.p.height())
        s._boy()

    def _boy(s):
        """Yazı alanı içeriği kadar uzar, ama altta kalanlara yer bırakır."""
        if s.n:
            d = s.yazi.document()
            h = int(d.documentLayout().documentSize().height() * QFontMetricsF(s.yazi.font()).lineSpacing()) + 24
            s.yazi.setGeometry(24, 148, EN - 48, max(80, min(h, s.height() - 148 - 400)))
            s.update()

    def ac(s, i):
        if not s.kaydet():
            return
        s.sus()
        s.fark = None
        s._yukle(i)
        ilk = not s.isVisible()
        s.show()
        s.raise_()
        s.setGeometry(s.p.width() if ilk else s.p.width() - EN, 0, EN, s.p.height())
        s._boy()
        if ilk:
            s.kay.stop()
            s.kay.setStartValue(QPoint(s.p.width(), 0))
            s.kay.setEndValue(QPoint(s.p.width() - EN, 0))
            s.kay.start()
        s.yazi.setFocus()
        if s.n['metin'] in SESTE:                       # yazmaya başlayınca bu satırın yerine geçsin
            s.yazi.selectAll()
        else:
            s.yazi.moveCursor(QTextCursor.MoveOperation.End)

    def _yukle(s, i):
        s._goster(s.p.u.defter.not_(i))

    def _goster(s, n):
        s.n = None
        s.yazi.setPlainText(n['metin'])
        s.yazi.setReadOnly(n['dis'])
        s.n = n
        s.yakin = [s.p.u.defter.not_(j) for j in s.p.u.yer.yakin(n['id'])]
        s._boy()
        s._isaretle()

    def _isaretle(s):
        """Emin olunmayan sözlerin altını çizer."""
        L = []
        for a, b in kusku_yeri(s.yazi.toPlainText(), s.n['kusku']) if s.n else ():
            x = QTextEdit.ExtraSelection()
            x.cursor = s.yazi.textCursor()
            x.cursor.setPosition(a)
            x.cursor.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
            x.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.DotLine)
            x.format.setForeground(QColor(KUSKU))        # altındaki noktalar da bu renkle çizilir
            L.append(x)
        s.yazi.setExtraSelections(L)

    def _kusku_sec(s, soz, yeni):
        """Kullanıcı hangisini söylediğini seçti."""
        t = s.yazi.toPlainText()
        yer = kusku_yeri(t, [[soz, '']])
        L = [q for q in s.n['kusku'] if q[0] != soz]
        s.n['kusku'] = L
        if yer and yeni != soz:
            a, b = yer[0]
            s.yazi.setPlainText(t[:a] + yeni + t[b:])
            if s.kaydet() is not True:                  # not bu sırada başka yerde değişmiş
                return
            s.fark = None                               # tek seferlik seçim, 'hep böyle yaz' diye sorulmaz
        s.p.u.defter.kusku_koy(s.n['id'], L)
        s._isaretle()
        s.update()

    def _tahmini_yaz(s):
        s.yazi.setPlainText(s.n['neden']['tahmin'])
        s.kaydet()

    def _oku(s):
        d, i = s.p.u.defter, s.n['id']
        try:
            with d.k:
                n = d.not_(i)
                # 0.1.1'de not_ silinme bilgisini döndürmüyor.
                sil = n['sil'] if 'sil' in n else d._r(i)['sil']
                return None if sil else n
        except KeyError:
            return None

    def tazele(s):
        """Not başka yerden değiştiyse ekrandaki de değişir; yazılmakta olan söz ezilmez."""
        if not s.isVisible() or not s.n:
            return
        n = s._oku()
        if not n:
            return s.kapan()
        if n['metin'] != s.n['metin'] and s.yazi.toPlainText().strip() == s.n['metin']:
            y = s.yazi.textCursor().position()
            s._goster(n)
            c = s.yazi.textCursor()
            c.setPosition(min(y, len(n['metin'])))
            s.yazi.setTextCursor(c)
        else:
            s.n = dict(n, metin=s.n['metin'])
            s.yakin = [s.p.u.defter.not_(j) for j in s.p.u.yer.yakin(n['id'])]
        s.update()

    def kaydet(s):
        s.saat.stop()
        if not s.n or s.n['dis']:
            return True
        t = s.yazi.toPlainText().strip()
        if not t or t == s.n['metin']:
            return True
        d, eski, sonuc = s.p.u.defter, s.n['metin'], True
        try:
            with d.k:
                try:
                    if not s._oku():
                        raise Degismis(s.n['id'])
                    d.duzenle(s.n['id'], t, eski)
                except (Degismis, KeyError):
                    n = s._oku()
                    d.ekle(t, s.n['konu'], s.n['tarih'])
                    if n:
                        s._goster(n)
                    else:
                        s.kapan(False)
                    s.p.bildir.goster('Yazdığını ayrı bir nota kaydettim.')
                    sonuc = 'ayri'
                else:
                    s.n['metin'] = t
                    s.fark = next(iter(kelime_farki(eski, t)), None) if s.n['kaynak'] and eski not in SESTE else None
        except (OSError, sqlite3.Error, ValueError, KeyError):
            if s.uyari != (s.n['id'], t):
                s.uyari = s.n['id'], t
                s.p.u.cekirdek.olay('hata', yazi='Notu kaydedemedim, yazdığın hâlâ açık.')
            return False
        s.uyari = None
        s.update()
        return sonuc

    def kapan(s, kayit=True):
        if kayit and not s.kaydet():
            return
        s.saat.stop()
        s.sus()
        s.n = None
        s.hide()

    # ---- ses

    def cal(s):
        if s.calan:
            return s.sus()
        import sounddevice as sd
        from ..ses import HIZ, opus_oku
        y = opus_oku(s.p.u.ayar.veri / 'ses' / f"{s.n['id']}.opus")
        s.calan = [0., len(y) / HIZ]
        sd.play(y, HIZ)
        s.calma.start()

    def sus(s):
        if s.calan:
            import sounddevice as sd
            sd.stop()
        s.calan = None
        s.calma.stop()
        s.update()

    def _calma(s):
        s.calan[0] += .04
        if s.calan[0] >= s.calan[1]:
            s.sus()
        s.update()

    # ---- çizim

    def ciz(s, p):
        n = s.n
        p.fillRect(s.rect(), QColor('#0D1016'))
        p.fillRect(QRectF(0, 0, 1, s.height()), QColor(CIZGI))
        if not n:
            return
        c = BELIRSIZ if n['konu'] == KUTU else n['renk']
        r = QRectF(EN - 60, 18, 44, 44)                  # kapat
        if s.ustunde(r):
            kutu(p, r, 12, QColor(255, 255, 255, 14))
        p.setPen(QPen(QColor(SOLUK), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for a, b in ((-6, 6), (6, -6)):
            p.drawLine(r.center() + QPoint(a, -6).toPointF(), r.center() + QPoint(b, 6).toPointF())
        s.bolge.append((r, s.kapan))
        f = tip(26, 300, True)
        ad = QFontMetricsF(f).elidedText(n['konu'], Qt.TextElideMode.ElideRight, EN - 170)
        en = QFontMetricsF(f).horizontalAdvance(ad)
        r = QRectF(16, 18, en + 44, 44)
        if s.ustunde(r) and not n['dis']:
            kutu(p, r, 12, renk(c, .1))
        s.yazi_(p, 28, 50, ad, f, c)
        if not n['dis']:
            p.setPen(QPen(QColor(c), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            x = 28 + en + 12
            p.drawPolyline([QPoint(int(x), 40).toPointF(), QPoint(int(x + 5), 45).toPointF(), QPoint(int(x + 10), 40).toPointF()])
            s.bolge.append((r, lambda: s.p.tasi_sec([n['id']], s.mapToGlobal(QPoint(16, 66)))))
        s.yazi_(p, 28, 84, tarih_yaz(n['tarih']), tip(15), SOLUK)
        # ses izi, tıklayınca çalar
        r = QRectF(16, 96, EN - 32, 48)
        if n['ses']:
            if s.ustunde(r):
                kutu(p, r, 12, QColor(255, 255, 255, 8))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c))
            if s.calan:
                p.drawRoundedRect(QRectF(30, 113, 4, 14), 1.5, 1.5)
                p.drawRoundedRect(QRectF(38, 113, 4, 14), 1.5, 1.5)
            else:
                p.drawPolygon([QPoint(31, 112).toPointF(), QPoint(43, 120).toPointF(), QPoint(31, 128).toPointF()])
            s.bolge.append((r, s.cal))
        x0 = 58 if n['ses'] else 28
        dalga_ciz(p, x0, 120, EN - 28 - x0, n['dalga'], c, 30, .35 if s.calan else .9)
        if s.calan:
            p.save()
            p.setClipRect(QRectF(x0, 90, (EN - 28 - x0) * s.calan[0] / s.calan[1], 60))
            dalga_ciz(p, x0, 120, EN - 28 - x0, n['dalga'], c, 30)
            p.restore()
        y = s.yazi.geometry().bottom() + 24
        if s.fark:                                      # sözlük önerisi
            a, b = s.fark
            s.yazi_(p, 28, y + 26, QFontMetricsF(tip(16)).elidedText(f'Hep “{b}” yazayım mı?', Qt.TextElideMode.ElideMiddle, 280), tip(16), IKINCI)
            x = EN - 24
            x -= s.dugme(p, x, y - 2, 'Hayır', lambda: s._sozluk(False), IKINCI, sag=True) + 6
            s.dugme(p, x, y - 2, 'Evet', lambda: s._sozluk(True), '#C4D9FF', '#8FB8FF', sag=True)
            y += 62
        if n['cakisma']:
            s.yazi_(p, 28, y + 18, 'Başka cihazda değişen hâli', tip(15), KUSKU)
            y += 40
        kusku = next(((a, b) for a, b in n['kusku'] if kusku_yeri(s.yazi.toPlainText(), [[a, b]])), None)
        if kusku and not s.fark:                        # hangisini söyledin?
            a, b = kusku
            s.yazi_(p, 28, y + 26, 'Hangisini söyledin?' if b else 'Bu sözden emin değilim', tip(16), IKINCI)
            y += 38
            x = 24 + s.dugme(p, 24, y, QFontMetricsF(tip(16, 500)).elidedText(a, Qt.TextElideMode.ElideRight, 180), lambda: s._kusku_sec(a, a), '#F5DDB4', KUSKU, px=16) + 8
            if b:
                s.dugme(p, x, y, QFontMetricsF(tip(16, 500)).elidedText(b, Qt.TextElideMode.ElideRight, 180), lambda: s._kusku_sec(a, b), '#F5DDB4', KUSKU, px=16)
            y += 78
        if n['metin'] in SESTE and n['neden'] and n['neden']['tur'] == 'anlasilmadi':
            q = n['neden']
            if q['sebep'] in ('kisik', 'gurultu'):
                s.yazi_(p, 28, y + 8, 'Sesin kısık geldi' if q['sebep'] == 'kisik' else 'Ortam gürültülüydü', tip(15), KUSKU)
                y += 34
            if q['tahmin']:
                L = sar(f'“{q["tahmin"]}”', tip(16), EN - 56, 3)
                s.yazi_(p, 28, y + 8, 'Şöyle duydum ama emin değilim', tip(15), SOLUK)
                for j, t in enumerate(L):
                    s.yazi_(p, 28, y + 34 + 24 * j, t, tip(16))
                y += 24 + 24 * len(L)
                x = 24 + s.dugme(p, 24, y + 4, 'Böyle yaz', s._tahmini_yaz, '#C4D9FF', '#8FB8FF', px=16) + 8
            else:
                x = 24
            s.dugme(p, x, y + 4, 'Tekrar söyle', lambda: s.p.u._tekrar(n['id']), px=16)
            y += 78
        elif n['neden'] and n['neden']['tur'] != 'anlasilmadi':
            t = 'Konusunu sen söyledin' if n['neden']['tur'] == 'söyledin' else ', '.join(f'“{w}”' for w in n['neden']['sozler']) + f' {n["konu"]} notlarında geçiyor' if n['neden']['sozler'] else f'Anlamı {n["konu"]} konusuna yakın'
            s.yazi_(p, 28, y + 8, 'Neden burada', tip(15), SOLUK)
            for j, q in enumerate(sar(t, tip(16), EN - 170, 2)):
                s.yazi_(p, 28, y + 34 + 24 * j, q, tip(16))
            s.dugme(p, EN - 24, y + 6, 'Geri al', lambda: s.p.tasi([n['id']], KUTU), karis(c, '#FFFFFF', .35), sag=True)
            y += 88
        if s.yakin and y < s.height() - 150:
            s.yazi_(p, 28, y + 8, 'Benzer notlar', tip(15), SOLUK)
            y += 22
            for m in s.yakin:
                if y > s.height() - 130:
                    break
                r = QRectF(16, y, EN - 32, 48)
                if s.ustunde(r):
                    kutu(p, r, 12, QColor(255, 255, 255, 8))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(m['renk']))
                p.drawEllipse(QRectF(28, y + 20, 8, 8))
                s.yazi_(p, 48, y + 30, sar(m['metin'], tip(16), EN - 80, 1)[0], tip(16))
                s.bolge.append((r, lambda i=m['id']: s.ac(i)))
                y += 48
        y = s.height() - 72
        p.fillRect(QRectF(1, y - 10, EN, 82), QColor('#0D1016'))
        en = s.dugme(p, 24, y, 'Aktar', lambda: s.kaydet() is True and s.n and s.p.aktar_menu([n['id']], s.mapToGlobal(QPoint(24, s.height() - 80))), '#C4D9FF', '#8FB8FF', px=16)
        s.dugme(p, 34 + en, y, 'Kopyala', lambda: s.kaydet() is True and s.n and s.p.u.kopyala([s.n], s.p), YAZI, px=16)
        if not n['dis']:
            s.dugme(p, EN - 24, y, 'Sil', lambda: s.p.sil([n['id']]), IKINCI, sag=True, px=16)

    def _sozluk(s, evet):
        a, b = s.fark
        s.fark = None
        if evet:
            A = s.p.u.ayar
            A.koy(sozluk=[w for w in A['sozluk'] if w != b] + [b], duzelt={**A['duzelt'], a: b})
            s.p.bildir.goster(f'“{b}” kelimelerine eklendi')
        s.update()
