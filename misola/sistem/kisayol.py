"""Hangi programda olursan ol çalışan tuş. Ayarda her bilgisayarda aynı yazılır: 'Ctrl+Alt+M'. Mac'te Ctrl Control, Alt Option, Win Command demektir."""
import ctypes
from PySide6.QtCore import QAbstractNativeEventFilter, Qt

from . import MAC

EKLER = ('Ctrl', 'Alt', 'Shift', 'Win')


class _Ortak(QAbstractNativeEventFilter):
    def __init__(s, basildi):
        super().__init__()
        s.basildi, s.var = basildi, False

    def koy(s, yazi):
        """Dönen: tuş alınabildi mi. Başka bir program kullanıyorsa False."""
        s.birak()
        *ek, tus = [q.strip() for q in yazi.split('+')]
        kod = s._kod(tus)
        s.var = kod is not None and bool(ek or tus[0] in 'Ff' and len(tus) > 1) and s._al(sum(s.EK.get(e.lower(), 0) for e in ek), kod)
        return s.var

    def birak(s):
        if s.var:
            s._birak()
            s.var = False

    def nativeEventFilter(s, tur, m):
        return False, 0


if MAC:
    from ctypes import c_int32, c_uint16, c_uint32, c_ulong, c_void_p
    from .mac import CATI
    C = ctypes.CDLL(CATI.format('Carbon'))
    F = {f'F{i + 1}': k for i, k in enumerate((122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111, 105, 107, 113, 106, 64, 79, 80, 90))}
    ISARET = dict(zip(EKLER, '⌃⌥⇧⌘'))

    class _KIM(ctypes.Structure):
        _fields_ = [('imza', c_uint32), ('no', c_uint32)]

    class _TUR(ctypes.Structure):
        _fields_ = [('sinif', c_uint32), ('tur', c_uint32)]

    _GELDI = ctypes.CFUNCTYPE(c_int32, c_void_p, c_void_p, c_void_p)
    C.GetApplicationEventTarget.restype = C.TISCopyCurrentASCIICapableKeyboardLayoutInputSource.restype = C.TISGetInputSourceProperty.restype = c_void_p
    C.TISGetInputSourceProperty.argtypes = [c_void_p, c_void_p]
    C.InstallEventHandler.argtypes = [c_void_p, _GELDI, c_ulong, c_void_p, c_void_p, c_void_p]
    C.RegisterEventHotKey.argtypes = [c_uint32, c_uint32, _KIM, c_void_p, c_uint32, c_void_p]
    C.UnregisterEventHotKey.argtypes = [c_void_p]
    C.UCKeyTranslate.argtypes = [c_void_p, c_uint16, c_uint16, c_uint32, c_uint32, c_uint32, c_void_p, c_ulong, c_void_p, c_void_p]
    C.CFDataGetBytePtr.restype, C.CFDataGetBytePtr.argtypes, C.CFRelease.argtypes = c_void_p, [c_void_p], [c_void_p]

    def _harfler():
        """Bu klavye düzeninde hangi tuş hangi harf: {'M': 46, ...}"""
        k = C.TISCopyCurrentASCIICapableKeyboardLayoutInputSource()
        try:
            d = C.TISGetInputSourceProperty(k, c_void_p.in_dll(C, 'kTISPropertyUnicodeKeyLayoutData'))
            duzen, o = C.CFDataGetBytePtr(d) if d else None, {}
            for i in range(128 if duzen else 0):
                olu, n, b = c_uint32(0), c_ulong(0), (c_uint16 * 4)()
                if C.UCKeyTranslate(duzen, i, 0, 0, C.LMGetKbdType(), 1, ctypes.byref(olu), 4, ctypes.byref(n), b) == 0 and n.value == 1:
                    o.setdefault(chr(b[0]).upper(), i)
            return o
        finally:
            C.CFRelease(k)

    class Kisayol(_Ortak):
        EK = dict(alt=0x800, ctrl=0x1000, shift=0x200, win=0x100)

        def __init__(s, basildi):
            super().__init__(basildi)
            s.no, s.isle = c_void_p(), _GELDI(s._geldi)      # `isle` saklanır, yoksa Python siler
            s.duyar = C.InstallEventHandler(C.GetApplicationEventTarget(), s.isle, 1, ctypes.byref(_TUR(0x6B657962, 5)), None, None) == 0      # 'keyb', kısayola basıldı

        def _geldi(s, *_):
            s.basildi()
            return 0

        def _kod(s, tus):
            return 49 if tus in ('Boşluk', 'Space') else F.get(tus) if len(tus) > 1 else _harfler().get(tus.upper())

        def _al(s, ek, kod):
            return s.duyar and C.RegisterEventHotKey(kod, ek, _KIM(0x4D534C41, 1), C.GetApplicationEventTarget(), 0, ctypes.byref(s.no)) == 0

        def _birak(s):
            C.UnregisterEventHotKey(s.no)

    def _tus(e):
        v = e.nativeVirtualKey()
        return 'Boşluk' if v == 49 else next((a for a, k in F.items() if k == v), None) or next((a for a, k in _harfler().items() if k == v and a.isascii() and a.isalnum()), '')

    # Qt, Mac'te Command'a Ctrl, Control'e Meta der
    QT = zip(EKLER, (Qt.KeyboardModifier.MetaModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.ControlModifier))

    def goster(yazi):
        """Ekranda görünen hâli: ⌃⌥M"""
        *ek, tus = yazi.split('+')
        return ''.join(ISARET.get(q, q) for q in ek) + tus
else:
    from ctypes import wintypes

    class Kisayol(_Ortak):
        TUS = {'Boşluk': 0x20, 'Space': 0x20, **{f'F{i}': 0x6F + i for i in range(1, 25)}}
        EK = dict(alt=1, ctrl=2, shift=4, win=8)

        def _kod(s, tus):
            return s.TUS.get(tus) or (ord(tus.upper()) if len(tus) == 1 and tus.isascii() and tus.isalnum() else None)

        def _al(s, ek, kod):
            return bool(ctypes.windll.user32.RegisterHotKey(None, 1, ek | 0x4000, kod))

        def _birak(s):
            ctypes.windll.user32.UnregisterHotKey(None, 1)

        def nativeEventFilter(s, tur, m):
            if tur == b'windows_generic_MSG':
                q = wintypes.MSG.from_address(int(m))
                if q.message == 0x312 and q.wParam == 1:
                    s.basildi()
                    return True, 0
            return False, 0

    def _tus(e):
        v = e.nativeVirtualKey()
        return 'Boşluk' if v == 0x20 else f'F{v - 0x6F}' if 0x70 <= v <= 0x87 else chr(v) if 0x30 <= v <= 0x5A else ''

    QT = zip(EKLER, (Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.AltModifier, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.MetaModifier))

    def goster(yazi):
        return yazi

QT = tuple(QT)


def basilan(e):
    """Basılan tuşların ayardaki yazılışı. Kısayol olamayacaksa boş."""
    ek, tus = [a for a, b in QT if e.modifiers() & b], _tus(e)
    return '+'.join([*ek, tus]) if tus and (ek or tus[0] == 'F' and len(tus) > 1) else ''
