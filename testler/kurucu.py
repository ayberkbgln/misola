"""Küçük, çevrimdışı kurulum örneği. Her derleme DENEME'dir."""
import struct
from unittest.mock import patch
from paket import paketle


def derle(d, exe, paket=False):
    kaynak = (paketle.KOK / 'paket/Kurulum.cs').read_text('utf-8')
    if '#if DENEME' not in kaynak or 'MISOLA_DENEME' not in kaynak:
        raise RuntimeError('Deneme yolları yok')
    if not (d / 'misola.ico').exists():
        simge = struct.pack('<IiiHH6I', 40, 1, 2, 1, 32, 0, 4, 0, 0, 0, 0) + bytes(8)
        (d / 'misola.ico').write_bytes(struct.pack('<HHH4BHHII', 0, 1, 1, 1, 1, 0, 0, 1, 32, len(simge), 22) + simge)
        (d / 'yazi.txt').write_bytes(b'deneme')
    with patch.object(paketle, 'GECICI', d):
        paketle.derle(exe, deneme=True, paket=paket)


def ornek():
    adlar = ['motor/duy.py', 'anlam/konular.npz', 'ad-duyma/dinle.py', 'ad-duyma/ozellik.py',
             'faster_whisper/assets/silero_vad_v6.onnx', 'yazitipi/Geologica-OFL.txt', 'yazitipi/HankenGrotesk-OFL.txt',
             '_soundfile_data/libsndfile_x64.dll',
             'ad-duyma/misola.npz', 'yazitipi/Geologica.ttf', 'yazitipi/HankenGrotesk.ttf',
             'lisanslar/LICENSE', 'lisanslar/LISANSLAR.md', 'lisanslar/soundfile/LICENSE', 'lisanslar/modeller/MIT.txt',
             'lisanslar/pyside6-essentials/LGPL-3.0.txt', 'lisanslar/pyside6-essentials/GPL-3.0.txt', '_soundfile_data/COPYING']
    return {'Misola.exe': b'app', **{'_internal/' + a: b'x' for a in adlar}}
