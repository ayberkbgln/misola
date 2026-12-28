"""Ana pencere: Akış (bugünün notları tellerle konularına bağlanır), Konular, tek konu, arama, Ayarlar."""
import ctypes, math, time
from datetime import date, datetime
import numpy as np
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetricsF, QKeySequence, QPainter, QPainterPath, QPen, QRadialGradient, QShortcut
from PySide6.QtWidgets import QLineEdit, QMenu, QStackedWidget, QWidget

from ..aktar import AYLAR, GUNLER
from ..defter import KUTU, SESTE
from .ayarlar import Ayarlar
from .ayrinti import Ayrinti
from .kasa import Kasa
from .ortak import BELIRSIZ, CIZGI, GERI_ALINMADI, IKINCI, SOLUK, UC, YAZI, isaret, karis, kutu, renk, tip, yay
from .tel import gecis, tel
from .tuval import BICIM, Secici, Tuval, dalga_ciz, kaydir, kusku_ciz, sar

KENAR, UST = 56, 72


def gun_adi(t):
    d = datetime.fromisoformat(t).date()
    f = (date.today() - d).days
    return 'Bugün' if f == 0 else 'Dün' if f == 1 else f'{d.day} {AYLAR[d.month - 1]}' + (f' {d.year}' if d.year != date.today().year else '')


class Sayfa(Tuval):
    """Not satırı çizebilen, Ctrl ile çoklu seçim yapan sayfa."""
    def __init__(s, pencere):
        super().__init__()
        s.p = pencere
        s.secili = set()

    @property
    def u(s):
        return s.p.u

    def satir(s, p, n, x, y, en, boy=128, zaman=None, sag=0):
        """Ses izi, altında yazı ve saat. sag: sağda düğmelere ayrılan yer."""
        r = QRectF(x - 16, y + 6, en + 32, boy - 12)
        sec = n['id'] in s.secili
        if sec or s.ustunde(r):
            kutu(p, r, 14, renk(n['renk'], .10) if sec else QColor(255, 255, 255, 8), renk(n['renk'], .5) if sec else None)
        bos = n['konu'] == KUTU
        dalga_ciz(p, x, y + boy / 2 - 22, en, n['dalga'], '#A9AFBA' if bos else n['renk'])
        z = zaman or datetime.fromisoformat(n['tarih']).strftime('%H.%M')
        ze = QFontMetricsF(tip(14)).horizontalAdvance(z)
        tb = y + boy / 2 + 26
        s.bolge.append((r, lambda: s.tikla(n['id'])))
        for t in sar(n['metin'], tip(17), en - (sag or ze + 20), 1):
            s.yazi(p, x, tb, t, tip(17), SOLUK if n['metin'] in SESTE else YAZI)
            if n['kusku']:
                kusku_ciz(p, x, tb, t, tip(17), n['kusku'])
        if not sag:
            s.yazi(p, x + en - ze, tb, z, tip(14), SOLUK)

    def onerili(s, p, n, x, y, en, boy=128, zaman=None):
        """Not satırı. Gelen Kutusu'ndaysa sağında önerilen konular durur; '+' daha açılmamış konu demek."""
        oner = [(ad, ('' if s.u.defter.konu_var(ad) else '+ ') + s._kisa(ad)) for ad in (n['oner'] or [])[:2]] if n['konu'] == KUTU and not n['dis'] else []
        sag = sum(QFontMetricsF(tip(15, 500)).horizontalAdvance(t) + 36 for _, t in oner)
        s.satir(p, n, x, y, en, boy, zaman=zaman, sag=sag)
        x += en
        for ad, t in oner[::-1]:
            c = s.u.defter.renk(ad)
            x -= s.dugme(p, x, y + boy / 2 + 4, t, lambda i=n['id'], ad=ad: s.p.tasi([i], ad), karis(c, '#FFFFFF', .45), c, sag=True) + 8

    @staticmethod
    def _kisa(ad):
        return ad if len(ad) < 15 else ad[:13].rstrip() + '…'

    def tikla(s, i):
        if s.tus & Qt.KeyboardModifier.ControlModifier or s.secili:
            s.secili ^= {i}
            s.p.secim_degisti()
        else:
            s.p.not_ac(i)
        s.update()

    def tazele(s):
        s.update()


