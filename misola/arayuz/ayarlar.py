"""Ayarlar sayfası: her satırda solda ad, sağda değer."""
import threading
from pathlib import Path
from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetricsF
from PySide6.QtWidgets import QFileDialog

from .. import sistem
from ..ayar import KURULU, MAGAZA, acilista
from ..sistem import kisayol
from .ortak import CIZGI, IKINCI, SOLUK, YAZI, kutu, renk, tip
from .tuval import Secici, Tuval

DILLER = [('tr', 'Türkçe'), ('en', 'English'), ('de', 'Deutsch'), ('es', 'Español'), ('fr', 'Français'), ('oto', 'Kendi anlasın')]
KENAR = 56
MIK = dict(iyi='Sesin iyi geliyor', kisik='Sesin kısık geliyor', gurultu='Ortam gürültülü', sessiz='Bu mikrofondan ses gelmiyor', duymadim='Seni duymadım', yok='Mikrofon bulunamadı', izin='Mikrofon izni kapalı')


OLCER = object()                                        # deneme sürerken değerin yerinde ses çubukları durur


class Ayarlar(Tuval):
    acilis_geldi = Signal(object, object)                # istenen, Windows'un yanıtı

    def __init__(s, pencere):
        super().__init__()
        s.p, s.bekle, s.acilis, s.soruluyor = pencere, False, None, False      # bekle: yeni kısayola basılmasını bekliyor. acilis None: Windows daha yanıt vermedi
        s.izin = 'var'
        s.acilis_geldi.connect(s._acilis_oldu)
        s.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        s.saat = QTimer(s, interval=33, timeout=s.update)      # denemede ses çubukları canlı

    def tazele(s):
        s.mik = [ad for _, ad in s.p.u.cekirdek.kaynak.liste()] if hasattr(s.p.u.cekirdek.kaynak, 'liste') else []
        s.izin = sistem.mikrofon_izni()
        if KURULU:
            s._acilis_sor(None)
        s.update()

    def satirlar(s):
        A, u = s.p.u.ayar, s.p.u
        yield 'Ses', None, None
        yield '“Misola” deyince başla', A['dinle'], lambda: u.dinle_ayari(not A['dinle'])
        yield 'Kısayol', 'Yeni tuşlara bas' if s.bekle else kisayol.goster(A['kisayol']), s._kisayol
        yield 'Mikrofon', A['mikrofon'] or 'Kendi seçsin' + (f", {A['son_mikrofon']}" if A['son_mikrofon'] else ''), s._mikrofon
        if s.izin == 'yok':
            yield 'Mikrofon izni kapalı', 'Aç', sistem.mikrofon_ayari
        yield 'Mikrofonu dene', s._deneme(), s._dene
        if (u.deneme['hal'] or u.cekirdek.mik_hal) in ('kisik', 'sessiz', 'duymadim'):
            yield f'{sistem.AD} ses ayarını aç', '', sistem.ses_ayari
        yield 'Konuştuğun dil', dict(DILLER)[A['dil']], s._dil
        yield 'Başlarken üç nota çal', A['nota'], lambda: s._koy(nota=not A['nota'])
        yield 'Şerit hep altta dursun', A['serit'], lambda: (u.serit_ayari(not A['serit']), s.update())
        yield 'Ses kayıtları', '30 gün dursun' if A['ses_sakla'] == '30gun' else 'Yazıya dönünce silinsin', s._sesler
        yield 'Notlar', None, None
        yield 'Klasör', A['notlar'], s._klasor
        yield 'Klasörü göster', '', lambda: sistem.goster(A['notlar'])
        yield 'Kelimelerin', f"{len(A['sozluk'])} kelime" if A['sozluk'] else 'Ekle', s._kelimeler
        yield 'Eşitleme', None, None
        yield from u.esit_satirlari(s)
        if KURULU:
            yield sistem.AD, None, None
            yield 'Bilgisayar açılınca başla', 'Windows’a soruyorum' if s.acilis is None else s.acilis, lambda: s._acilis_sor(None if s.acilis is None else not s.acilis)

    def ciz(s, p):
        en, x, y = min(820, s.width() - 2 * KENAR), KENAR, 58
        s.yazi(p, x, y, 'Ayarlar', tip(30, 300, True))
        y += 22
        for ad, deger, f in s.satirlar():
            if f is None and deger is None:
                y += 46
                s.yazi(p, x, y, ad, tip(15, 500), SOLUK)
                y += 14
                continue
            r = QRectF(x - 16, y, en + 32, 56)
            if f and s.ustunde(r):
                kutu(p, r, 12, QColor(255, 255, 255, 8))
            s.yazi(p, x, y + 34, ad, tip(17), YAZI)
            if isinstance(deger, bool):
                k = QRectF(x + en - 46, y + 15, 46, 26)
                kutu(p, k, 13, renk('#7CE0B8', .9) if deger else QColor('#232833'))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor('#08090D' if deger else '#8C93A0'))
                p.drawEllipse(QRectF(k.x() + (23 if deger else 3), k.y() + 3, 20, 20))
            elif deger is OLCER:
                s._olcer(p, x + en, y + 28)
            elif deger:
                m = QFontMetricsF(tip(16))
                t = m.elidedText(deger, Qt.TextElideMode.ElideMiddle, en - 300)
                s.yazi(p, x + en - m.horizontalAdvance(t), y + 34, t, tip(16), '#C4D9FF' if s.bekle and ad == 'Kısayol' else IKINCI)
            p.fillRect(QRectF(x, y + 56, en, 1), QColor(CIZGI))
            if f:
                s.bolge.append((r, f))
            y += 57
        if s.minimumHeight() != int(y + 60):
            s.setMinimumHeight(int(y + 60))

    # ---- değerler

    def _koy(s, **k):
        s.p.u.ayar.koy(**k)
        s.update()

    def _acilis_sor(s, istenen):
        """Mağaza sürümünde yanıt Windows'tan gelir, pencere onu beklemez."""
        if s.soruluyor:                                 # iki yanıt birbirini ezmesin
            return
        if MAGAZA:
            s.soruluyor, s.acilis = True, None
            s.update()
            threading.Thread(target=lambda: s.acilis_geldi.emit(istenen, acilista(istenen)), daemon=True).start()
        else:
            s._acilis_oldu(istenen, acilista(istenen))

    def _acilis_oldu(s, istenen, son):
        s.acilis, s.soruluyor = son, False
        if son is None and istenen is not None:
            s.p.bildir.goster('Windows yanıt vermedi, bir daha dene')
        elif MAGAZA and istenen not in (None, son):     # kullanıcı Görev Yöneticisi'nden kapattıysa yalnız kendisi açabilir
            s.p.bildir.goster('Windows izin vermedi, buradan değiştir')
            sistem.acilis_ayari()
        s.update()

    def _sec(s, L, f, ipucu='Seç', yeni=''):
        q = Secici(s.p, [(a, '#8FB8FF') for a in L], s.cursor().pos(), yeni=yeni, ipucu=ipucu)
        q.secildi.connect(f)

    def _mikrofon(s):
        s._sec(['Kendi seçsin', *s.mik], lambda a: s._koy(mikrofon='' if a == 'Kendi seçsin' else a))

    def _deneme(s):
        d = s.p.u.deneme
        if d['hal'] == 'dinle':
            return OLCER
        if not d['hal']:                                # deneme yapılmadıysa son notun sesi nasıl geldi
            return MIK.get(s.p.u.cekirdek.mik_hal, 'Başla')
        if d['hal'] in ('iyi', 'kisik', 'gurultu'):
            return f"{MIK[d['hal']]}: “{d['metin']}”" if d['metin'] else MIK[d['hal']] + ', söylediğini anlayamadım'
        return MIK[d['hal']]

    def _dene(s):
        c = s.p.u.cekirdek
        c.dene_birak() if s.p.u.deneme['hal'] == 'dinle' else c.dene()

    def denendi(s):
        s.saat.start() if s.p.u.deneme['hal'] == 'dinle' and s.isVisible() else s.saat.stop()
        s.update()

    def hideEvent(s, e):
        s.saat.stop()
        s.p.u.cekirdek.dene_birak()                     # sayfa kapanınca mikrofon da kapanır. Deneme daha başlamamış olabilir, o yüzden hâline bakılmaz

    def _olcer(s, p, sag, y):
        """Mikrofona gelen sesin son bir buçuk saniyesi."""
        L = list(s.p.u.cekirdek.seviye)[-48:]
        p.setPen(Qt.PenStyle.NoPen)
        for i, v in enumerate(L):
            p.setBrush(renk('#7CE0B8', .35 + .65 * v))
            h = 3 + 31 * v
            p.drawRoundedRect(QRectF(sag - 5 * (len(L) - i), y - h / 2, 3, h), 1.5, 1.5)
        t = 'Bir şey söyle'
        s.yazi(p, sag - 5 * len(L) - 20 - QFontMetricsF(tip(16)).horizontalAdvance(t), y + 6, t, tip(16), '#C4D9FF')

    def _dil(s):
        s._sec([a for _, a in DILLER], lambda a: s._koy(dil=next(k for k, v in DILLER if v == a)))

    def _sesler(s):
        s._sec(['30 gün dursun', 'Yazıya dönünce silinsin'], lambda a: s._koy(ses_sakla='30gun' if a[0] == '3' else 'hemen'))

    def _klasor(s):
        y = QFileDialog.getExistingDirectory(s.p, 'Notlar nerede dursun?', s.p.u.ayar['notlar'])
        if y and Path(y) != Path(s.p.u.ayar['notlar']):
            if s.p.u.klasor_degis(y):
                s.p.bildir.goster('Notlar yeni klasörde. Eskisi yerinde duruyor.')

    def _kelimeler(s):
        A = s.p.u.ayar

        def sec(w):
            if w in A['sozluk']:
                s._koy(sozluk=[q for q in A['sozluk'] if q != w], duzelt={a: b for a, b in A['duzelt'].items() if b != w})
                s.p.bildir.goster(f'“{w}” çıkarıldı')
            else:
                s._koy(sozluk=A['sozluk'] + [w])
                s.p.bildir.goster(f'“{w}” eklendi')
        s._sec(A['sozluk'], sec, 'Kelime ekle, çıkarmak için seç', '“{}” ekle')

    def _kisayol(s):
        s.bekle = True
        s.p.u.kisayol.birak()
        s.setFocus()
        s.grabKeyboard()
        s.update()

    def keyPressEvent(s, e):
        if not s.bekle:
            return super().keyPressEvent(e)
        k = e.key()
        if k in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr):
            return
        u, yeni = s.p.u, kisayol.basilan(e)
        s._bekleme_bitti()
        if k != Qt.Key.Key_Escape and yeni and u.kisayol.koy(yeni):
            u.ayar.koy(kisayol=yeni)
        else:
            u.kisayol.koy(u.ayar['kisayol'])
            if k != Qt.Key.Key_Escape:
                s.p.bildir.goster('Bu tuşlar kullanılamıyor, başka bir şey dene')
        s.update()

    def _bekleme_bitti(s):
        s.bekle = False
        s.releaseKeyboard()

    def focusOutEvent(s, e):
        if s.bekle:
            s._bekleme_bitti()
            s.p.u.kisayol.koy(s.p.u.ayar['kisayol'])
            s.update()
