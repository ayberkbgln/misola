"""Ekranın altındaki şerit. Boştayken görünmez, not alırken alttan çıkar, sonucu gösterip geri iner. Çizim, tıklamayı geçiren tam genişlikte bir pencerede; tıklama yalnız şerit kadar olan ikinci pencerede."""
import math, time
import numpy as np
from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QGuiApplication, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from .. import sistem
from ..defter import KUTU
from .ortak import BELIRSIZ, KUSKU, UC, YAZI, IKINCI, ek, gec, isik, karis, kutu, renk, tip, yay
from .tel import gecis, tel

W, H, ALT = 0, 420, 14                                  # genişlik ekrandan gelir
BOY = dict(dur=(356, 48), dinle=(760, 116), bitti=(420, 68), sor=(760, 116), yer=(620, 68), hata=(560, 68))
BEKLET = 1.3                                            # sn: yazı bu kadar gecikirse şerit ne yaptığını söyler
GIR, CIK = .5, .42                                      # sn: alttan çıkış ve geri iniş
YUMUSAK = np.exp(-(np.arange(-5, 6) / 2.6) ** 2)
YUMUSAK /= YUMUSAK.sum()
BAYRAK = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint


class Tik(QWidget):
    """Görünmez, yalnız şeridin üstünü kaplar."""
    def __init__(s, serit):
        super().__init__(None, BAYRAK)
        s.s = serit
        s.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        s.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        s.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        s.setMouseTracking(True)
        s.setCursor(Qt.CursorShape.PointingHandCursor)
        s.setAccessibleName('Misola: tıkla ve söyle')

    def paintEvent(s, e):
        p = QPainter(s)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        kutu(p, s.rect(), min(34, s.height() / 2), QColor(0, 0, 0, 1))

    def mousePressEvent(s, e):
        s.s.tiklandi(e.position().toPoint() + s.pos() - s.s.pos(), e)

    def mouseMoveEvent(s, e):
        s.s.uzerinde(e.position().toPoint() + s.pos() - s.s.pos())

    def leaveEvent(s, e):
        s.s.uzerinde(None)