class Akis(Sayfa):
    """Onaylanan masaüstü çizimi: solda söylenenler, sağda konular, arada teller."""
    acildi, dogum, an0 = True, {}, 0.

    def tazele(s):
        L = [n for n in s.u.defter.notlar(gun=time.strftime('%Y-%m-%d')) if not n['dis']]
        s.bugun = bool(L)
        s.notlar = L or [n for n in s.u.defter.notlar(en=12) if not n['dis']][:6]
        s.secili.intersection_update(n['id'] for n in s.notlar)
        s.p.secim_degisti()
        s.konular = [k for k in s.u.defter.konular() if k['ad'] != KUTU]
        s.setMinimumHeight(max(104 + 128 * len(s.notlar), 104 + 128 * min(5, len(s.konular)) + 110, 420))
        simdi, dogum = time.perf_counter(), {} if s.acildi else s.dogum
        s.dogum = {n['id']: dogum.get(n['id'], simdi + (i * .055 if s.acildi else 0)) for i, n in enumerate(s.notlar)}
        if s.acildi or set(s.dogum) - set(dogum):       # sayfa açılınca hepsi, sonra yalnız yeni notun teli uzanır
            s.canlan()
        s.acildi = False
        s.update()

    def canlan(s):
        """Teller bir kez soldan sağa uzanır, sonra durur."""
        if not hasattr(s, 'saat'):
            s.saat = QTimer(s, interval=20, timeout=s._kare)
        s.saat.start()

    def _kare(s):
        s.update()
        if time.perf_counter() - max(s.dogum.values(), default=s.an0) > 1.1:
            s.saat.stop()

    def ciz(s, p):
        W = s.width()
        en = min(440, W * .315)
        kx = max(W * .65, KENAR + en + 250)
        ken = W - KENAR - kx
        if not s.notlar:
            return s._bos(p)
        s.yazi(p, KENAR, 58, 'Bugün' if s.bugun else 'Son notlar', tip(30, 300, True))
        if s.bugun:
            d = date.today()
            t = f'{d.day} {AYLAR[d.month - 1]} {GUNLER[d.weekday()]}'
            s.yazi(p, KENAR + en - QFontMetricsF(tip(15)).horizontalAdvance(t), 58, t, tip(15), SOLUK)
        simdi = time.perf_counter()
        yer, bas = {}, [k for k in s.konular if any(n['konu'] == k['ad'] or k['ad'] in (n['oner'] or []) for n in s.notlar)]
        sira = (bas + [k for k in s.konular if k not in bas])[:5]
        for i, k in enumerate(sira):
            yer[k['ad']] = 96 + 128 * i + 57
        gelen = {}
        for i, n in enumerate(s.notlar):
            y0 = 96 + 128 * i + 42
            a = 1. if s.u.serit.sakin else yay(min(1., max(0., (simdi - s.dogum[n['id']]) / .85)))
            if n['konu'] in yer:
                j = gelen[n['konu']] = gelen.get(n['konu'], -1) + 1
                s._tel(p, KENAR + en + 2, y0, kx - 18, yer[n['konu']] + min(j, 3) * 13 - 6, n, a, i)
            elif n['konu'] == KUTU:
                for ad in (n['oner'] or [])[:2]:
                    if ad in yer:
                        s._nokta(p, KENAR + en + 8, y0, kx - 18, yer[ad] + 9, s.u.defter.renk(ad), a)
        for i, n in enumerate(s.notlar):
            s.onerili(p, n, KENAR, 96 + 128 * i, en, zaman=None if s.bugun else gun_adi(n['tarih']))
        for k in sira:
            s._konu(p, k, kx, yer[k['ad']], ken)
        if len(s.konular) > len(sira):
            y = 96 + 128 * len(sira) + 44
            kalan = [k for k in s.konular if k not in sira]
            r = QRectF(kx - 14, y - 32, ken + 28, 76)
            if s.ustunde(r):
                kutu(p, r, 14, QColor(255, 255, 255, 8))
            s.yazi(p, kx, y, f'{len(kalan)} konu daha', tip(20, 500))
            s.yazi(p, kx, y + 28, sar(', '.join(k['ad'] for k in kalan), tip(15), ken, 1)[0], tip(15), SOLUK)
            s.bolge.append((r, lambda: s.p.sayfa('konular')))

    def _tel(s, p, x0, y0, x1, y1, n, a, i):
        if a <= .02:
            return
        t = np.linspace(0, 1, 81)
        dx = x1 - x0
        b = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
        X = b[0] * x0 + b[1] * (x0 + .42 * dx) + b[2] * (x0 + .58 * dx) + b[3] * x1
        Y = b[0] * y0 + b[1] * y0 + b[2] * y1 + b[3] * y1
        guc = 5 + 24 * gecis(0, .16, t) * (1 - gecis(.5, .92, t)) * (1 + .5 * math.sin(i * 2.4))
        tel(p, X, Y, guc, 2.3 + i * 1.9 + .8 * a, n['renk'], n=22, tur=1.35, ince=9 - 6.5 * gecis(.1, .9, t), son=a, kalin=1.8)

    def _nokta(s, p, x0, y0, x1, y1, c, a):
        k = QPen(renk(c, .85 * a), 2.2)
        k.setCapStyle(Qt.PenCapStyle.RoundCap)
        k.setDashPattern([.01, 4.4])
        p.setPen(k)
        p.setBrush(Qt.BrushStyle.NoBrush)
        y = QPainterPath(QPointF(x0, y0))
        y.cubicTo(x0 + .5 * (x1 - x0), y0, x0 + .5 * (x1 - x0), y1, x1, y1)
        p.drawPath(y)

    def _konu(s, p, k, x, y, en):
        r = QRectF(x - 14, y - 50, en + 28, 108)
        if s.ustunde(r):
            kutu(p, r, 14, QColor(255, 255, 255, 8))
        t = f"{k['sayi']} not" + (f", bugün {k['bugun']}" if k['bugun'] else '')
        te = QFontMetricsF(tip(15)).horizontalAdvance(t)
        px = 46
        while px > 24 and QFontMetricsF(tip(px, 300, True)).horizontalAdvance(k['ad']) > en - te - 20:
            px -= 2
        s.yazi(p, x, y + 10, QFontMetricsF(tip(px, 300, True)).elidedText(k['ad'], Qt.TextElideMode.ElideRight, en - te - 20), tip(px, 300, True))
        s.yazi(p, x + en - te, y + 10, t, tip(15), k['renk'])
        if k['son']:
            s.yazi(p, x, y + 40, sar(k['son'], tip(15), en, 1)[0], tip(15), SOLUK)
        s.bolge.append((r, lambda: s.p.konu(k['ad'])))

    def _bos(s, p):
        W, H = s.width(), max(s.height(), 420)
        t = np.linspace(0, 1, 121)
        tel(p, KENAR + (W - 2 * KENAR) * t, np.full(121, H * .36), 6 + 60 * np.exp(-((t - .5) / .2) ** 2), 3.1, BELIRSIZ, UC, n=34, tur=2.2, ince=2.4, son=yay(min(1, (time.perf_counter() - s.an0) / 1.1)))
        for y, a, f, c in ((H * .62, '“Misola” de ve söyle' if s.u.ayar['dinle'] else 'Kısayola bas ve söyle', tip(34, 300, True), YAZI), (H * .62 + 40, s.u.ayar['kisayol'], tip(16), SOLUK)):
            s.yazi(p, (W - QFontMetricsF(f).horizontalAdvance(a)) / 2, y, a, f, c)


