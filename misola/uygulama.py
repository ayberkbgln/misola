"""Pencereler, tepsi simgesi ve kısayol. Çekirdek ayrı iplerde çalışır, buraya yalnız haber yollar."""
import getpass, json, sqlite3, sys, tempfile, threading, time, traceback
from collections import deque
from pathlib import Path
from PySide6.QtCore import QLockFile, QObject, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QCursor, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QSystemTrayIcon

from . import aktar, sistem
from .anlam import Anlam, oz
from .arayuz.esles import Esles
from .arayuz.ortak import CIZGI, GERI_ALINMADI, UC, YAZI, ZEMIN, isaret, kutu, tip, yazitipleri
from .arayuz.serit import Serit
from .ayar import KURULU, MAGAZA, VERI, Ayar, belgeler, gunluk, hata_yaz, ic_ice, iki_surum, oteki_notlar
from .cekirdek import Cekirdek
from .defter import ANLAMADIM, KUTU, SESTE, Defter, kat
from .drive import DriveYeri
from .esit import ALT, Esit, bulut_klasoru
from .konu import Yer
from .magaza import kendi_acildi
from .ses import IZIN_YOK, sesleri_eskit
from .sistem.kisayol import Kisayol, goster as tus_yazi

MENU = '''QMenu{background:#12161D;border:1px solid #2A2E37;border-radius:12px;padding:6px}
QMenu::item{color:#ECEEF3;padding:9px 26px 9px 16px;border-radius:8px}QMenu::item:selected{background:#1E242E}
QMenu::item:disabled{color:#7A818D}QMenu::separator{height:1px;background:#2A2E37;margin:6px 10px}
QMenu::indicator{width:8px;height:8px;border-radius:4px;margin-left:10px;background:#2A2E37}QMenu::indicator:checked{background:#7CE0B8}'''


def simge(n=64, c=YAZI):
    g = QPixmap(n, n)
    g.fill(Qt.GlobalColor.transparent)
    p = QPainter(g)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    b = n * .92 / 34
    isaret(p, n * .04, n / 2 - 11 * b, c, 1, b)
    p.end()
    return QIcon(g)


def uygulama_resmi(n, pay=0):
    """Koyu kutuda üç tel: açık zeminde de koyu zeminde de okunur. `pay`: kutunun çevresinde kalan boşluk."""
    g = QPixmap(n, n)
    g.fill(Qt.GlobalColor.transparent)
    p = QPainter(g)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(pay, pay)
    n -= 2 * pay
    kutu(p, QRectF(0, 0, n, n), n * .24, ZEMIN, CIZGI if n >= 32 else None)
    b = n * (.7 if n >= 32 else .8) / 34
    isaret(p, (n - 34 * b) / 2, n / 2 - 11 * b, UC, 1, b, 1.6 if n >= 48 else 2.2 if n >= 24 else 2.8)
    p.end()
    return g


def uygulama_simgesi():
    q = QIcon()
    for n in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        q.addPixmap(uygulama_resmi(n))
    return q