class Serit(QWidget):
    tekrar = Signal(str)
    bas, geri_al, sil, sakla, notu_ac, menu, konu_sec = Signal(), Signal(str), Signal(str), Signal(str, bool), Signal(str), Signal(QPoint), Signal(str, str)

    def __init__(s, seviye, sakin=False):
        super().__init__(None, BAYRAK | Qt.WindowType.WindowTransparentForInput)
        s.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        s.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        s.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        s.seviye, s.sakin = seviye, sakin                # sakin: Windows'ta canlandırma kapalıysa
        s.hal, s.t0, s.onceki, s.notlar, s.uz, s.dug = 'dur', -9., 'dur', [], None, []
        s.sozler, s.kay, s.konu, s.konu_an, s.renk0, s.yeni_an, s.bilgi, s.git = [], 0., None, 0., BELIRSIZ, -9., {}, None
        s.perde, s.perde_r, s.boy = 0., None, dict(BOY)
        s.sabit, s.cik, s.var0, s.var1, s.var_an = False, None, 0., 0., -9.      # sabit: boştayken de dursun. cik: inerken çizilen hâl
        s.kayitta = lambda: False                        # uygulama bağlar: kayıt sürerken şerit hiç inmez
        s.tik = Tik(s)
        s.saat = QTimer(s, interval=20, timeout=s._adim)
        s.saat.setTimerType(Qt.TimerType.PreciseTimer)
        s.sure = QTimer(s, singleShot=True, timeout=s._sure_doldu)
        QGuiApplication.primaryScreen().availableGeometryChanged.connect(lambda *_: s.yerles())
        s.yerles()

    # ---- durum

    @staticmethod
    def an():
        return time.perf_counter()

    def yerles(s):
        r = QGuiApplication.primaryScreen().availableGeometry()
        s.setGeometry(r.x(), r.y() + r.height() - H, r.width(), H)
        s._tik_yeri()
        s.update()

    def kal(s, sabit):
        """Boştayken de dursun mu?"""
        if sabit == s.sabit:
            return
        s.sabit = sabit
        if s.hal == 'dur':
            if sabit:
                s._yeni_hal('dur')
            else:
                s.cik = 'dur'
        s._gorun()

    def kapan(s):
        s.saat.stop()
        s.sure.stop()
        s.tik.hide()
        s.hide()

    def _var(s, a=None):
        """Şeridin ne kadarı ekranda: 0 aşağıda, 1 yerinde."""
        t = 1. if s.sakin else ((s.an() if a is None else a) - s.var_an) / (GIR if s.var1 else CIK)
        return s.var0 + (s.var1 - s.var0) * (yay(t) if s.var1 else gec(0, 1, t))

    def _gorun(s):
        hedef = 1. if s.hal != 'dur' or s.sabit else 0.
        if hedef != s.var1:
            s.var0, s.var1, s.var_an = s._var(), hedef, s.an()
        s._tik_yeri()
        if hedef:
            if not s.isVisible():
                s.setVisible(True)
                sistem.serit_kur(int(s.winId()))
            s.tik.setVisible(True)
            sistem.serit_kur(int(s.tik.winId()))
            s.tik.raise_()
        else:
            s.uz = None
            s.tik.setVisible(False)                     # inerken altındaki programa tıklanabilsin
        s.saat.start()

    def _yeni_hal(s, hal):
        s.onceki = s._simdi_kutu() if s._var() > .02 else s.boy['dur']
        s.cik, s.hal, s.t0 = None, hal, s.an()

    def gec_(s, hal, sn=None):
        if hal == 'dur' and s.kayitta():
            return s.dinle()
        if hal == 'dur' and not s.sabit:
            if s.hal != 'dur':
                s.cik, s.hal = s.hal, 'dur'             # son hâliyle iner
        elif hal != s.hal or s.cik:
            s._yeni_hal(hal)
        s.sure.stop()
        if sn:
            s.sure.start(int(sn * 1000))
        s.dug = []
        s._gorun()

    @property
    def dinliyor(s):
        """Dinleme görüntüsü açık ve söz sürüyor."""
        return s.hal == 'dinle' and s.git is None

    def dinle(s, ad_gorunsun=True):
        s.sozler, s.kay, s.konu, s.git, s.renk0 = [], 0., None, None, BELIRSIZ
        s.gec_('dinle')

    def yaz(s, metin, konu=None, konu_rengi=None):
        if s.hal != 'dinle':
            return
        a, eski = s.an(), [x[0] for x in s.sozler]
        s.sozler = [(w, s.sozler[i][1] if i < len(eski) and eski[i] == w else a + .05 * max(0, min(4, i - len(eski)))) for i, w in enumerate(metin.split())]
        if konu != (s.konu and s.konu[0]):
            s.renk0, s.konu, s.konu_an = s._renk(a), (konu, konu_rengi) if konu else None, a
        s.saat.start()

    def toplan(s):
        """Söz bitti: tel ortaya toplanır."""
        if s.hal == 'dinle' and s.git is None:
            s.git = s.an()

    def bitti(s, id, konu, c, oner=None, say=1, yeni=False):
        """yeni: konu bu notla açıldı, söylenir ve biraz daha durur."""
        s._bilgi(id, konu, c, oner or [], f'Yeni konu: {konu}' + (f', {say} not' if say > 1 else '') if yeni else (f'{say} not ' if say > 1 else '') + f'{ek(konu)} eklendi')
        s._sonuca(id, *(('yer', 6) if konu == KUTU and oner else ('bitti', 6 if yeni else 4)))

    def anlamadi(s, id, sebep=None):
        """Söz yazıya dönmedi. Uydurma yazı gösterilmez, ses notun içinde durur."""
        s._bilgi(id, KUTU, KUSKU, [], 'Anlayamadım' + {'kisik': ', sesin kısık geldi', 'gurultu': ', ortam gürültülü'}.get(sebep, ''), True,
                 [('Tekrar söyle', '#C4D9FF', '#8FB8FF', lambda: s.tekrar.emit(id))])
        s._sonuca(id, 'yer', 9)

    def _sonuca(s, id, hal, sn):
        """Tel ortada toplanınca sonuç görünür."""
        s.toplan()
        bekle = max(0, .62 - (s.an() - (s.git or 0))) if s.hal == 'dinle' and not s.sakin else 0
        QTimer.singleShot(int(bekle * 1000), lambda: s.bilgi.get('id') == id and s.hal != 'sor' and not s.dinliyor and s.gec_(hal, sn))

    def geri(s, id, oner):
        s._bilgi(id, KUTU, BELIRSIZ, oner, f'{ek(KUTU)} alındı', True)
        if s.hal == 'yer':
            s.t0 = s.an()
        s.gec_('yer', 6)

    def _bilgi(s, id, konu, c, oner, yazi, alindi=False, once=()):
        """Sonuç şeridinin düğmeleri ve genişliği."""
        d = [*once] + [(('+ ' if yeni else '') + (ad if len(ad) < 17 else ad[:15].rstrip() + '…'), karis(r, '#FFFFFF', .45), r, lambda ad=ad: s.konu_sec.emit(id, ad)) for ad, r, yeni in oner[:2]] if konu == KUTU else []
        if konu != KUTU:
            d.append(('Geri al', karis(c, '#FFFFFF', .35), None, lambda: s.geri_al.emit(id)))
        elif alindi or not d:
            d.append(('Sil', IKINCI, None, lambda: (s.sil.emit(id), s.dur())))
        s.bilgi = dict(id=id, konu=konu, renk=c, oner=oner, yazi=yazi, dugmeler=d)
        en = 28 + QFontMetricsF(tip(18, 500)).horizontalAdvance(yazi) + 30 + sum(QFontMetricsF(tip(16, 500)).horizontalAdvance(x[0]) + 36 for x in d) + 8
        s.boy['bitti' if konu != KUTU or not oner else 'yer'] = (int(min(820, max(420, en))), 68)
        if alindi:
            s.boy['yer'] = (int(min(820, max(420, en))), 68)

    def sor(s, id, metin):
        s.bilgi = dict(id=id, metin=metin)
        s.git = None
        s.gec_('sor', 10)

    def hata(s, yazi):
        s.bilgi = dict(yazi=yazi)
        s.gec_('hata', 5)

    def dur(s):
        s.gec_('dur')

    def _sure_doldu(s):
        if s.uz is not None and s.hal in ('bitti', 'yer', 'sor'):      # fare üstündeyken kapanmaz
            return s.sure.start(1200)
        if s.hal == 'sor':
            s.sakla.emit(s.bilgi['id'], False)
        s.dur()

    def gun(s, notlar):
        """Bugünün notları: şeritte her biri konusunun renginde bir nokta."""
        yeni = [(n['id'], n['renk'], n['metin']) for n in notlar[:5]][::-1]
        if [x[0] for x in yeni] != [x[0] for x in s.notlar] and yeni and (not s.notlar or yeni[-1][0] != s.notlar[-1][0]):
            s.yeni_an = -1.
        s.notlar = yeni
        if s.isVisible():
            s.saat.start()

    # ---- fare

    def _simdi_kutu(s):
        a = 1. if s.sakin else yay((s.an() - s.t0) / .44)
        w, h = s.boy[s.cik or s.hal]
        ow, oh = s.onceki if isinstance(s.onceki, tuple) else s.boy[s.onceki]
        return ow + (w - ow) * a, oh + (h - oh) * a

    def _r(s):
        w, h = s._simdi_kutu()
        return QRectF((s.width() - w) / 2, H - ALT - h, w, h)

    def _tik_yeri(s):
        w, h = s.boy[s.hal]
        s.tik.setGeometry(s.x() + round((s.width() - w) / 2), s.y() + H - ALT - h, w, h)

    def uzerinde(s, q):
        s.uz = q
        s.update()

    def tiklandi(s, q, e):
        if e.button() == Qt.MouseButton.RightButton:
            return s.menu.emit(s.mapToGlobal(q))
        if e.button() != Qt.MouseButton.LeftButton:
            return
        for r, f in s.dug:
            if r.contains(q.toPointF()):
                return f()
        if s.hal in ('dur', 'dinle', 'hata'):
            s.bas.emit()
        elif s.hal in ('bitti', 'yer'):
            s.notu_ac.emit(s.bilgi['id'])
            s.dur()

    # ---- çizim

    def _adim(s):
        a = s.an()
        if not s.var1 and s._var(a) <= 0:               # indi: son kare boş kalsın, sonra pencere kapansın
            s.repaint()
            s.saat.stop()
            s.setVisible(False)
            s.cik, s.perde = None, 0.
            return
        s.update()
        hareket = s.hal == 'dinle' or a - s.t0 < 1.4 or a - s.var_an < 1.4 or (s.hal == 'bitti' and not s.sakin) or 0 < a - s.yeni_an < 1.2 or (s.yeni_an == -1. and s.sabit)
        if not hareket:
            s.saat.stop()

    def _renk(s, a):
        return karis(s.renk0, s.konu[1] if s.konu else BELIRSIZ, gec(0, .55, a - s.konu_an))

    def paintEvent(s, e):
        p = QPainter(s)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s.ciz(p, s.an())
        p.end()

    def ciz(s, p, a):
        g, hal, w, var = a - s.t0, s.cik or s.hal, s.width(), s._var(a)
        if var <= 0:
            return
        r, orta = s._r(), w / 2
        ac = 1. if s.sakin else gec(0, .55, g)
        dinle = hal == 'dinle'
        s.perde += ((0. if s.cik else 1. if dinle or hal == 'sor' else .5 if hal in ('bitti', 'yer') else 0.) - s.perde) * (1. if s.sakin else .11)
        if s.perde > .01:
            if s.perde_r is None or s.perde_r.width() != w:
                s.perde_r = QPixmap(w, H)
                s.perde_r.fill(Qt.GlobalColor.transparent)
                q, u = QLinearGradient(0, 0, 0, H), QPainter(s.perde_r)
                for k, o in ((0, 0), (.62, .9), (1, .97)):
                    q.setColorAt(k, QColor(5, 7, 10, round(255 * o)))
                u.fillRect(0, 0, w, H, q)
                u.end()
            p.setOpacity(s.perde * var)
            p.drawPixmap(0, 0, s.perde_r)
        p.setOpacity(min(1, var * 1.5))
        p.translate(0, (1 - var) * (r.height() + ALT + 8))
        if hal == 'dur' and s.perde < .3:
            s._golge(p, r)
        yari = min(34, r.height() / 2)
        ust = s.uz is not None and hal == 'dur'
        kutu(p, r, yari, QColor('#10141B' if ust else '#0A0D12'), QColor(255, 255, 255, 56 if ust else 38))
        if dinle:
            s._iz(p, a, g, orta)
            s._soz(p, a, g, r)
        elif hal == 'dur':
            s._bekle(p, a, r, 1. if s.sakin else gec(.18, .5, g))
        elif hal in ('bitti', 'yer'):
            s._sonuc(p, a, g, r, 1. if s.sakin else gec(.1, .4, g))
        elif hal == 'sor':
            s._sor(p, r, ac)
        elif hal == 'hata':
            p.setPen(renk(YAZI, ac))
            p.setFont(tip(17, 500))
            p.drawText(r.adjusted(28, 0, -28, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap, s.bilgi['yazi'])

    def _golge(s, p, r):
        for k in range(10):
            q = r.adjusted(-2 * k, 6 - 1.2 * k, 2 * k, 6 + 1.6 * k)
            kutu(p, q, q.height() / 2, QColor(0, 0, 0, round(20 * (1 - k / 10))))

    def _iz(s, p, a, g, orta):
        """Ses ortada doğar, iki yana açılır, ekran kenarında söner."""
        git = 0. if s.git is None else gec(0, .7, a - s.git)
        ac = 1. if s.sakin else gec(0, .7, g)
        if git >= 1:
            return s._isliyor(p, a, H - ALT - 28., orta)
        c, sv = s._renk(a), np.asarray(s.seviye, float)
        sv = np.convolve(np.pad(sv, 5, 'edge'), YUMUSAK, 'valid')      # hece hece kırılmasın, geniş dalga olsun
        simdi = sv[-3:].mean()
        isik(p, orta, H - 40, 480, c, .2 * ac * (1 - git) * (.45 + .55 * simdi))
        t = np.linspace(0, 1, 97)
        gur = np.interp(len(sv) - 1 - t * 2.1 * 31.25, np.arange(len(sv)), sv)
        taban = H - ALT - 28.
        kac = 34 * (1 - git) * gecis(.48, .64, t) * (1 - gecis(.66, .95, t)) * (.25 + .75 * gur.max())
        for yon in (-1, 1):
            X = orta + yon * (orta + 20) * t
            Y = taban - 66 * gecis(.4, .62, t)
            guc = 3 + 5 * t + 100 * gecis(.43, .62, t) * (1 - gecis(.64, .95, t))
            tel(p, X, Y, guc if not s.sakin else guc * .5, 4. if s.sakin else a, c, UC, n=36, ses=gur, son=ac * (1 - git), tur=2.3 if yon > 0 else 2.05, kalin=1.7, ince=2.4, hiz=1.9, kacak=kac, dugum=True)
        if git > 0:
            isik(p, orta, taban, 60, c, .9 * math.sin(min(1, git * 1.02) * math.pi))

    def _isliyor(s, p, a, taban, orta):
        """Yazıya çevirmek uzarsa ortada küçük bir dalga gidip gelir: iş sürüyor, takılmadı."""
        o = gec(BEKLET - .3, BEKLET + .2, a - s.git)
        if o > 0:
            t = np.linspace(0, 1, 91)
            yer = .5 if s.sakin else .5 + .36 * math.sin((a - s.git) * 2.1)
            tel(p, orta - 150 + 300 * t, np.full(91, taban), 1 + 13 * np.exp(-((t - yer) / .11) ** 2), a, s._renk(a), UC, n=16, ince=2., o=o)

    def _soz(s, p, a, g, r):
        f = tip(32, 300, True)
        m = QFontMetricsF(f)
        p.setFont(f)
        taban, sol, sag = r.y() + 20 + 31, r.x() + 36, r.right() - 36
        o = 1. if s.sakin else gec(.12, .4, g)
        if s.konu:
            k = tip(24, 300, True)
            en = QFontMetricsF(k).horizontalAdvance(s.konu[0])
            p.setFont(k)
            p.setPen(renk(s.konu[1], gec(0, .3, a - s.konu_an) * o))
            p.drawText(round(sag - en), round(taban - 2), s.konu[0])
            p.setFont(f)
            sag -= en + 28
        if not s.sozler:
            isliyor = s.git is not None and a - s.git > BEKLET
            p.setPen(renk('#BFD6FF', gec(BEKLET, BEKLET + .3, a - s.git) if isliyor else o))
            p.drawText(round(sol), round(taban), 'Yazıya çeviriyorum' if isliyor else 'Misola')
            return
        bos = m.horizontalAdvance(' ')
        enler = [m.horizontalAdvance(w) for w, _ in s.sozler]
        hedef = max(0., sum(enler) + bos * (len(enler) - 1) - (sag - sol))
        s.kay += (hedef - s.kay) * (1. if s.sakin else .16)
        p.save()
        p.setClipRect(QRectF(sol - 2, r.y(), sag - sol + 4, r.height()))
        x = sol - s.kay
        for (w, t), en in zip(s.sozler, enler):
            if x + en > sol - 4:
                q = 1. if s.sakin else gec(0, .26, a - t)
                kenar = 1. if s.kay < 1 else gec(sol - 10, sol + 90, x + en / 2)
                p.setPen(renk(YAZI, q * o * kenar))
                p.drawText(round(x), round(taban + 5 * (1 - q)), w)
            x += en + bos
        p.restore()

    def _bekle(s, p, a, r, o):
        p.setFont(tip(20, 300, True))
        p.setPen(renk(YAZI, o))
        p.drawText(r.adjusted(26, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, 'Misola')
        if s.yeni_an == -1. and o > .6:
            s.yeni_an = a
        x0, y = r.right() - 214, r.center().y()
        t = np.linspace(0, 1, 61)
        tel(p, x0 + 190 * t, np.full(61, y), 3 * np.sin(t * math.pi), 2., '#7F8794', n=5, ince=1.6, o=o, hale=.6)
        s.dug = []
        for i, (kim, c, metin) in enumerate(s.notlar):
            x = x0 + 20 + i * 37
            b = 1.
            if i == len(s.notlar) - 1 and s.yeni_an != -9.:
                b = 1 + .8 * (1 - gec(.1, 1., a - s.yeni_an)) if s.yeni_an > 0 else 1.8
            if s.uz is not None and abs(s.uz.x() - x) < 17:
                b = max(b, 1.4)
            isik(p, x, y, 16 * b, c, .6 * o)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(renk(c, o))
            p.drawEllipse(QRectF(x - 4 * b, y - 4 * b, 8 * b, 8 * b))
            s.dug.append((QRectF(x - 17, r.y(), 34, r.height()), lambda kim=kim: s.notu_ac.emit(kim)))

    def _dugme(s, p, yazi, sag, r, c, o, f, cerceve=None):
        """Sağa dayalı düğme. Dönen: solunun x'i."""
        t = tip(16, 500)
        en = QFontMetricsF(t).horizontalAdvance(yazi) + 28
        q = QRectF(sag - en, r.center().y() - 22, en, 44)
        ust = s.uz is not None and q.contains(s.uz.toPointF())
        if ust or cerceve:
            kutu(p, q, 12, renk(c, .12 * o) if ust else None, renk(cerceve or c, (.5 if cerceve else 0) * o))
        p.setFont(t)
        p.setPen(renk(c, o))
        p.drawText(q, Qt.AlignmentFlag.AlignCenter, yazi)
        s.dug.append((q, f))
        return q.x()

    def _sonuc(s, p, a, g, r, o):
        b = s.bilgi
        s.dug = []
        x = r.right() - 14
        for yazi, c, cerceve, f in b['dugmeler'][::-1]:
            x = s._dugme(p, yazi, x, r, c, o, f, cerceve) - 8
        yazi, f = b['yazi'], tip(18, 500)
        p.setFont(f)
        p.setPen(renk(YAZI, o))
        p.drawText(QRectF(r.x() + 28, r.y(), x - r.x() - 34, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, QFontMetricsF(f).elidedText(yazi, Qt.TextElideMode.ElideMiddle, x - r.x() - 34))
        if (s.cik or s.hal) == 'bitti':                  # altta tek bir dalga geçer
            t = np.linspace(0, 1, 91)
            Y = r.bottom() - 1 - 9 * np.exp(-((t - (1 - (g - .35) / .8)) * 9) ** 2) * (not s.sakin)
            tel(p, r.x() + 28 + (r.width() - 56) * t, Y, np.zeros(91), 0, b['renk'], n=7, ince=1.6, o=o * (1 - gec(3.4, 3.9, g)))

    def _sor(s, p, r, o):
        b = s.bilgi
        s.dug = []
        u = QRectF(r.x(), r.y() + 12, r.width(), 44)
        a = QRectF(r.x(), r.bottom() - 56, r.width(), 44)
        p.setFont(tip(18, 400))
        p.setPen(renk(YAZI, o))
        p.drawText(u.adjusted(28, 0, -28, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, QFontMetricsF(p.font()).elidedText(b['metin'], Qt.TextElideMode.ElideRight, u.width() - 56))
        x = s._dugme(p, 'At', r.right() - 14, a, IKINCI, o, lambda: (s.sakla.emit(b['id'], False), s.dur()))
        s._dugme(p, 'Sakla', x - 6, a, '#C4D9FF', o, lambda: (s.sakla.emit(b['id'], True), s.dur()), '#8FB8FF')
        p.setFont(tip(16))
        p.setPen(renk(IKINCI, o))
        p.drawText(a.adjusted(28, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, 'Bana mı söyledin?')
