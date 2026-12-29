"""Microsoft Store sürümü. Paketteki program 'Run' kaydıyla başlatılamaz; Windows'la birlikte açılmak paketin başlangıç görevidir."""
import threading

from .ayar import hata_yaz

GOREV = 'Misola'                                        # paket/AppxManifest.xml içindeki TaskId


def _sor(f, sure=2):
    """WinRT ekranın ipinde beklenmez, kilitlenebilir: ayrı ipte sorulur. Yanıt gelmezse None."""
    r = []

    def is_():
        try:
            r.append(f())
        except Exception:
            hata_yaz()
    t = threading.Thread(target=is_, daemon=True)
    t.start()
    t.join(sure)
    return r[0] if r else None


def acilista(ac=None):
    """Windows'la birlikte açılıyor mu? Kullanıcı Görev Yöneticisi'nden kapattıysa program açamaz, False döner. Windows yanıt vermezse None."""
    def f():
        from winrt.windows.applicationmodel import StartupTask, StartupTaskState as D
        t = StartupTask.get_async(GOREV).get()
        if ac:
            d = t.request_enable_async().get()
        else:
            if ac is not None:
                t.disable()
            d = t.state
        return d in (D.ENABLED, D.ENABLED_BY_POLICY)
    return _sor(f, 10)


def kendi_acildi():
    """Bizi kullanıcı değil Windows mu başlattı? Başlangıç görevi programa söz veremediği için '--arka' yerine buna bakılır."""
    def f():
        from winrt.windows.applicationmodel import AppInstance
        from winrt.windows.applicationmodel.activation import ActivationKind
        a = AppInstance.get_activated_event_args()
        return a is not None and a.kind == ActivationKind.STARTUP_TASK
    return bool(_sor(f))