class Uygulama(QObject):
    haber = Signal(str, dict)
    degisti = Signal()

    def __init__(s, q, ayar=None, kaynak=None):
        super().__init__()
        s.q, s.ayar, s.pencere = q, ayar or Ayar(), None
        s.defter = Defter(s.ayar['notlar'], s.ayar.veri, s.ayar['cihaz'])
        s.anlam = Anlam(s.ayar.veri)
        s.yer = Yer(s.defter, s.anlam, lambda: s.ayar['dil'])
        s.yer.acma = s._acma
        s.sorular = deque()
        s.tekrar, s.tekrarlar, s.suren = None, {}, None      # yeniden söylenecek not, {yeni kayıt: eski not}, süren kayıt
        s.deneme = dict(hal='', metin='')
        s.bakildi = None                                # bakımın yapıldığı gün
        s.haber.connect(s._haber, Qt.ConnectionType.QueuedConnection)
        s.cekirdek = Cekirdek(s.ayar, s.defter, lambda t, **v: s.haber.emit(t, v), yerlestir=s.yer.bul, kaynak=kaynak)
        s.degisti.connect(s._tazele, Qt.ConnectionType.QueuedConnection)
        s.defter.dinleyen.append(lambda o: s.degisti.emit())
        s.drive = DriveYeri(s.ayar)
        s.esit = Esit(s.defter, s.ayar, s.degisti.emit, drive=lambda: s.drive)
        s.esles = Esles(s)
        q.applicationStateChanged.connect(lambda h: h == Qt.ApplicationState.ApplicationActive and s.esit.uyan.set())
        s.serit = z = Serit(s.cekirdek.seviye, sistem.canlandirma_kapali())
        z.kayitta = lambda: s.cekirdek.kayit is not None
        z.bas.connect(lambda: s.dugme('tik'))
        z.geri_al.connect(lambda i: s._yerinde(i) and s._geri_al(i))
        z.sil.connect(lambda i: s._yerinde(i) and s.defter.sil(i))
        z.sakla.connect(s._yanit)
        z.tekrar.connect(s._tekrar)
        z.sure.timeout.connect(s._sor)
        z.konu_sec.connect(lambda i, konu: s._yerinde(i) and s._konu_sec(i, konu))
        z.notu_ac.connect(lambda i: s.ac(i))
        z.menu.connect(lambda n: s.menu.popup(n - QPoint(0, s.menu.sizeHint().height() + 8)))
        s._menu_kur()
        s.kisayol = Kisayol(lambda: s.dugme('kisayol'))
        q.installNativeEventFilter(s.kisayol)
        s.kisayol.koy(s.ayar['kisayol'])
        s.tarama = QTimer(s, singleShot=True, timeout=s._tara)
        s.bakis = QTimer(s, interval=2000, timeout=s._bak)
        s.gun, s.sordu, s.grup = None, False, None
        s.bakilan, s.onerilen, s.oneren, s.kapaniyor = None, {}, None, False

    def basla(s):
        s._serit_kal()
        s.cekirdek.basla()
        s._tazele()
        s.tarama.start(300)
        s.bakis.start()
        s.anlam.basla(s.yer.yazilar, lambda: s.cekirdek.kayit is not None)
        s.defter.dinleyen.append(lambda o: s.anlam.uyan.set())
        s.esit.basla()
        if not s.kisayol.var:
            s.serit.hata(f"{tus_yazi(s.ayar['kisayol'])} başka bir programda. Ayarlardan yeni bir kısayol seç.")

    def kapat(s):
        s.kapaniyor = True
        s.kisayol.birak()
        s.serit.kapan()
        s.esles.dur()
        s.esit.dur()
        s.cekirdek.kapat()
        s.anlam.dur()
        if s.oneren:
            s.oneren.join(5)
        s.defter.kapat()

    # ---- akış

    def dugme(s, neden):
        if s.cekirdek.kayit is None and not s.serit.dinliyor:
            s.serit.dinle()                             # mikrofon açılırken ekran beklemesin
        s.cekirdek.dugme(neden)

    def _haber(s, t, v):
        z = s.serit
        if t == 'basladi':
            s.suren = v['id']
            if s.tekrar and v['neden'] == 'tekrar':
                s.tekrarlar[v['id']] = s.tekrar
            s.tekrar = None
            s.deneme = dict(hal='', metin='')
            s.anlam.isit()
            if not z.dinliyor:
                z.dinle()
        elif t == 'ara' and v['id'] == s.suren:
            konu = s.yer.bul(v['metin'], bekle=False)['konu']
            z.yaz(v['metin'], konu, konu and s.defter.renk(konu))
        elif t == 'yaziyor':
            z.toplan()
        elif t == 'bitti':
            n, anladi = s.defter.not_(v['id']), v.get('anladi', True)
            eski = s.tekrarlar.pop(v['id'], None)
            if eski and anladi:                         # ikinci söyleyiş ilkinin yerine geçer
                s.defter.sil(eski, metin=ANLAMADIM)
            yeni = v.get('yeni', False) and n['konu'] != KUTU
            say = s._yanina(n) if yeni and not v.get('kurtarildi') else 1
            if v.get('kurtarildi') or s.cekirdek.kayit is not None or z.hal == 'sor':
                pass
            elif not anladi:
                z.anlamadi(n['id'], v.get('sebep'))
            else:
                z.bitti(n['id'], n['konu'], n['renk'], s._oneriler(n['oner']), say, yeni)
        elif t == 'sor':
            s.sorular.append((v['id'], v['metin']))
            s._sor()
        elif t == 'bos':
            s.tekrarlar.pop(v.get('id'), None)
            if z.hal == 'dinle' and v.get('id') in (None, s.suren):      # önceki kaydın sonucu süren kaydı kapatmasın
                yazi = dict(mikrofon='Mikrofon bulunamadı', sessiz='Mikrofondan ses gelmiyor', anlaşılmadı='Anlayamadım').get(v['neden'])
                if yazi and v['neden'] != 'anlaşılmadı' and sistem.mikrofon_izni() == 'yok':
                    yazi = IZIN_YOK
                z.hata(yazi) if yazi else z.dur()
                s._sor()
        elif t == 'hata':
            z.hata(v['yazi'])
        elif t == 'deneme':
            s.deneme = v
            if s.pencere:
                s.pencere.sayfalar['ayarlar'].denendi()
        elif t == 'dinliyor':
            s.m_dinle.setChecked(v['acik'])
            if s.pencere:
                s.pencere.tazele()

    def _sor(s):
        z = s.serit
        if s.sorular and s.cekirdek.kayit is None and (z.hal == 'dur' or z.hal == 'dinle' and not z.dinliyor):
            z.sor(*s.sorular[0])                       # kayıt araya girerse soru sırada kalır

    def _yanit(s, i, evet):
        if s.sorular and s.sorular[0][0] == i:
            s.sorular.popleft()
            s.cekirdek.sakla(i, evet)
            QTimer.singleShot(0, s._sor)               # düğme önce şeridi kapatsın

    def _tekrar(s, i):
        """Anlaşılmayan not baştan söylenir. Anlaşılırsa eskisi çöpe gider."""
        if s.cekirdek.kayit is None:                    # süren kaydı bitirmesin
            s.tekrar = i
            s.dugme('tekrar')

    def geri_al(s, no=None):
        """Son ya da verilen işlemi geri alır. Not bir konudan geri çıkarıldıysa o konu ona bir daha önerilmez."""
        v = s.defter.islem(no)
        try:
            sonuc = s.defter.geri_al(no)
        except (OSError, sqlite3.Error) as e:           # işlem olduğu gibi kaldı, yeniden denenebilir
            print('geri alınamadı:', type(e).__name__, file=sys.stderr)
            return 'kilitli' if isinstance(e, PermissionError) else 'olmadi'
        if sonuc == 'yer':
            var = {i for i, _, _ in s.defter.hepsi()}
            idler = [i for i in v.get('secilen') or [e[0] for e in v['eski']] if i in var]
            s._istedi(idler)
            if v['yeni'] != KUTU:
                s._istemedi([i for i in idler if s.defter.not_(i)['konu'] != v['yeni']], v['yeni'])
        return sonuc

    def _yerinde(s, i):
        """Şerit dururken not pencereden silinmiş ya da taşınmışsa şeridin düğmeleri ona dokunmaz."""
        n = s.defter.not_(i)
        if not n['sil'] and n['konu'] == s.serit.bilgi.get('konu'):
            return True
        s.serit.hata('Notun yeri değişmiş, dokunmadım.')

    def _geri_al(s, i):
        """Şeritten: konudan alır, Gelen Kutusu'na koyar. Söylediğin söz kaybolmaz."""
        konu = s.defter.not_(i)['konu']
        sonuc = s.geri_al(s.grup[1]) if s.grup and s.grup[0] == i else None
        s.grup = None
        if sonuc in GERI_ALINMADI:
            return s.serit.hata(GERI_ALINMADI[sonuc])
        if s.defter.not_(i)['konu'] == konu != KUTU:
            try:
                s.defter.tasi(i, KUTU)
            except (OSError, sqlite3.Error) as e:
                return s.serit.hata(GERI_ALINMADI['kilitli' if isinstance(e, PermissionError) else 'olmadi'])
            s._istemedi([i], konu)
        s.serit.geri(i, s._oneriler(s.defter.not_(i)['oner']))

    def _istemedi(s, idler, konu):
        """Kullanıcı bu notları bu konudan çıkardı: konu onlara yeniden önerilmez, kendiliğinden de konmaz."""
        if idler:
            h = s._haric()
            for i in idler:
                h[i] = [*(k for k in h.get(i, []) if k != konu), konu]
            s._haric(h)
            s.defter.oner_koy({i: s.yer.oner(s.defter.not_(i)['metin'], haric=h[i]) for i in idler})
            if not s.defter.konu_var(konu):             # notu geri alınca konu da kapandı
                s._acma(konu)

    def _istedi(s, idler):
        """Not kullanıcının eliyle bir konuda: orayı daha önce istememişse de artık istiyor."""
        h, simdi = s._haric(), {i: s.defter.not_(i)['konu'] for i in idler}
        if any(k in h.get(i, ()) for i, k in simdi.items()):
            s._haric({i: [k for k in L if k != simdi.get(i)] for i, L in h.items()})

    def _haric(s, yeni=None):
        """{not: kullanıcının onu geri çıkardığı konular}"""
        if yeni is not None:
            s.defter.bilgi('haric', json.dumps({i: k for i, k in yeni.items() if k}, ensure_ascii=False))
        return json.loads(s.defter.bilgi('haric') or '{}')

    def _acma(s, konu=None, kapat=True):
        """Kullanıcının kapattığı günlük konular: Misola bunları kendiliğinden açmaz, yalnız önerir. Kullanıcı kendisi açarsa listeden çıkar."""
        L, a = json.loads(s.defter.bilgi('acma') or '[]'), konu and s.yer.hazir.ad.get(kat(konu))
        if a and (a in L) != kapat:
            L = [*L, a] if kapat else [q for q in L if q != a]
            s.defter.bilgi('acma', json.dumps(L))
        return L

    def birlestir(s, kaynak, hedef):
        no = s.defter.birlestir(kaynak, hedef)
        if not s.defter.konu_var(kaynak):
            s._acma(kaynak)
        return no

    def adlandir(s, eski, yeni):
        """Konunun adı değişince istenmediği notlar yeni adıyla da bilinir; eskisi, ad geri alınabilir diye durur."""
        s.defter.adlandir(eski, yeni)
        ad = s.defter.konu_adi(yeni, False)
        if not s.defter.konu_var(eski):
            s._acma(eski)
        s._haric({i: [*L, ad] if eski in L and ad not in L else L for i, L in s._haric().items()})
        return ad

    def _konu_sec(s, i, konu):
        no, say = s.konuya([i], konu)
        s.grup = (i, no) if say > 1 else None
        n = s.defter.not_(i)
        s.serit.bitti(i, n['konu'], n['renk'], say=say)

    def _oneriler(s, oner):
        """Şeridin düğmeleri: ad, renk, konu daha açılmamış mı."""
        return [(a, s.defter.renk(a), not s.defter.konu_var(a)) for a in oner or []]

    def konuya(s, idler, ad):
        """Notları konuya taşır. Konu yeni açılıyorsa Gelen Kutusu'nda bekleyen, kesin oraya ait notlar da gider; hepsi tek işlemdir.
        Dönen: geri alma numarası, giden not sayısı."""
        idler = secilen = list(idler)
        eski = {i: s.defter.not_(i)['konu'] for i in idler}
        if not s.defter.konu_var(ad):
            ad = s.konu_ac(ad)
            idler = idler + [j for j in s.yer.bekleyen(ad, s._haric()) if j not in idler]
        ad = s.defter.konu_adi(ad, False)
        no = s.defter.tasi(idler, ad, secilen=secilen)
        s._istedi(secilen)
        if no and ad == KUTU:                           # elle kutuya döndürdü
            for k in {*eski.values()} - {KUTU}:
                s._istemedi([i for i in secilen if eski[i] == k], k)
        return no, len(idler)

    def konu_ac(s, ad):
        """Kullanıcı konuyu kendisi açtı: daha önce kapatmışsa da artık istiyor."""
        ad = s.defter.konu_ac(ad)
        s._acma(ad, False)
        return ad

    def _yanina(s, n):
        """Konu bu notla açıldı: Gelen Kutusu'nda bekleyen, kesin oraya ait notlar yanına gider. Hepsi tek işlem, geri alınca birlikte dönerler. Dönen: konudaki not sayısı."""
        i, konu = n['id'], n['konu']
        if n['neden'] and n['neden']['tur'] == 'söyledin':
            s._acma(konu, False)
        s.grup = None
        try:
            no = s.defter.tasi(s.yer.bekleyen(konu, s._haric()), konu, secilen=[i], acan=i)
        except (OSError, sqlite3.Error) as e:           # bir dosya başka programda açık: bekleyenler kutuda kalır
            print('bekleyenler taşınamadı:', type(e).__name__, file=sys.stderr)      # hatanın içinde dosya adı, yani notun sözü var
            return 1
        s.grup = i, no
        return len(s.defter.islem(no)['eski'])

    def _onerileri_tazele(s):
        """Bekleyen notların önerileri konular, yazı ya da dil değişince eskir. Arkada yenilenir, ekran beklemez."""
        if s.bakilan != s._bilinen() and s.cekirdek.kayit is None and not (s.oneren and s.oneren.is_alive()):
            s.oneren = threading.Thread(target=s._oneri_isle, daemon=True, name='oneri')
            s.oneren.start()

    def _bilinen(s):
        return s.defter.surum, s.anlam.surum, s.anlam.var, s.ayar['dil']

    def _oneri_isle(s, en=50):
        """Önerisi eskimiş en çok bu kadar nota bakar, kalanı sonraki turda."""
        try:
            simdi = s._bilinen()
            y, h, yeni, say, bitti, icerik = s.anlam.y, s._haric(), {}, 0, True, s.yer.hazirla()
            if s.anlam.var and any(oz(k['ad']) not in y for k in s.defter.konular() if k['ad'] != KUTU):
                s.bakilan = simdi                       # yeni konunun anlamı hesaplanınca yeniden bakılır
                return
            for i, metin, oner in s.defter.bekleyen():
                iz = icerik, metin, s.ayar['dil'], h.get(i, [])
                if metin in SESTE or s.anlam.var and oz(metin) not in y or s.onerilen.get(i) == (iz, oner):
                    continue
                if say == en:
                    bitti = False
                    break
                if s.kapaniyor:
                    return
                say += 1
                o = s.yer.oner(metin, haric=iz[3])
                s.onerilen[i] = iz, o
                if o != oner:
                    yeni[i] = o
            with s.defter.k:
                if s.defter.surum != simdi[0]:          # bu sırada bir not değişti ya da geri alındı: eski hesap yazılmaz
                    return
                if bitti:
                    s.bakilan = simdi
                ayni = {(i, m) for i, m, _ in s.defter.bekleyen()} if yeni else ()
                yeni = {i: o for i, o in yeni.items() if (i, s.onerilen[i][0][1]) in ayni}
                if yeni:
                    s.defter.oner_koy(yeni)
        except sqlite3.Error:                           # defter kapandı ya da meşgul, sonraki turda
            if not s.kapaniyor:
                hata_yaz()

    def _tazele(s):
        aktar.paylasim_sil(s.ayar.veri / 'paylas')
        s.gun = time.strftime('%Y-%m-%d')
        s.serit.gun([n for n in s.defter.notlar(gun=s.gun, en=30) if not n['dis']])
        if s.pencere:
            s.pencere.tazele()
        if s.defter.kayip and s.sordu is False:        # Escape ile ertelendiyse pencerenin açılmasını bekle
            s.ac()
        elif not s.defter.kayip:
            s.sordu = False

    def _tara(s):
        """Obsidian'da ya da klasörde yapılan değişiklikleri alır. Klasör büyüdükçe seyrek bakar, işlemciyi yormaz."""
        t = time.perf_counter()
        try:
            s.defter.tara()
            if s.bakildi != time.strftime('%Y-%m-%d') and s.defter.kok.is_dir():      # taramadan önce dizin boş olabilir, hangi sesin kalacağı bilinmez
                s._bakim()
        except OSError:
            pass
        s.tarama.start(int(max(2000, 200 * 1000 * (time.perf_counter() - t))))

    def _bak(s):
        s._sor()
        s._serit_kal()
        s._onerileri_tazele()
        if s.pencere and s.pencere.isVisible() and s.pencere.acik == 'ayarlar':
            s.pencere.sayfalar['ayarlar'].update()      # eşitleme durumu
        if s.gun != time.strftime('%Y-%m-%d'):
            s._tazele()

    def _serit_kal(s):
        s.serit.kal(s.ayar['serit'] and not sistem.tam_ekran())
        if not s.kisayol.var and not (s.pencere and s.pencere.sayfalar['ayarlar'].bekle):      # tuşu tutan program kapanmış olabilir
            s.kisayol.koy(s.ayar['kisayol'])
        ipucu = f"Misola\n{tus_yazi(s.ayar['kisayol'])}" if s.kisayol.var else 'Misola'      # kısayolu unutan simgede görsün
        if s.tepsi.toolTip() != ipucu:
            s.tepsi.setToolTip(ipucu)

    def serit_ayari(s, acik):
        s.ayar.koy(serit=bool(acik))
        s.m_serit.setChecked(bool(acik))
        s._serit_kal()

    def _bakim(s):
        s.defter.bakim()
        k = s.ayar.veri / 'ses'
        kalsin, sahipsiz = s.defter.sesler({y.stem for y in k.glob('*.opus')})
        sesleri_eskit(k, koru=kalsin | (sahipsiz if s.defter.eksik else set()))
        if s.ayar['ses_sakla'] == 'hemen':
            sesleri_eskit(k, gun=0, koru=kalsin | sahipsiz)
        s.bakildi = time.strftime('%Y-%m-%d')

    # ---- tepsi

    def _menu_kur(s):
        s.menu = m = QMenu()
        m.setWindowFlags(m.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m.setStyleSheet(MENU)
        m.setFont(tip(15))
        m.addAction('Not al', lambda: s.dugme('tik'))
        m.addAction('Notları aç', lambda: s.ac())
        s.m_vazgec = m.addAction('Vazgeç', s.cekirdek.vazgec)
        m.addSeparator()
        s.m_dinle = m.addAction('“Misola” deyince başla')
        s.m_dinle.setCheckable(True)
        s.m_dinle.setChecked(s.ayar['dinle'])
        s.m_dinle.triggered.connect(s.dinle_ayari)
        s.m_serit = m.addAction('Şerit hep altta dursun')
        s.m_serit.setCheckable(True)
        s.m_serit.setChecked(s.ayar['serit'])
        s.m_serit.triggered.connect(s.serit_ayari)
        m.addSeparator()
        m.addAction('Çık', s.q.quit)
        m.aboutToShow.connect(lambda: s.m_vazgec.setVisible(s.cekirdek.kayit is not None))
        acik = sistem.acik_cubuk()
        im = simge(c=YAZI if acik is False else '#1A1D24')
        im.setIsMask(acik is None)
        s.tepsi = QSystemTrayIcon(im, s)
        s.tepsi.setContextMenu(m)
        if not sistem.MAC:                              # Mac'te simgeye basınca menü açılır
            s.tepsi.activated.connect(lambda n: n == QSystemTrayIcon.ActivationReason.Trigger and s.ac())
        s.tepsi.show()

    def dinle_ayari(s, acik):
        s.ayar.koy(dinle=bool(acik))
        s.cekirdek.dinle(acik)

    def ac(s, i=None):
        """Ana pencereyi, istenirse bir notla açar."""
        if s.pencere is None:
            from .arayuz.pencere import Pencere
            s.pencere = Pencere(s)
        w = s.pencere
        sistem.calisma_yeri(True)
        w.setWindowState(w.windowState() & ~Qt.WindowState.WindowMinimized)
        w.show()
        w.raise_()
        w.activateWindow()
        w.sayfa(w.acik if w.acik != 'ara' else 'akis')
        if i:
            w.not_ac(i)
        if s.defter.kayip and not s.sordu and not w.kasa.isVisible():
            s.sordu = True
            w.kasa.karar(f'{len(s.defter.kayip)} notun dosyası yok', 'Dosyaları not klasöründe bulamıyorum. Yazıları Misola’da duruyor. Dosyaları yeniden yazayım mı, yoksa sen mi sildin?',
                         [('Geri koy', lambda: s.defter.kayip_karar(True)), ('Ben sildim', lambda: s.defter.kayip_karar(False))])

    def klasor_degis(s, yol):
        """Notlar yeni klasöre kopyalanır, eski klasör olduğu gibi kalır."""
        d, yeni = s.defter, Path(yol)
        if any(ic_ice(yeni, q) for q in oteki_notlar()):
            s.pencere.bildir.goster('Bu klasörü Misola’nın öteki sürümü kullanıyor, başka bir klasör seç')
            return False
        try:
            yeni.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=yeni) as f:
                f.write(b'1')
                f.flush()
            with d.k, s.ayar.k:
                eski, ayar = d.kok, s.ayar['notlar']
                kayip, yok = d.kayip, d.yok.copy()
                yazildi = False
                try:
                    with d._t():
                        d.kok = yeni
                        d._klasor_belli()
                        d.tara()
                        s.ayar.koy(notlar=str(yol))
                        yazildi = True
                except (OSError, sqlite3.Error):
                    d.kok, d.kayip, d.yok = eski, kayip, yok
                    if yazildi:
                        s.ayar.koy(notlar=ayar)
                    else:
                        s.ayar.d['notlar'] = ayar
                    raise
        except (OSError, sqlite3.Error):
            s.pencere.bildir.goster('Klasörü değiştiremedim.')
            return False
        s.degisti.emit()
        return True

    # ---- eşitleme

    def esit_satirlari(s, sayfa):
        e = s.ayar['esit']
        if e['acik'] and e.get('tur') == 'drive':
            yield 'Cihazlarınla eşitle', True, s.esles.kes
            yield 'Durum', s.esit.yazi(), s.esles.ac if s.esit.hal in ('giris', 'kasa') else s.esit.uyan.set
            yield 'Cihaz ekle', 'Kodu göster', lambda: s.pencere.kasa.goster(s.esit.anahtar(), True)
            return
        if s.drive.hazir():
            yield 'Cihazlarınla eşitle', 'Tarayıcıda bekliyor' if s.esles.suruyor else 'Google ile bağlan', s.esles.ac
        yield 'Bulut klasörüyle eşitle' if s.drive.hazir() else 'Cihazların arasında eşitle', e['acik'], lambda: s.esit.birak() if e['acik'] else s.esit_ac()
        if e['acik']:
            yield 'Bulut klasörü', e['klasor'], s.esit_sec
            yield 'Durum', s.esit.yazi(), s.esit.uyan.set
            yield 'Kurtarma anahtarı', 'Göster', lambda: s.pencere.kasa.goster(s.esit.anahtar())

    def esit_ac(s):
        """Daha önce bağlandığı klasöre döner; ilk seferde klasör sorar."""
        e = s.ayar['esit']
        try:
            if e['klasor'] and s.esit.var_mi(e['klasor']) and s.esit.anahtar():
                s.ayar.koy(esit=dict(e, acik=True, tur='klasor'))
                return s.esit.uyan.set()
        except (OSError, ValueError):
            pass
        s.esit_sec()

    def esit_sec(s):
        y = QFileDialog.getExistingDirectory(s.pencere, 'Google Drive, OneDrive ya da başka bir bulut klasörü seç', bulut_klasoru())
        if y:
            s.esit_bagla(str(Path(y).parent if Path(y).name == ALT else Path(y)))

    def esit_bagla(s, klasor):
        s.esles.klasor(klasor)

    # ---- aktarma

    def kopyala(s, notlar, w):
        s.q.clipboard().setText(aktar.metin(notlar))
        w.bildir.goster('Kopyalandı, Claude’a yapıştırabilirsin')

    def aktar_menu(s, w, notlar, yer):
        m = QMenu(w)
        m.setWindowFlags(m.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m.setStyleSheet(MENU)
        m.setFont(tip(15))
        m.addAction('Kopyala', lambda: s.kopyala(notlar, w))
        for y in [y for y in s.ayar['son_dosyalar'] if Path(y).exists()][:4]:
            m.addAction(f'{Path(y).stem} dosyasına ekle', lambda y=y: s._ekle(w, notlar, y))
        m.addAction('Dosya seç ve ekle', lambda: s._ekle(w, notlar))
        m.addAction('Yeni dosya aç', lambda: s._yeni(w, notlar))
        m.addAction('Paylaş', lambda: aktar.paylas(s.ayar.veri / 'paylas', notlar, int(w.winId())) or w.bildir.goster('Paylaş penceresi açılamadı'))
        y = m.sizeHint().height()
        m.popup(QPoint(yer.x(), yer.y() - y if yer.y() + y > w.screen().availableGeometry().bottom() - 20 else yer.y()))

    def _ekle(s, w, notlar, yol=None):
        yol = yol or QFileDialog.getOpenFileName(w, 'Hangi dosyaya eklensin?', s.ayar['notlar'], 'Yazı dosyaları (*.md *.markdown *.txt)')[0]
        if not yol:
            return
        try:
            iz = aktar.dosyaya_ekle(yol, notlar)
        except (ValueError, OSError) as e:
            return w.bildir.goster(str(e) if isinstance(e, ValueError) else 'Dosya açılamadı')
        s._son(yol)
        w.bildir.goster(f'{Path(yol).stem} dosyasına eklendi', lambda: w.bildir.goster('Geri alındı' if aktar.eklemeyi_geri_al(*iz) else 'Dosya sonradan değişmiş, dokunmadım'))

    def _yeni(s, w, notlar):
        yol = QFileDialog.getSaveFileName(w, 'Yeni dosya', str(belgeler() / aktar.dosya_adi(notlar)), 'Markdown (*.md)')[0]
        if yol:
            try:
                aktar.yeni_dosya(yol, notlar)
            except OSError:
                return w.bildir.goster('Dosya yazılamadı')
            s._son(yol)
            w.bildir.goster(f'{Path(yol).stem} oluştu')

    def _son(s, yol):
        yol = str(Path(yol))
        s.ayar.koy(son_dosyalar=[yol] + [y for y in s.ayar['son_dosyalar'] if y != yol][:5])


def _kilit(veri):
    veri.mkdir(parents=True, exist_ok=True)
    k = QLockFile(str(veri / f'misola-{getpass.getuser()}.lock'))
    k.setStaleLockTime(0)
    return k


def hata_yakala(goster):
    """Beklenmedik bir hatada uygulama kapanmasın, kayıt sürsün. Günlüğe yalnız hatanın yeri yazılır, not içeriği yazılmaz."""
    son = [-99.]

    def yakala(tur, e, iz):
        if time.monotonic() - son[0] > 10:              # çizim hatası her karede yinelenir
            son[0] = time.monotonic()
            if sys.stderr:
                gunluk(''.join(traceback.format_tb(iz)) + tur.__name__)
            goster('Dosya başka bir programda açık, yapamadım.' if issubclass(tur, PermissionError) else 'Bir şey ters gitti, notların duruyor.')
    sys.excepthook = yakala


def kapan(q, u):
    """Kurulum programı kapatmak istiyor. Not söylenirken kapanmaz, kurulum birkaç saniyede bir yeniden sorar."""
    if u.cekirdek.kayit is None:
        q.quit()


def calistir():
    kilit = _kilit(VERI)
    ilk = '--kapat' not in sys.argv and kilit.tryLock(0)
    if not ilk and not (VERI / 'ayar.json').exists():
        return 0                                       # ilk açılışta iki cihaz kimliği üretilmesin
    yeni = not (VERI / 'ayar.json').exists()
    ayar = Ayar()
    if sys.stderr is None or not sys.stderr.isatty():   # penceresiz açılınca sorunlar buraya yazılır, not içeriği yazılmaz
        g = ayar.veri / 'misola.log'
        try:
            sys.stderr = open(g, 'w' if g.exists() and g.stat().st_size > 500_000 else 'a', encoding='utf-8', buffering=1)
        except OSError:                                 # günlük tutulamıyorsa da açılır
            sys.stderr = None
    aktar.paylasim_sil(ayar.veri / 'paylas')            # not klasörüne ulaşılamasa da
    if not KURULU:
        sistem.kimlik()
    q = QApplication(sys.argv)
    q.setQuitOnLastWindowClosed(False)
    q.setApplicationName('Misola')
    yazitipleri()
    if not sistem.MAC:                                  # Mac'te simge paketten gelir
        q.setWindowIcon(uygulama_simgesi())
    if not sistem.yeri_uygun():
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(None, 'Misola', 'Önce Misola’yı Uygulamalar klasörüne sürükle, sonra oradan aç.')
        return 1
    ad = f'misola-{getpass.getuser()}-{ayar["cihaz"]}'
    k = QLocalSocket()
    k.connectToServer(ad)
    if k.waitForConnected(300):                         # zaten açık: onun penceresini getir. Kurulum programı kapatmak isteyebilir
        k.write(b'kapat' if '--kapat' in sys.argv else b'ac')
        k.waitForBytesWritten(300)
        return 0
    if not ilk:
        return 0
    QLocalServer.removeServer(ad)
    sunucu = QLocalServer()
    sunucu.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    sunucu.listen(ad)
    try:
        u = Uygulama(q, ayar)
    except OSError:                                     # not klasörünün diski takılı değil
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(None, 'Misola', f"Not klasörüne ulaşamıyorum:\n{ayar['notlar']}\n\nDiski takıp yeniden aç. Notlarına dokunmadım.")
        return 1

    def gelen():
        c = sunucu.nextPendingConnection()
        c.waitForReadyRead(300)
        m = bytes(c.readAll())
        c.close()
        kapan(q, u) if m == b'kapat' else u.ac()
    sunucu.newConnection.connect(gelen)
    hata_yakala(u.serit.hata)
    sistem.yeniden_acilinca(u.ac)
    q.commitDataRequest.connect(lambda _: u.pencere and u.pencere.ayrinti.kaydet())      # Windows kapanıyor ya da Store güncelliyor: yazılmakta olan düzeltme kaybolmasın
    u.basla()
    if any(ic_ice(ayar['notlar'], y) for y in oteki_notlar()):
        u.serit.hata('Bu klasörü Misola’nın öteki sürümü de kullanıyor. Ayarlardan başka klasör seç.')
    elif yeni and iki_surum():
        u.serit.hata('Misola’nın öteki sürümü de kurulu. Notlar karışmasın diye ayrı klasör açtım.')
    if '--arka' not in sys.argv and not (MAGAZA and kendi_acildi()):      # Windows'la birlikte açılınca yalnız saatin yanındaki simge görünür
        u.ac()
    r = q.exec()
    u.kapat()
    return r
