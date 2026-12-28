import os, threading, time, unittest, uuid
from unittest.mock import Mock, patch
from ortak import GECICI
import numpy as np
from misola import cekirdek as C, ses as S
from misola.ayar import Ayar
from misola.defter import Defter


class SahteYazi:
    k = threading.RLock()
    metin = 'Süt al'
    def coz(s, ses, **kw): return dict(metin=s.metin, dil='tr')
    def duzelt(s, t, dil): return t
    def ad_var(s, ses): return True
    def emin(s, ses, r): return True, []


class T(unittest.TestCase):
    def setUp(s):
        y = GECICI / uuid.uuid4().hex
        s.a = Ayar(y / 'veri')
        s.a.koy(nota=False)
        s.d = Defter(y / 'notlar', s.a.veri, 'a')
        s.addCleanup(s.d.kapat)
        s.olay = []
        with patch.object(C, 'Yazi', return_value=SahteYazi()):
            s.c = C.Cekirdek(s.a, s.d, lambda t, **v: s.olay.append((t, v)))
        s.c.mik = True
        s.c.klasor.mkdir()
        s.p = np.ones(S.BLOK, 'f')
        a = patch.object(S, 'Algi', return_value=lambda p: float(p[0]))
        a.start()
        s.addCleanup(a.stop)
        s.addCleanup(lambda: s.c.kayit and s.c.kayit.kapat())

    def ham(s, uz='.pcm', n=20):
        y = s.c.klasor / (uuid.uuid4().hex[:20] + uz)
        y.write_bytes(np.full(n * S.BLOK, 28000, '<i2').tobytes())
        return y

    def hata(s):
        s.assertEqual([t for t, v in s.olay].count('hata'), 1)

    def basla(s):
        s.c._k_basla('tik', None)
        return s.c.kayit

    def test_disk(s):
        k = s.basla()
        with patch.object(k, '_yaz', side_effect=OSError()):
            for i in range(70):
                s.c._parca(s.p if i < 20 else s.p * 0)
        s.assertIsNone(s.c.kayit)
        s.hata()
        s.c._i_coz(k)
        s.assertEqual(s.d.not_(k.id)['metin'], 'Süt al')
        s.assertTrue((s.a.veri / 'ses' / f'{k.id}.opus').exists())

    def test_acilmazsa_sure(s):
        with patch('misola.cekirdek.open', side_effect=OSError()), patch.object(C, 'EN', .6):
            k = s.basla()
            for i in range(19): s.c._parca(s.p)
        s.assertIsNone(s.c.kayit)
        s.hata()
        s.assertEqual(k.yol.stat().st_size, 19 * S.BLOK * 2)

    def test_disk_sonradan_acilir(s):
        with patch('misola.cekirdek.open', side_effect=OSError()), patch('misola.cekirdek.yaz', side_effect=OSError()):
            k = s.basla()
            for i in range(20): s.c._parca(s.p)
            s.c._k_bitir()
            with patch.object(S, 'opus_yaz', side_effect=OSError()):
                s.c._i_coz(k)
        s.hata()
        s.c.kapat()
        s.assertEqual(k.yol.stat().st_size, 20 * S.BLOK * 2)

    def test_sakla_hatasi(s):
        y = s.ham('.sor')
        k = type('K', (), dict(id=y.stem, yol=y, an='2026-12-26T10:00:00+03:00', gur=[], kanit=[], son=None))()
        s.c.sorulan[k.id] = k, 'Süt al', s.p
        with patch.object(s.d, 'ekle', side_effect=OSError()):
            s.c._i_sakla(k.id, True)
        s.hata()
        s.assertTrue(y.with_suffix('.adli').exists())
        s.c._i_kurtar()
        s.assertEqual(s.d.not_(k.id)['metin'], 'Süt al')

    def test_sor(s):
        a, b, eski = [s.ham('.sor') for i in range(3)]
        os.utime(eski, (time.time() - 8 * 86400,) * 2)
        s.c._i_kurtar()
        s.assertFalse(eski.exists())
        s.assertCountEqual(s.olay, [('sor', dict(id=y.stem, metin='Süt al')) for y in (a, b)])
        s.c._i_sakla(a.stem, False)
        s.c._i_sakla(b.stem, True)
        s.assertFalse(a.exists() or b.exists())
        s.assertEqual(s.d.not_(b.stem)['metin'], 'Süt al')

    def test_eskit(s):
        a, b = s.ham('.opus'), s.ham('.opus')
        S.sesleri_eskit(a.parent, gun=0, mb=0, koru={a.stem})
        s.assertTrue(b.exists())                        # notu daha yazılıyor olabilir
        for y in (a, b):
            os.utime(y, (time.time() - 7200,) * 2)
        S.sesleri_eskit(a.parent, gun=0, mb=0, koru={a.stem})
        s.assertTrue(a.exists())
        s.assertFalse(b.exists())

    def test_ad(s):
        """Adla başlayan kayıt ancak ad onaylanınca açılır, yarıda kalırsa sorulmadan kurtarılır."""
        k = C.Kayit('ad', s.c.klasor, np.tile(s.p, 40), S.BLOK)
        s.assertEqual(k.yol.suffix, '.adli')
        k.ver(s.p)
        k.kapat()
        s.c._i_kurtar()
        s.assertEqual(s.d.not_(k.id)['metin'], 'Süt al')

    def test_ad_onaylanmadan_acilmaz(s):
        """Küçük model ne kadar emin olursa olsun şerit açılmaz; güçlü model o an ve adın sonu gelince sorulur."""
        for c, soru in (('emin', 2), ('supheli', 1)):
            s.olay.clear()
            s.c.dinliyor, s.c.kulak = True, Mock()
            s.c.kulak.ver.side_effect = [None] * 60 + [c] + [None] * 40
            for i in range(101): s.c._parca(s.p)
            s.assertIsNone(s.c.kayit)
            s.assertEqual(s.olay, [])
            s.assertEqual(s.c.bak.qsize(), soru)
            boy = [len(s.c.bak.get()[0]) // S.BLOK for _ in range(soru)]
            s.assertEqual(boy, [C.ONCE, C.ONCE + 10][-soru:])
            s.c._bosalt()

    def test_ad_onayi_gec_gelirse(s):
        """Yavaş bilgisayarda ilk soru dönmüş, ikincisi sürerken adın sesi halkadan düşmez."""
        s.c.dinliyor, s.c.kulak = True, Mock()
        s.c.kulak.ver.side_effect = [None] * 60 + ['emin'] + [None] * 400
        for i in range(80): s.c._parca(s.p)
        no = s.c.bak.get()[1]
        s.c._k_incelendi(no)
        for i in range(350): s.c._parca(s.p)
        s.assertGreaterEqual(len(s.c.halka), s.c.no - no + C.ONCE)
        s.c._k_incelendi(no)
        s.c._k_incelendi(no)
        s.c._parca(s.p)
        s.assertEqual(len(s.c.halka), int(6 * S.HIZ / S.BLOK))

    def test_eski_onay_kayit_baslatmaz(s):
        """Onay gelince kayıt başlar. Vazgeçilince ya da mikrofon yeniden bağlanınca, aynı söze sonradan gelen ikinci onay bir şey açmaz."""
        s.c.dinliyor, s.c.mik, s.c.kulak = True, True, Mock()
        s.c.kaynak = Mock()
        for olan in ('vazgec', 'uyku'):
            s.c.kulak.ver.side_effect = [None] * 60 + ['emin'] + [None] * 40
            for i in range(80): s.c._parca(s.p)
            no = s.c.bak.get()[1]
            if olan == 'vazgec':
                s.c._k_supheden(no)
                s.assertEqual(s.c.kayit.neden, 'ad')
                s.c._k_vazgec()
            else:
                s.c.gelen = time.monotonic() - 9
                s.c._bekci()
            for i in range(20): s.c._parca(s.p)
            s.c._k_supheden(no)
            s.assertIsNone(s.c.kayit, olan)

    def test_ad_onayi(s):
        """Onay ayrı iplikte: güçlü model hayır derse ya da hata verirse kayıt başlamaz, dinleme sürer."""
        s.c.dinliyor = True
        for cevap, acilir in ((False, 0), (RuntimeError(), 0), (True, 1)):
            s.c.yazi.ad_var = Mock(side_effect=[cevap])
            s.c.bak.put((s.p, 1))
            s.c.suphe.append(1)
            t = threading.Thread(target=s.c._adci, daemon=True)
            with patch.object(C.traceback, 'print_exc'):
                t.start()
                L = [s.c.q.get(timeout=3) for _ in range(1 + acilir)]
                s.c.dur.set()
                t.join(3)
                s.c.dur.clear()
            s.assertEqual(L, [('supheden', 1)] * acilir + [('incelendi', 1)])

    def test_mikrofon(s):
        m = s.c.kaynak
        m.akis, m.ver = Mock(), s.c.q.put
        s.c.dinliyor = True
        k = s.basla()
        for i in range(20): s.c._parca(s.p)
        with patch.object(m, 'ac', side_effect=OSError()):
            m._siradaki()
        s.c.q.put(('son',))
        s.c._dongu()
        s.assertFalse(s.c.mik)
        s.hata()
        s.assertIn(('coz', k), list(s.c.is_.queue))
        with patch.object(m, 'ac') as ac:
            s.c._mikrofon(True)
            ac.assert_called_once()

    def test_gec_ad(s):
        s.c.dinliyor = True
        s.c.kulak = Mock()
        s.c.kulak.ver.side_effect = ['supheli'] + [None] * 250
        for i in range(251): s.c._parca(s.p)
        s.c._k_supheden(1)
        s.assertEqual(s.c.kayit.tetik, S.BLOK)
        s.assertEqual(s.c.kayit.n, 251 * S.BLOK)

    def test_son_blok(s):
        y = s.ham(n=7)
        with patch.object(S, 'Algi', return_value=Mock(side_effect=[.5] + [.35] * 6)):
            s.c._i_kurtar()
        s.assertEqual(s.d.not_(y.stem)['metin'], 'Süt al')

    def test_opus(s):
        k = s.basla()
        for i in range(20): k.ver(s.p)
        s.c._k_bitir()
        with patch.object(S, 'opus_yaz', side_effect=OSError()):
            s.c._i_coz(k)
        s.hata()
        s.assertTrue(k.yol.exists())
        s.c._i_kurtar()
        s.assertFalse(k.yol.exists())
        s.assertTrue((s.a.veri / 'ses' / f'{k.id}.opus').exists())
        s.assertEqual(len(s.d.notlar()), 1)

    def test_hemen(s):
        y = s.ham()
        s.a.koy(ses_sakla='hemen')
        s.d.ekle('Süt al', kimlik=y.stem)
        with patch.object(S, 'opus_yaz') as yaz:
            s.c._i_kurtar()
            yaz.assert_not_called()
        s.assertFalse(y.exists())

    def test_bozuk(s):
        a, b = s.ham(), s.ham()
        with patch.object(s.c.yazi, 'coz', side_effect=[ValueError(), dict(metin='Süt al', dil='tr')]):
            s.c._i_kurtar()
        s.hata()
        s.assertEqual(a.exists() + b.exists(), 1)
        s.assertEqual(len(s.d.notlar()), 1)

    def test_kisa(s):
        s.c.yazi.metin = ''
        s.a.koy(ses_sakla='hemen')
        k = s.basla()
        for i in range(16): k.ver(s.p)
        s.c._k_bitir()
        s.c._i_coz(k)
        s.assertEqual(s.d.not_(k.id)['metin'], 'Anlayamadım, sesi dinle')
        s.assertTrue((s.a.veri / 'ses' / f'{k.id}.opus').exists())


if __name__ == '__main__': unittest.main()
