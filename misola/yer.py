"""Değişmez eşitleme dosyaları."""
import os, re, secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple, Protocol

from .ayar import yaz

ALT = 'Misola Eşitleme'
CIHAZ = re.compile(r'[0-9a-z][0-9a-z-]{0,39}')
PAKET = re.compile(CIHAZ.pattern + r'/[0-9]{8}-[0-9a-f]{12}\.mis')
YANIT = re.compile(r'es-[0-9a-f]{16}\.json')


class Dosya(NamedTuple):
    kimlik: str
    ad: str
    boy: int
    an: str


class Yer(Protocol):
    def liste(s) -> list[Dosya]: ...
    def oku(s, d: Dosya, en: int) -> bytes: ...
    def yaz(s, ad: str, b: bytes) -> Dosya: ...
    def sil(s, d: Dosya) -> None: ...


class Giris(OSError): pass
class Dolu(OSError): pass
class YanitKayip(OSError): pass


class Bekle(OSError):
    def __init__(s, sn):
        super().__init__('Biraz sonra yeniden dene.')
        s.sn = sn


def _gecerli(ad):
    return ad == 'kasa.json' or PAKET.fullmatch(ad) or YANIT.fullmatch(ad)


class KlasorYeri:
    def __init__(s, klasor):
        s.klasor = Path(klasor)
        s.kok = s.klasor / ALT

    def _yol(s, ad):
        if not _gecerli(ad):
            raise ValueError('ad')
        y = s.kok / ad
        if y.is_symlink() or y.parent.resolve() != s.kok.resolve() / Path(ad).parent:
            raise OSError('Bağlantı izlenmez.')
        return y

    def _dosya(s, ad):
        st = s._yol(ad).stat()
        return Dosya(ad, ad, st.st_size, datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat())

    def liste(s):
        try:
            yollar = list(s.kok.iterdir())
        except FileNotFoundError:
            if s.klasor.is_dir():
                return []
            raise
        L = []
        for y in yollar:
            if _gecerli(y.name):
                L.append(s._dosya(y.name))
            elif CIHAZ.fullmatch(y.name) and y.is_dir() and not y.is_symlink():
                for f in y.iterdir():
                    ad = y.name + '/' + f.name
                    if PAKET.fullmatch(ad):
                        L.append(s._dosya(ad))
        return L

    def oku(s, d, en):
        with s._yol(d.kimlik).open('rb') as f:
            b = f.read(en + 1)
        if len(b) > en:
            raise ValueError('boy')
        return b

    def yaz(s, ad, b):
        y = s._yol(ad)
        g = y.with_name('.' + secrets.token_hex(12) + '.tmp')
        try:
            yaz(g, b)
            # Aynı anda kuran öteki cihazın kasasını ezme.
            if os.name != 'nt' and ad == 'kasa.json':
                try:
                    os.link(g, y)
                except FileExistsError:
                    raise
                except OSError:                         # her disk ikinci adı tanımaz
                    with y.open('xb') as f:
                        f.write(b)
            else:
                os.rename(g, y)
        finally:
            g.unlink(missing_ok=True)
        d = s._dosya(ad)
        if d.boy != len(b) or s.oku(d, len(b)) != b:
            raise OSError('Dosya doğrulanamadı.')
        return d

    def sil(s, d):
        s._yol(d.kimlik).unlink(missing_ok=True)
