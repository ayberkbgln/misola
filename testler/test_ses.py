"""Dosya ve model seçimi. Aygıt açılmaz, ses çalınmaz."""
import sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ortak import GECICI
import numpy as np
from misola import ses, yazi


class Model(unittest.TestCase):
    def setUp(s):
        s.motor = Path(tempfile.mkdtemp(dir=GECICI))
        s.modeller = s.motor / 'modeller'
        s.kucuk = s.modeller / 'whisper-small'
        s.buyuk = s.modeller / 'whisper-turbo'
        s.buyuk.mkdir(parents=True)
        s.duy = SimpleNamespace(MODELLER=s.modeller, MODEL=s.buyuk, KUCUK=s.kucuk, Duy=Mock())

    def hazirla(s, gb=15, cekirdek=8):
        with patch.object(yazi, 'MOTOR', s.motor), patch.object(yazi, 'KURULU', True), \
                patch.object(yazi, 'bellek', return_value=gb), patch('os.cpu_count', return_value=cekirdek), \
                patch.object(sys, 'path', [str(s.motor), *sys.path]), patch.dict(sys.modules, duy=s.duy):
            yazi.Yazi({}).hazirla()
        return s.duy.KUCUK, s.duy.Duy.call_args.kwargs['cihaz']

    def test_guclu_ama_model_yok(s):
        s.assertEqual(s.hazirla(), (s.kucuk, 'cpu'))
        (s.buyuk / 'model.bin').touch()
        s.assertEqual(s.hazirla(), (s.buyuk, 'cpu'))
        (s.buyuk / 'model.bin').unlink()
        s.assertEqual(s.hazirla(), (s.kucuk, 'cpu'))

    def test_kart_sonradan_takildi(s):
        (s.buyuk / 'model.bin').touch()
        kutu = s.motor / 'nvidia/cublas/bin'
        kutu.mkdir(parents=True)
        (kutu / 'cublas64_12.dll').touch()
        s.assertEqual(s.hazirla(), (s.buyuk, 'cpu'))
        (kutu / 'cublasLt64_12.dll').touch()
        s.assertEqual(s.hazirla(), (s.buyuk, 'auto'))
        s.assertEqual(s.hazirla(gb=14), (s.kucuk, 'auto'))
        s.assertEqual(s.hazirla(cekirdek=7), (s.kucuk, 'auto'))
        (s.buyuk / 'model.bin').unlink()
        s.assertEqual(s.hazirla(), (s.kucuk, 'cpu'))


class Opus(unittest.TestCase):
    def setUp(s):
        s.yol = GECICI / (s._testMethodName + '.opus')
        s.x = (.35 * np.sin(2 * np.pi * 440 * np.arange(32183) / ses.HIZ)).astype('f')

    def denetle(s):
        x = ses.opus_oku(s.yol)
        s.assertEqual((x.ndim, x.dtype), (1, np.float32))
        s.assertLessEqual(abs(len(x) - len(s.x)), 48)
        s.assertGreater(np.corrcoef(x[500:30000], s.x[500:30000])[0, 1], .9)

    def test_yaz_oku(s):
        ses.opus_yaz(s.yol, s.x)
        s.assertTrue(s.yol.read_bytes().startswith(b'OggS'))
        s.assertIn(b'OpusHead', s.yol.read_bytes()[:100])
        s.denetle()

    def test_48_khz(s):
        import soundfile as sf
        sf.write(s.yol, s.x.repeat(3), 48000, format='OGG', subtype='OPUS')
        s.denetle()

    def test_eski_av(s):
        import av
        if not hasattr(av, 'AudioFrame'):
            s.skipTest('PyAV kurulu değil')
        with av.open(str(s.yol), 'w', format='ogg') as c:
            a = c.add_stream('libopus', rate=ses.HIZ, layout='mono', options={'application': 'voip'})
            a.bit_rate = 24000
            x = (s.x * 32767).astype('<i2')
            for i in range(0, len(x), ses.HIZ):
                f = av.AudioFrame.from_ndarray(x[i:i + ses.HIZ][None], format='s16', layout='mono')
                f.sample_rate, f.pts = ses.HIZ, i
                c.mux(a.encode(f))
            c.mux(a.encode(None))
        s.denetle()

    def test_bozuk(s):
        s.yol.write_bytes(b'bozuk')
        with s.assertRaises(ValueError):
            ses.opus_oku(s.yol)
        with s.assertRaises(FileNotFoundError):
            ses.opus_oku(s.yol.with_suffix('.yok'))

    def test_yarim_kalmaz(s):
        def kes(yol, *a, **k):
            yol.write_bytes(b'yarim')
            raise OSError('disk dolu')
        s.yol.write_bytes(b'eski')
        with patch('soundfile.write', kes), s.assertRaises(OSError):
            ses.opus_yaz(s.yol, s.x)
        s.assertEqual(s.yol.read_bytes(), b'eski')
        s.assertFalse(s.yol.with_suffix('.tmp').exists())


if __name__ == '__main__':
    unittest.main()