class Konular(Sayfa):
    def tazele(s):
        s.L = s.u.defter.konular()
        s.setMinimumHeight(120 + 104 * len(s.L))
        s.update()

    def ciz(s, p):
        W, y = s.width(), 96
        s.yazi(p, KENAR, 58, 'Konular', tip(30, 300, True))
        s.dugme(p, W - KENAR, 28, 'Yeni konu', s.p.yeni_konu, '#C4D9FF', '#8FB8FF', sag=True)
        t = np.linspace(0, 1, 71)
        for i, k in enumerate(s.L):
            r = QRectF(KENAR - 16, y, W - 2 * KENAR + 32, 104)
            if s.ustunde(r):
                kutu(p, r, 14, QColor(255, 255, 255, 8))
            c = '#A9AFBA' if k['ad'] == KUTU else k['renk']
            ax, sx = KENAR + (W - 2 * KENAR) * .46, W - KENAR - 90
            s.yazi(p, KENAR, y + 48, QFontMetricsF(tip(30, 300, True)).elidedText(k['ad'], Qt.TextElideMode.ElideRight, ax - KENAR - 30), tip(30, 300, True))
            s.yazi(p, KENAR, y + 78, sar(k['son'] or 'Henüz not yok', tip(15), ax - KENAR - 30, 1)[0], tip(15), SOLUK)
            tel(p, ax + (sx - ax) * t, np.full(71, y + 50.), min(26, 6 + 3 * math.sqrt(k['sayi'])) * np.sin(t * math.pi) ** 1.5 if k['sayi'] else t * 0, i * 2.7 + 1, c, n=13, ince=1.8, tur=1.9, o=.9 if k['sayi'] else .4)
            n = str(k['sayi'])
            s.yazi(p, W - KENAR - QFontMetricsF(tip(20)).horizontalAdvance(n), y + 56, n, tip(20), c)
            s.bolge.append((r, lambda ad=k['ad']: s.p.konu(ad)))
            y += 104


