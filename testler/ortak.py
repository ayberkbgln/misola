"""Denemeler geçici klasörde çalışır, kullanıcının notlarına dokunmaz."""
import atexit, contextlib, os, shutil, stat, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
GECICI = Path(tempfile.mkdtemp(prefix='misola-deneme-'))
atexit.register(shutil.rmtree, GECICI, ignore_errors=True)
os.environ['MISOLA_VERI'] = str(GECICI / 'veri')
if sys.platform == 'darwin':                            # denemeler kullanıcının Anahtarlık'ına yazmaz
    from misola.sistem import mac
    mac._anahtarlik = lambda **_: bytes(range(32))


@contextlib.contextmanager
def kilitli(y):
    """Taşınamayan dosya: Windows'ta başka programda açık, Mac'te Finder'da "Kilitli" işaretli."""
    if sys.platform == 'win32':
        with open(y, 'rb'):
            yield
    else:
        os.chflags(y, stat.UF_IMMUTABLE)
        try:
            yield
        finally:
            os.chflags(y, 0)
