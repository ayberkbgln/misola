"""Çekirdeğin model gerektirmeyen kuralları: yarıda kalan kayıtlar."""
import unittest, uuid
from ortak import GECICI
import numpy as np
from misola import cekirdek as C, ses as S
from misola.ayar import Ayar
from misola.defter import Defter
from misola.yazi import Yazi, ad_at, ad_kes, dongu
class SahteYazi:
    d = None
    def __init__(s, *a, **k): s.metin = 'Boru al'
    def coz(s, ses, ara=False, adli=False): return dict(metin=s.metin, dil='tr')
    def duzelt(s, t, dil): return t
    k = __import__("threading").RLock()
    def emin(s, ses, r): return True, []
class T(unittest.TestCase):
    def setUp(s):
        y = GECICI / uuid.uuid4().hex[:8]; s.a = Ayar(y / 'veri'); s.a.koy(notlar=str(y / 'notlar')); s.d = Defter(s.a['notlar'], s.a.veri, 'a'); C.Yazi, asil = SahteYazi, C.Yazi; s.olay = []; s.c = C.Cekirdek(s.a, s.d, lambda t, **v: s.olay.append(t), kaynak=object()); C.Yazi = asil
        s.k = s.a.veri / 'kayit'; s.k.mkdir(parents=True); s.ses = (np.sin(np.arange(32000) / 9) * 9000).astype('<i2'); s.i = uuid.uuid4().hex[:20]; (s.k / f'{s.i}.pcm').write_bytes(s.ses.tobytes()); s.o = s.a.veri / 'ses' / f'{s.i}.opus'
    def test_izin_beklerken_vazgecme(s):
        istek = []
        class Kaynak:
            def vazgec(a, evet=True): istek.append(evet)
            def ac(a, ver): raise C.S.Vazgecildi('Vazgeçildi')
        s.c.kaynak = Kaynak()
        s.c.kayda_basla()
        s.c.vazgec()
        s.assertEqual(istek, [False, True])             # yeni istek eski vazgeçmeyi siler
        s.assertFalse(s.c._mikrofon(True))
        s.assertNotIn('hata', s.olay)                   # vazgeçen kullanıcıya izin hatası gösterilmez

    def test_not_var_ses_yok(s):
        s.d.ekle('Yazıya çeviremedim, sesi dinle', kimlik=s.i); s.c._i_kurtar(); s.assertTrue(s.o.exists()); s.assertGreater(len(S.opus_oku(s.o)), 30000); s.assertEqual(list(s.k.iterdir()), [])
    def test_ses_yazilamazsa_ham_ses_kalir(s):
        s.a.koy(ses_sakla='hemen'); k = type('K', (), dict(id=s.i, yol=s.k / f'{s.i}.pcm', an='2026-12-26T10:00:00+03:00', gur=[]))(); asil = S.opus_yaz
        def patla(*a): raise OSError('disk dolu')
        S.opus_yaz = patla; import io, contextlib
        with contextlib.redirect_stderr(io.StringIO()): s.c._kaydet(k, '', s.ses / 32768)
        S.opus_yaz = asil; s.assertTrue(k.yol.exists()); s.assertEqual(len(s.d.notlar()), 1); s.c._i_kurtar(); s.assertTrue(s.o.exists()); s.assertFalse(k.yol.exists()); s.assertEqual(len(s.d.notlar()), 1)
    def test_hemen_sil(s):
        s.a.koy(ses_sakla='hemen'); k = type('K', (), dict(id=s.i, yol=s.k / f'{s.i}.pcm', an='2026-12-26T10:00:00+03:00', gur=[]))(); s.c._kaydet(k, 'Boru al', s.ses / 32768); s.assertFalse(s.o.exists()); s.assertFalse(k.yol.exists()); s.assertEqual(s.d.not_(s.i)['metin'], 'Boru al')
    def test_dugmeyle_baslayan_notta_ad(s):
        for a, b in (('Misola arabaya yağ alacağım', 'Arabaya yağ alacağım'), ('Mi sola, süt al', 'Süt al'), ('Misola', ''), ('Misola’ya özellik ekle', 'Misola’ya özellik ekle'), ('Misolaya özellik ekle', 'Misolaya özellik ekle'), ('Misal toplantı erken başlasın', 'Misal toplantı erken başlasın'), ('Misina al', 'Misina al'), ('Bahçeye ekle, Misola süt al', 'Bahçeye ekle, Misola süt al')): s.assertEqual(ad_at(a), b)
        k = type('K', (), dict(parca=[], tetik=None, dil='tr'))(); s.assertEqual(s.c._topla(k, 'Misola, süt al'), 'Süt al')
    def test_ad_nota_karismaz(s):
        """1 konuşma, 0 sessizlik, her sayı 32 ms. Ad 45. parçada yakalanır."""
        class Algi:
            def __call__(s, p): return float(p[0])
        def kayit(L, tetik=45, once=45):
            asil, S.Algi = S.Algi, Algi
            try:
                b = lambda q: np.full(S.BLOK, q, np.float32); k = C.Kayit('ad', s.k, np.concatenate([b(q) for q in L[:once]]), tetik * S.BLOK); [k.ver(b(q)) for q in L[once:]]
            finally: S.Algi = asil
            k.kapat(); return k
        ad = [0] * 32 + [1] * 18                                                        # adın sesi yakalandıktan 5 parça sonra biter
        k = kayit(ad + [0] * 60 + [1] * 30 + [0] * 5); s.assertTrue(50 < k.ilk() / S.BLOK < 110); s.assertGreater(k.ilk(), k.ad_son); s.assertEqual((k.bas_ses, k.son_ses), (110 * S.BLOK, 140 * S.BLOK)); s.assertFalse(k.adli)
        k = kayit(ad + [0] * 40); s.assertIsNone(k.son_ses); s.assertEqual(k.sozlu, 0)                 # yalnız ad: kayıt kapanmaz, sözü bekler
        k = kayit(ad + [1] * 30); s.assertEqual(k.ilk(), 0); s.assertTrue(k.adli); s.assertGreater(k.sozlu, C.AZ)      # durmadan söyledi: ad yazıdan kesilir
        k = kayit(ad + [0] * 4 + [1] * 30); s.assertTrue(k.adli)                                        # çok kısa ara: söz kesilmesin diye yazıdan kesilir
        k = kayit([1] * 20 + [0] * 12 + [1] * 18 + [0] * 20 + [1] * 9, once=79); s.assertEqual(k.bas_ses, 70 * S.BLOK)     # addan önceki konuşma sayılmaz, söz karar verilirken söylenmiş
    def test_ad_yazidan_kesilir(s):
        for a, b in (('Misola, süt al', 'Süt al'), ('Misala Arabanın egzozunu değiştireceğim', 'Arabanın egzozunu değiştireceğim'), ('Mesela arabaya ayna al', 'Arabaya ayna al'), ('Mi sola, mola verelim', 'Mola verelim'), ('Misola, sola dön', 'Sola dön'),
                     ('Misola, misal olarak bunu al', 'Misal olarak bunu al'), ('Misola Misola süt al', 'Süt al'), ('Toplantıdan sonra mola verelim', 'Toplantıdan sonra mola verelim'), ('tamam. Misola, çay al', 'Çay al'), ('Misola', '')): s.assertEqual(ad_kes(a), b)
    def test_ipucu_tekrara_sokarsa(s):
        for a, b in (('Misola, kapıyı kilitle. Misola, kapıyı kilitle.', True), ('Süt al süt al süt al süt al süt al süt al', True), ('Misola Misola süt al', False), ('Misola, süt al, mola verince ekmek al', False), ('Süt al', False)): s.assertEqual(dongu(a), b, a)
        iste = []
        class Model:
            def coz(m, ses, dil, sozluk, onceki='', hizli=False): iste.append(onceki); return dict(metin='Misola, kapıyı kilitle. Misola, kapıyı kilitle. Misola, kapı' if onceki else 'Misola kapıyı kilitle')
        y = Yazi(s.a); y.d = Model(); s.assertEqual(y.coz(np.zeros(9, 'f'), adli=True)['metin'], 'Misola kapıyı kilitle'); s.assertEqual(len(iste), 2); y.coz(np.zeros(9, 'f')); s.assertEqual(len(iste), 3)
    def test_uydurma_yalniz_tam_cumle(s):
        y = Yazi(s.a)
        for t in ('Altyazı M.K.', 'İzlediğiniz için teşekkür ederim.', 'Bir sonraki videoda görüşmek üzere.', 'Abone olmayı, yorum yapmayı ve beğenmeyi unutmayın.', 'Thanks for watching!', 'Subtitles by the Amara.org community', 'Untertitel im Auftrag des ZDF für funk, 2017', "Vielen Dank für's Zuschauen", "Sous-titrage ST' 501", 'Gracias por ver el video'): s.assertEqual(y.duzelt(t), '', t)
        for t in ('Abone olmayı unutma', 'Altyazı dosyasını düzelt', 'Çeviri bürosunu ara', 'İzlediğiniz için teşekkürler yazısını sona ekle', 'Subtitles by Friday', 'Vielen Dank für die Blumen schreiben', 'Sous-titres à corriger', 'Please subscribe to the newsletter'): s.assertEqual(y.duzelt(t), t)
if __name__ == '__main__': unittest.main()