class NotListe(Sayfa):
    """Tek konu ya da arama sonucu."""
    baslik, ad = '', None

    def tazele(s):
        if s.ad:
            s.L = s.u.defter.notlar(konu=s.ad)
        s.secili.intersection_update(n['id'] for n in s.L)
        s.p.secim_degisti()
        s.setMinimumHeight(150 + 128 * (len(s.L) + 1) // 1)
        s.update()

    def ciz(s, p):
        W = s.width()
        iki = W > 1050
        en = (W - 2 * KENAR - (64 if iki else 0)) / (2 if iki else 1)
        c = s.u.defter.renk(s.ad) if s.ad else YAZI
        f = tip(56 if s.ad else 30, 300, True)
        ust = 96 if s.ad else 58
        ae = s.yazi(p, KENAR, ust, QFontMetricsF(f).elidedText(s.ad or s.baslik, Qt.TextElideMode.ElideRight, W - 2 * KENAR - 420), f)
        if s.ad:
            s.yazi(p, KENAR + ae + 22, ust, f'{len(s.L)} not', tip(17), c)
            x = W - KENAR
            for t, g in ((('Birleştir', s.p.birlestir), ('Adını değiştir', s.p.adlandir)) if s.ad != KUTU else ()) + ((('Aktar', s.p.konuyu_aktar),) if s.L else ()):
                x -= s.dugme(p, x, ust - 34, t, g, IKINCI, sag=True) + 4
            t = np.linspace(0, 1, 121)
            tel(p, KENAR + (W - 2 * KENAR) * t, np.full(121, ust + 44.), 3 + 15 * np.sin(t * math.pi * 2) ** 2, 2.2, c, UC, n=16, ince=2, tur=2.4)
        y0 = ust + (76 if s.ad else 26)
        for i, n in enumerate(s.L):
            k, r = (i % 2, i // 2) if iki else (0, i)
            s.onerili(p, n, KENAR + k * (en + 64), y0 + r * 120, en, 120, zaman=(f"{n['konu']}, " if not s.ad else '') + gun_adi(n['tarih']))
        if not s.L:
            s.yazi(p, KENAR, y0 + 40, 'Burada not yok' if s.ad else 'Bulunamadı', tip(17), SOLUK)
        s.setMinimumHeight(int(y0 + 120 * math.ceil(len(s.L) / (2 if iki else 1)) + 40))


class Ust(Tuval):
    """Üstteki satır."""
    def __init__(s, pencere):
        super().__init__(pencere)
        s.p = pencere
        s.setFixedHeight(UST)

    def ciz(s, p):
        W = s.width()
        isaret(p, KENAR, 25)
        x = KENAR + 62
        for ad, t in (('akis', 'Akış'), ('konular', 'Konular'), ('ayarlar', 'Ayarlar')):
            f = tip(15, 500)
            en = QFontMetricsF(f).horizontalAdvance(t)
            r = QRectF(x - 13, 14, en + 26, 44)
            s.yazi(p, x, 41, t, f, YAZI if s.p.acik in (ad, {'konular': 'konu'}.get(ad)) or s.ustunde(r) else SOLUK)
            s.bolge.append((r, lambda ad=ad: s.p.sayfa(ad)))
            x += en + 26
        acik = s.p.u.ayar['dinle']
        t, f = '“Misola” de' if acik else '“Misola” kapalı', tip(15, 500)
        en = QFontMetricsF(f).horizontalAdvance(t) + 60
        r = QRectF(W - KENAR - en, 14, en, 44)
        c = '#7CE0B8' if acik else '#8C93A0'
        kutu(p, r, 12, renk(c, .16 if s.ustunde(r) else .10), renk(c, .3))
        p.setPen(QPen(QColor(c), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for dx, h in ((2, 0), (5.4, 3), (9, 6), (12.6, 3), (16, 0)):
            h = h if acik else 0
            p.drawLine(QPointF(r.x() + 16 + dx, 36 - h - .4), QPointF(r.x() + 16 + dx, 36 + h + .4))
        s.yazi(p, r.x() + 44, 41, t, f, '#A9F0D3' if acik else IKINCI)
        s.bolge.append((r, lambda: s.p.u.dinle_ayari(not s.p.u.ayar['dinle'])))
        s.p.ara.setGeometry(int(r.x()) - 14 - 268, 14, 268, 44)


class Secim(Tuval):
    """Birden çok not seçilince altta çıkan satır."""
    def __init__(s, pencere):
        super().__init__(pencere)
        s.p = pencere
        s.hide()

    def ciz(s, p):
        kutu(p, s.rect(), 26, QColor('#12161D'), QColor(CIZGI))
        s.yazi(p, 26, 34, f'{len(s.p.secili())} not', tip(16, 500))
        x = s.width() - 12
        for t, f in (('Bırak', s.p.secimi_birak), ('Sil', lambda: s.p.sil(s.p.secili())), ('Taşı', lambda: s.p.tasi_sec(s.p.secili(), s.mapToGlobal(QPoint(120, 0)))), ('Aktar', lambda: s.p.aktar_menu(s.p.secili(), s.mapToGlobal(QPoint(60, 0))))):
            x -= s.dugme(p, x, 4, t, f, IKINCI if t in ('Bırak', 'Sil') else YAZI, sag=True) + 2


class Bildir(Tuval):
    """Altta kısa sonuç ve geri al."""
    def __init__(s, pencere):
        super().__init__(pencere)
        s.saat = QTimer(s, singleShot=True, timeout=s.hide)
        s.hide()

    def goster(s, yazi, geri=None, dugme='Geri al'):
        s.t, s.g, s.d = yazi, geri, dugme
        en = QFontMetricsF(tip(16, 500)).horizontalAdvance(yazi) + 56 + (QFontMetricsF(tip(15, 500)).horizontalAdvance(dugme) + 36 if geri else 0)
        s.resize(int(en), 52)
        s.yerles()
        s.show()
        s.raise_()
        s.update()
        s.saat.start(6000 if geri else 3500)

    def yerles(s):
        s.move((s.parent().width() - s.width()) // 2, s.parent().height() - 84)

    def ciz(s, p):
        kutu(p, s.rect(), 26, QColor('#12161D'), QColor(CIZGI))
        s.yazi(p, 28, 32, s.t, tip(16, 500))
        if s.g:
            s.dugme(p, s.width() - 12, 4, s.d, lambda: (s.hide(), s.g()), '#C4D9FF', sag=True)


class Pencere(QWidget):
    def __init__(s, u):
        super().__init__()
        s.u, s.acik = u, 'akis'
        s.setWindowTitle('Misola')
        s.setStyleSheet(BICIM)
        s.setMinimumSize(980, 640)
        g = u.serit.screen().availableGeometry()
        s.resize(min(1440, g.width() - 160), min(900, g.height() - 90))
        s.move(g.center() - s.rect().center())
        s.ust = Ust(s)
        s.ara = QLineEdit(s, placeholderText='Notlarında ara')
        s.ara.setFont(tip(15))
        s.ara.textChanged.connect(s._ara)
        s.sayfalar, s.yigin = {}, QStackedWidget(s)
        for ad, sf in (('akis', Akis(s)), ('konular', Konular(s)), ('konu', NotListe(s)), ('ara', NotListe(s)), ('ayarlar', Ayarlar(s))):
            sf.L = []
            s.sayfalar[ad] = sf
            s.yigin.addWidget(kaydir(sf))
        s.secim, s.bildir = Secim(s), Bildir(s)
        s.ayrinti, s.kasa = Ayrinti(s), Kasa(s)
        for t, f in (('Ctrl+K', lambda: (s.ara.setFocus(), s.ara.selectAll())), ('Ctrl+Z', s.geri_al), ('Escape', s._kac)):
            QShortcut(QKeySequence(t), s, activated=f)
        try:                                            # başlık çubuğu pencereyle aynı renkte
            h = int(s.winId())
            for k, v in ((20, 1), (35, 0x000D0908), (34, 0x00221A17)):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(h, k, ctypes.byref(ctypes.c_int(v)), 4)
        except OSError:
            pass
        s.sayfa('akis')

    # ---- yerleşim

    def resizeEvent(s, e):
        s.ust.setGeometry(0, 0, s.width(), UST)
        s.yigin.setGeometry(0, UST, s.width(), s.height() - UST)
        s.secim.setGeometry((s.width() - 480) // 2, s.height() - 84, 480, 52)
        s.bildir.yerles()
        s.ayrinti.yerles()
        s.kasa.yerles()

    def paintEvent(s, e):
        p = QPainter(s)
        g = QRadialGradient(s.width() * .46, s.height() * .48, max(s.width() * .62, 600))
        g.setColorAt(0, QColor('#10131B'))
        g.setColorAt(.72, QColor('#08090D'))
        p.fillRect(s.rect(), g)

    def _kac(s):
        if s.kasa.isVisible():
            if s.kasa.soru:
                s.u.sordu = None
            s.kasa.hide()
        elif s.ayrinti.isVisible():
            s.ayrinti.kapan()
        elif s.secili():
            s.secimi_birak()
        elif s.ara.text():
            s.ara.clear()
        elif s.acik == 'konu':
            s.sayfa('konular')

    def closeEvent(s, e):
        if not s.ayrinti.kaydet():
            return e.ignore()
        s.ayrinti.sus()

    # ---- sayfalar

    def sayfa(s, ad):
        s.acik = ad
        s.secimi_birak()
        if ad != 'ara' and s.ara.text():
            s.ara.blockSignals(True)
            s.ara.clear()
            s.ara.blockSignals(False)
        s.yigin.setCurrentIndex(list(s.sayfalar).index(ad))
        s.sayfalar['akis'].acildi, s.sayfalar['akis'].an0 = ad == 'akis', time.perf_counter()
        if ad != 'ara':
            s.sayfalar[ad].setFocus()
        s.sayfalar[ad].tazele()
        s.ust.update()

    def konu(s, ad):
        s.sayfalar['konu'].ad = ad
        s.sayfa('konu')
        s.yigin.currentWidget().verticalScrollBar().setValue(0)

    def _ara(s, t):
        if t.strip():
            sf = s.sayfalar['ara']
            sf.L, sf.baslik = s.u.defter.notlar(ara=t), 'Bulunanlar'
            if s.acik != 'ara':
                s.onceki = s.acik
                s.sayfa('ara')
            sf.tazele()
        elif s.acik == 'ara':
            s.sayfa(getattr(s, 'onceki', 'akis'))

    def tazele(s):
        """Notlar değişti."""
        if s.isVisible():
            sf = s.sayfalar[s.acik]
            if s.acik == 'ara':
                sf.L = s.u.defter.notlar(ara=s.ara.text())
            sf.tazele()
            s.ayrinti.tazele()
        s.ust.update()

    # ---- seçim ve işlemler

    def secili(s):
        return list(s.sayfalar[s.acik].secili) if s.acik in ('akis', 'konu', 'ara') else []

    def secim_degisti(s):
        s.secim.setVisible(bool(s.secili()))
        s.secim.raise_()
        s.secim.update()

    def secimi_birak(s):
        for sf in s.sayfalar.values():
            if getattr(sf, 'secili', None):
                sf.secili.clear()
                sf.update()
        s.secim.hide()

    def not_ac(s, i):
        s.ayrinti.ac(i)

    def geri_al(s, no=None):
        if s.focusWidget() is s.ayrinti.yazi and no is None:
            return s.ayrinti.yazi.undo()
        r = s.u.geri_al(no)
        if r:
            s.bildir.goster(GERI_ALINMADI.get(r, 'Geri alındı'))

    def _renkli(s, haric=()):
        return [(k['ad'], k['renk']) for k in s.u.defter.konular() if k['ad'] not in haric]

    def tasi_sec(s, idler, yer):
        q = Secici(s, s._renkli(), yer)
        q.secildi.connect(lambda ad: s.tasi(idler, ad))

    def tasi(s, idler, ad):
        from .ortak import ek
        no, say = s.u.konuya(idler, ad)
        s.secimi_birak()
        if no:
            ad = s.u.defter.konu_adi(ad, False)
            s.bildir.goster((f'{say} not ' if say > 1 else '') + f'{ek(ad)} taşındı', lambda: s.geri_al(no))

    def sil(s, idler):
        acik = s.ayrinti.n
        kayit = s.ayrinti.kaydet()
        if not kayit:
            return
        if kayit == 'ayri':                            # not başka yerde değişmiş ya da silinmiş: kullanıcının görmediği hâli silinmez
            idler = [i for i in idler if i != acik['id']]
            if not idler:
                return
        no = s.u.defter.sil(idler)
        s.secimi_birak()
        if no:
            n = s.ayrinti.n
            if n and not n['dis'] and n['id'] in idler:
                s.ayrinti.kapan(False)
            s.bildir.goster('Silindi' if len(idler) == 1 else f'{len(idler)} not silindi', lambda: s.geri_al(no))

    def yeni_konu(s):
        q = Secici(s, s._renkli(), s.mapToGlobal(QPoint(s.width() - KENAR - 320, UST + 80)), ipucu='Konunun adı')
        q.secildi.connect(lambda ad: s.konu(s.u.konu_ac(ad)))

    def birlestir(s):
        ad = s.sayfalar['konu'].ad
        q = Secici(s, s._renkli((ad, KUTU)), s.mapToGlobal(QPoint(s.width() - KENAR - 320, UST + 110)), yeni='', ipucu=f'{ad} hangi konuya katılsın?')

        def yap(hedef):
            no = s.u.birlestir(ad, hedef)
            s.konu(hedef)
            if no:
                s.bildir.goster(f'{ad}, {hedef} ile birleşti', lambda: (s.geri_al(no), s.konu(ad)))
        q.secildi.connect(yap)

    def adlandir(s):
        ad = s.sayfalar['konu'].ad
        q = Secici(s, [], s.mapToGlobal(QPoint(s.width() - KENAR - 420, UST + 110)), yeni='Adı “{}” olsun', ipucu='Yeni ad')
        q.alan.setText(ad)
        q.alan.selectAll()

        def yap(yeni):
            try:
                s.konu(s.u.adlandir(ad, yeni))
            except ValueError as e:
                s.bildir.goster(str(e))
            except OSError:
                s.bildir.goster('Klasörün adı değişmedi, başka bir programda açık olabilir')
        q.secildi.connect(yap)

    def konuyu_aktar(s):
        s.aktar_menu([n['id'] for n in s.u.defter.notlar(konu=s.sayfalar['konu'].ad, en=-1)], s.mapToGlobal(QPoint(s.width() - KENAR - 330, UST + 110)))

    def aktar_menu(s, idler, yer):
        s.u.aktar_menu(s, [s.u.defter.not_(i) for i in idler], yer)
