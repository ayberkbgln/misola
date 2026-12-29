"""Google Drive'a ya da bulut klasörüne bağlanma ve öteki cihazla eşleşme. Bekleten iş arkada yürür, pencereye yalnız sonucu gelir."""
import threading, time

from PySide6.QtCore import QObject, Signal

from ..esit import AnahtarYanlis, KlasorYeri, KodB, _Bitti, anahtar_oku
from ..yer import Giris


class Esles(QObject):
    olay = Signal(int, str, object)

    def __init__(s, u):
        super().__init__()
        s.u, s.no, s.nesil, s.iptal, s.suruyor = u, 0, None, threading.Event(), False
        s.olay.connect(s._geldi)

    def _arkada(s, is_, hata='Drive’a ulaşamıyorum'):
        no = s.no

        def don():
            try:
                son = is_()
            except _Bitti:                              # bu arada bağlandı ya da kapatıldı
                son = None
            except Giris:
                son = 'hata', 'Google ile bağlanamadım'
            except AnahtarYanlis as e:
                son = 'yanlis', str(e)
            except (OSError, ValueError, KeyError):
                son = 'hata', hata
            if son:
                s.olay.emit(no, *son)
        threading.Thread(target=don, daemon=True, name='esles').start()

    def _basla(s, drive):
        s.dur()
        e = s.u.esit
        with e.kilit:
            e.nesil += 1                                # önceki denemeden kalan iş artık bağlayamaz; bu denemede ilk bağlayan kazanır
            s.nesil = e.nesil
        s.suruyor, s.iptal = drive, threading.Event()

    def ac(s):
        """Tarayıcıda Google girişini açar. Hesapta not yoksa eşitlemeyi kurar, varsa öteki cihazın kodunu bekler."""
        s._basla(True)
        s.u.degisti.emit()
        iptal, no, n, e, d = s.iptal, s.no, s.nesil, s.u.esit, s.u.drive
        s._arkada(lambda: s._bagla(iptal, no, n, e, d))

    def _bagla(s, iptal, no, n, e, d):
        d.giris(iptal)
        s.olay.emit(no, 'girdi', None)
        y, a, ham = d.oturum(), e.ayar['esit'], e.sakli()
        bagli = a['acik'] and a.get('tur') == 'drive'
        if ham:                                         # süresi dolan giriş yenilendi ya da bu hesaba eskiden bağlıydı
            try:
                return ('bagli', None) if e.katil_yer(y, ham, n, iptal.is_set, not bagli) else None
            except AnahtarYanlis:
                if bagli:                               # başka hesaba girilmiş: notlar kendiliğinden oraya taşınmaz
                    e.uyan.set()
                    return 'hata', 'Bu Google hesabında notların yok'
        elif bagli:                                     # anahtar dosyası okunamıyor: hangi notlara bağlı olduğumuz bilinmeden yeni kasa açılmaz
            return 'hata', 'Anahtar okunamıyor, eşitlemeyi kapatıp yeniden aç'
        try:
            return 'yeni', e.kur_yer(y, n)
        except FileExistsError:
            pass
        kod = None
        while not iptal.is_set():
            if kod is None or time.monotonic() >= kod.son:
                kod = KodB()
                s.olay.emit(no, 'kod', kod.yazi)
            try:
                if kod.bekle(y, e, iptal, n):
                    return 'bagli', None
            except (Giris, _Bitti):
                raise
            except AnahtarYanlis:
                kod = None
            except OSError as x:                        # bağlantı koptu, aynı kodla sürer
                iptal.wait(getattr(x, 'sn', 5))

    def anahtar(s, yazi):
        """Kod okutamayan, öteki cihazdaki anahtarı elle yazar."""
        return s._elle(yazi, s.u.drive.oturum(), 'Drive’a ulaşamıyorum')

    def _elle(s, yazi, yer, hata):
        try:
            ham = anahtar_oku(yazi)
        except AnahtarYanlis as x:
            return str(x)
        e, n, iptal = s.u.esit, s.nesil, s.iptal

        def is_():
            try:
                return ('bagli', None) if e.katil_yer(yer, ham, n, iptal.is_set) else None
            except (_Bitti, AnahtarYanlis, Giris):
                raise
            except (OSError, ValueError, KeyError):
                return 'yanlis', hata                   # panel açık kalır, yeniden denenebilir
        s._arkada(is_)

    def klasor(s, yol):
        """Bulut klasörüne bağlar. Kasa varsa ve anahtarı bu bilgisayarda değilse sorar."""
        s._basla(False)
        e, n, iptal = s.u.esit, s.nesil, s.iptal

        def is_():
            if (ham := e.sakli()) and e.var_mi(yol):
                try:
                    return ('bagli', None) if e.katil_yer(KlasorYeri(yol), ham, n, iptal.is_set) else None
                except AnahtarYanlis:
                    pass
            try:
                return 'yeni', e.kur(yol, n)
            except FileExistsError:
                return 'sor', yol
        s._arkada(is_, 'Bu klasöre yazılamıyor')

    def dur(s):
        s.iptal.set()
        s.no += 1
        s.suruyor = False

    def vazgec(s):
        """Eşleşmeden kapatıldı: giriş de unutulur. O sırada bağlandıysa bağlantı kalır, haberi yoldadır."""
        e, drive = s.u.esit, s.suruyor
        with e.kilit:
            if s.iptal.is_set() or e.nesil != s.nesil:
                return
            e.nesil += 1
        s.dur()
        if drive:
            s.u.drive.cik()

    def kes(s):
        s.dur()
        s.u.esit.birak()
        s.u.drive.cik()

    def _geldi(s, no, tur, v):
        if no != s.no:
            return
        w = s.u.pencere
        if tur == 'girdi':
            return s.u.ac()                             # tarayıcıdan pencereye döner
        if tur == 'kod':
            return w.kasa.okut(v)
        if tur == 'sor':
            return w.kasa.sor(lambda yazi: s._elle(yazi, KlasorYeri(v), 'Klasördeki kasa okunamadı'))
        if tur == 'yanlis':
            w.kasa.hata = v
            return w.kasa.update()
        drive = s.suruyor
        s.dur()
        s.u.degisti.emit()
        if tur == 'yeni':
            return w.kasa.goster(v, drive)
        w.kasa.hide()
        w.bildir.goster(v or 'Bağlandı, notların geliyor')
