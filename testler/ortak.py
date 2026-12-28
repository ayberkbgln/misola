"""Denemeler geçici klasörde çalışır, kullanıcının notlarına dokunmaz."""
import atexit, os, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
GECICI = Path(tempfile.mkdtemp(prefix='misola-deneme-'))
atexit.register(shutil.rmtree, GECICI, ignore_errors=True)
os.environ['MISOLA_VERI'] = str(GECICI / 'veri')
