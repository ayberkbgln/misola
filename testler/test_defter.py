import json, os, shutil, time, unittest
from ortak import GECICI
from misola.defter import KUTU, Defter, Degismis, kat, temiz_ad
import uuid

class T(unittest.TestCase):
    def setUp(s):
        s.y = GECICI / uuid.uuid4().hex[:8]; s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a')
    def tearDown(s): s.d.kapat()
    def dosyalar(s): return sorted(p.relative_to(s.d.kok).as_posix() for p in s.d.kok.rglob('*.md'))
    def oku(s, i): return (s.d.kok / s.d.not_(i)['yol']).read_text('utf-8')

    def test_ekle_dosya(s):
        i = s.d.ekle('Damlama borusunu 16’lık alayım', 'Bahçe', tarih='2026-12-26T14:32:00+03:00')
        s.assertEqual(s.dosyalar(), ['Bahçe/2026-12-26 14.32 Damlama borusunu 16’lık alayım.md'])
        s.assertEqual(s.oku(i), f'---\nmisola: {i}\ntarih: 2026-12-26T14:32:00+03:00\n---\n\nDamlama borusunu 16’lık alayım\n')
        s.assertEqual(s.d.tara(), 0)
    def test_konu_birligi(s):
        s.d.ekle('a', 'Bahçe'); s.d.ekle('b', 'bahçe '); s.assertEqual([k['ad'] for k in s.d.konular()], ['Bahçe'])
    def test_ad_tehlikeleri(s):
        s.assertEqual(temiz_ad('con'), 'con_'); s.assertEqual(temiz_ad('..\\..\\x/y'), 'x y'); s.assertEqual(temiz_ad('a:b?'), 'a b')
        i = s.d.ekle('../../kaç *kalın* [[x]] ' + 'uzun ' * 60, '..'); s.assertTrue((s.d.kok / s.d.not_(i)['yol']).resolve().is_relative_to(s.d.kok.resolve())); s.assertEqual(s.d.not_(i)['konu'], KUTU)
    def test_ayni_ad(s):
        for _ in range(3): s.d.ekle('aynı', 'X', tarih='2026-12-26T14:32:00+03:00')
        s.assertEqual(len(s.dosyalar()), 3)
    def test_duzenle_geri(s):
        i = s.d.ekle('ilk', 'X'); no = s.d.duzenle(i, 'ikinci'); s.assertIn('ikinci', s.oku(i)); s.assertEqual(s.d.geri_al(no), 'metin'); s.assertIn('ilk', s.oku(i)); s.assertIsNone(s.d.geri_al())
    def test_tasi_geri_neden(s):
        i = s.d.ekle('boru', 'Bahçe', neden={'k': 1}); no = s.d.tasi(i, 'Ev'); s.assertTrue(s.dosyalar()[0].startswith('Ev/')); s.assertFalse((s.d.kok / 'Bahçe').exists()); s.d.geri_al(no); s.assertTrue(s.dosyalar()[0].startswith('Bahçe/')); s.assertEqual(s.d.not_(i)['neden'], {'k': 1})
    def test_acan_notla_geri(s):
        """Konuyu açan not ve yanına gelenler tek işlemdir; geri alınca hepsi kutuya döner, konu kapanır."""
        b, c = s.d.ekle('b'), s.d.ekle('c'); i = s.d.ekle('a', 'Araba'); no = s.d.tasi([b], 'Araba', secilen=[i], acan=i); s.assertEqual([e[0] for e in s.d.islem(no)['eski']], [i, b])
        s.assertEqual(s.d.geri_al(), 'yer'); s.assertEqual({s.d.not_(x)['konu'] for x in (i, b, c)}, {KUTU}); s.assertFalse(s.d.konu_var('Araba')); s.assertIsNone(s.d.geri_al())
        i = s.d.ekle('tek', 'Ev'); s.d.tasi([], 'Ev', secilen=[i], acan=i); s.assertEqual(s.d.geri_al(), 'yer'); s.assertEqual(s.d.not_(i)['konu'], KUTU)
    def test_kilitli_dosya_tasinmaz(s):
        """Dosya başka programda açıkken taşıma olmaz: not olduğu yerde, tek dosya olarak kalır."""
        i = s.d.ekle('kilitli', 'X'); y = s.d.kok / s.d.not_(i)['yol']
        with open(y, 'rb'): s.assertRaises(OSError, s.d.tasi, i, 'Ev')
        s.assertEqual(s.d.not_(i)['konu'], 'X'); s.assertEqual(len(s.dosyalar()), 1); s.assertTrue(s.dosyalar()[0].startswith('X/')); s.assertFalse((s.d.kok / 'Ev').exists()); s.assertIsNone(s.d.geri_al()); s.d.tasi(i, 'Ev'); s.assertEqual(s.d.not_(i)['konu'], 'Ev')
    def test_yaninda_giden_kilitliyse(s):
        """Konuyu açan notun yanına gelenlerden birinin dosyası açıksa yalnız o kutuda kalır, ötekiler tek işlemle geri alınır."""
        b, c = s.d.ekle('b'), s.d.ekle('c'); i = s.d.ekle('a', 'Araba')
        with open(s.d.kok / s.d.not_(b)['yol'], 'rb'): s.d.tasi([b, c], 'Araba', secilen=[i], acan=i)
        s.assertEqual([s.d.not_(x)['konu'] for x in (i, b, c)], ['Araba', KUTU, 'Araba']); s.assertEqual(len(s.dosyalar()), 3); s.assertEqual(s.d.tara(), 0); s.d.geri_al(); s.assertEqual({s.d.not_(x)['konu'] for x in (i, b, c)}, {KUTU}); s.assertEqual(len(s.dosyalar()), 3)
    def test_yarim_kalmaz(s):
        """Birkaç nottan birinin dosyası açıksa hiçbiri kımıldamaz; dosya kapanınca aynı işlem baştan yapılır, not çoğalmaz."""
        L = [s.d.ekle(m) for m in 'abc']; yer = lambda: [s.d.not_(x)['konu'] for x in L]; yol = lambda i: s.d.kok / s.d.not_(i)['yol']
        with open(yol(L[2]), 'rb'): s.assertRaises(OSError, s.d.tasi, L, 'Ev'); s.assertRaises(OSError, s.d.sil, L)
        s.assertEqual(yer(), [KUTU] * 3); s.assertEqual(sum(x.startswith('Ev/') for x in s.dosyalar()), 0); s.d.tasi(L, 'Ev'); s.assertEqual(len(s.dosyalar()), 3)
        with open(yol(L[2]), 'rb'): s.assertRaises(OSError, s.d.geri_al)
        s.assertEqual(yer(), ['Ev'] * 3); s.assertEqual(sum(x.startswith('Ev/') for x in s.dosyalar()), 3); s.assertEqual(s.d.geri_al(), 'yer'); s.assertEqual(yer(), [KUTU] * 3); s.assertEqual(len(s.dosyalar()), 3); s.assertEqual(s.d.tara(), 0)
    def test_harf_degisince_geri(s):
        i = s.d.ekle('a'); s.d.tasi(i, 'Araba'); s.d.adlandir('Araba', 'ARABA'); s.assertEqual(s.d.geri_al(), 'yer'); s.assertEqual(s.d.not_(i)['konu'], KUTU)
    def test_sil_geri(s):
        i = s.d.ekle('boru', 'Bahçe'); no = s.d.sil(i); s.assertEqual(s.dosyalar(), []); s.assertEqual(s.d.notlar(), []); s.assertTrue((s.d.veri / 'cop' / f'{i}.md').exists()); s.d.geri_al(no); s.assertEqual(len(s.dosyalar()), 1); s.assertEqual(s.d.notlar()[0]['metin'], 'boru')
    def test_birlestir_geri(s):
        a = [s.d.ekle(f'n{i}', 'Bahçe') for i in range(3)]; s.d.ekle('z', 'Yeni ev'); renk = s.d.renk('Bahçe'); no = s.d.birlestir('Bahçe', 'Yeni ev')
        s.assertEqual([(k['ad'], k['sayi']) for k in s.d.konular()], [('Yeni ev', 4)]); s.d.geri_al(no); s.assertEqual({k['ad']: k['sayi'] for k in s.d.konular()}, {'Bahçe': 3, 'Yeni ev': 1}); s.assertEqual(s.d.renk('Bahçe'), renk)
    def test_adlandir(s):
        i = s.d.ekle('a', 'bahçe'); s.d.adlandir('bahçe', 'Bahçe'); s.assertEqual(os.listdir(s.d.kok), ['Bahçe']); s.assertEqual(s.d.tara(), 0); s.d.adlandir('Bahçe', 'Teras'); s.assertEqual(s.d.not_(i)['konu'], 'Teras'); s.assertEqual(os.listdir(s.d.kok), ['Teras'])
        s.d.ekle('b', 'Ev'); s.assertRaises(ValueError, s.d.adlandir, 'Ev', 'teras'); s.assertRaises(ValueError, s.d.adlandir, 'Ev', KUTU)
        no = s.d.adlandir('Ev', 'Yuva'); s.assertEqual(s.d.islem(no)['yeni'], 'Yuva'); s.d.geri_al(no); s.d.adlandir('Ev', 'yuva'); s.assertEqual(sorted(k['ad'] for k in s.d.konular()), ['Teras', 'yuva'])      # geri alınan ad yeniden verilebilir
    def test_obsidian_duzenleme(s):
        i = s.d.ekle('ilk hâli', 'X'); y = s.d.kok / s.d.not_(i)['yol']; y.write_text(y.read_text('utf-8').replace('ilk hâli', 'Obsidian yazdı\r\n\r\niki satır').replace('---\n\n', 'etiket: [ev]\n---\n\n', 1), 'utf-8', newline='')
        s.assertEqual(s.d.tara(), 1); s.assertEqual(s.d.not_(i)['metin'], 'Obsidian yazdı\n\niki satır'); s.d.duzenle(i, 'geri geldi'); s.assertIn('etiket: [ev]', s.oku(i)); s.assertEqual(s.oku(i).count('misola:'), 1)
    def test_yazarken_dis_degisiklik(s):
        i = s.d.ekle('ilk', 'X'); y = s.d.kok / s.d.not_(i)['yol']; y.write_text(y.read_text('utf-8').replace('ilk', 'dışarıda'), 'utf-8')
        s.assertRaises(Degismis, s.d.duzenle, i, 'ekrandaki', 'ilk'); s.assertEqual(s.d.not_(i)['metin'], 'dışarıda'); s.assertIn('dışarıda', s.oku(i))
    def test_obsidian_tasima_ad(s):
        i = s.d.ekle('boru', 'X'); y = s.d.kok / s.d.not_(i)['yol']; (s.d.kok / 'Yeni konu').mkdir(); y.rename(s.d.kok / 'Yeni konu' / 'başka ad.md'); s.assertEqual(s.d.tara(), 1)
        n = s.d.not_(i); s.assertEqual((n['konu'], n['yol'], len(s.d.notlar())), ('Yeni konu', 'Yeni konu/başka ad.md', 1)); s.assertEqual(s.d.tara(0), 0)
    def test_obsidian_silme(s):
        for k in range(3): s.d.ekle(f'n{k}', 'X')
        i = s.d.ekle('silinecek', 'X'); (s.d.kok / s.d.not_(i)['yol']).unlink(); s.assertEqual(s.d.tara(60), 0); s.assertEqual(len(s.d.notlar()), 4); s.assertEqual(s.d.tara(0), 1); s.assertEqual(len(s.d.notlar()), 3); s.assertIn('silinecek', (s.d.veri / 'cop' / f'{i}.md').read_text('utf-8')); s.assertEqual(s.d.geri_al(), 'sil'); s.assertIn('silinecek', s.oku(i))
    def test_toplu_kayip(s):
        idler = [s.d.ekle(f'n{k}', 'X') for k in range(12)]; shutil.rmtree(s.d.kok / 'X'); s.d.tara(0); s.assertEqual(len(s.d.notlar()), 12); s.assertEqual(len(s.d.kayip), 12); s.d.kayip_karar(True); s.assertEqual(len(s.dosyalar()), 12); s.assertEqual(s.d.tara(0), 0)
        shutil.rmtree(s.d.kok); s.assertEqual(s.d.tara(0), 0); s.assertEqual(len(s.d.notlar()), 12); s.d.kok.mkdir(); s.d.tara(0); s.d.kayip_karar(False); s.assertEqual(s.d.notlar(), []); s.assertEqual(len(list((s.d.veri / 'cop').glob('*.md'))), 12)
    def test_bosaltma(s):
        i = s.d.ekle('önemli', 'X'); y = s.d.kok / s.d.not_(i)['yol']; y.write_text('', 'utf-8'); s.d.tara(0); s.assertEqual(s.d.not_(i)['metin'], 'önemli')
    def test_kullanici_dosyasi(s):
        (s.d.kok / 'Proje').mkdir(); y = s.d.kok / 'Proje' / 'plan.md'; y.write_text('# Plan\nBenim yazım', 'utf-8'); s.assertEqual(s.d.tara(), 1); n = s.d.notlar()[0]; s.assertTrue(n['dis']); s.assertEqual(n['konu'], 'Proje')
        s.assertRaises(PermissionError, s.d.duzenle, n['id'], 'x'); s.d.tasi(n['id'], 'Ev'); s.d.sil(n['id']); s.d.birlestir('Proje', 'Ev'); s.assertEqual(y.read_text('utf-8'), '# Plan\nBenim yazım'); s.assertIsNone(s.d.db.execute('select 1 from sira').fetchone()); y.unlink(); s.d.tara(0); s.assertEqual(s.d.notlar(), [])
    def test_kopya_dosya(s):
        i = s.d.ekle('asıl', 'X'); y = s.d.kok / s.d.not_(i)['yol']; shutil.copy(y, y.with_name('kopya.md')); s.d.tara(); s.assertEqual(sorted(n['dis'] for n in s.d.notlar()), [False, True]); s.assertEqual(s.d.not_(i)['yol'], y.relative_to(s.d.kok).as_posix())
    def test_dizin_yeniden(s):
        i = s.d.ekle('kalıcı not', 'Bahçe'); s.d.ekle('öbürü', 'Ev'); s.d.kapat(); shutil.rmtree(s.y / 'veri'); s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a'); s.assertEqual(s.d.tara(), 2); s.assertEqual(s.d.not_(i)['metin'], 'kalıcı not'); s.assertFalse(s.d.not_(i)['dis']); s.assertEqual(len(s.dosyalar()), 2)
    def test_klasor_degisti(s):
        s.d.ekle('taşınan', 'Bahçe'); s.d.kapat(); s.d = Defter(s.y / 'yeni yer', s.y / 'veri', 'a'); s.assertEqual(len(s.dosyalar()), 1); s.assertEqual(s.d.tara(0), 0); s.assertEqual(len(list((s.y / 'notlar').rglob('*.md'))), 1)
    def test_yarida_kesilme(s):
        i = s.d.ekle('eski', 'X'); asil = s.d._dosyaya
        def patla(q): asil(q); raise OSError('disk')
        s.d._dosyaya = patla; s.assertRaises(OSError, s.d.duzenle, i, 'yeni yazı'); s.assertRaises(OSError, s.d.ekle, 'yarım kalan', 'X'); s.d._dosyaya = asil
        s.d.tara(0); s.assertEqual(sorted(n['metin'] for n in s.d.notlar()), ['yarım kalan', 'yeni yazı'])
    def test_ara(s):
        s.d.ekle('Salonun boyası kırık beyaz olsun', 'Yeni ev'); s.d.ekle('İstasyon sahnesi', 'Kısa film'); s.assertEqual([n['konu'] for n in s.d.notlar(ara='KIRIK bey')], ['Yeni ev']); s.assertEqual([n['konu'] for n in s.d.notlar(ara='istas')], ['Kısa film']); s.assertEqual(s.d.notlar(ara='" OR *'), []); s.assertEqual(kat('ŞIK İĞDE'), 'sik igde')
    def test_silinen_dosya_geri_konursa(s):
        i = s.d.ekle('x', 'X'); y = s.d.kok / s.d.not_(i)['yol']; ic = y.read_text('utf-8'); s.d.sil(i); (s.d.kok / 'X').mkdir(exist_ok=True); y.write_text(ic, 'utf-8'); s.d.tara(); s.assertEqual([n['metin'] for n in s.d.notlar()], ['x'])

    # ---- incelemede bulunan açıklar
    def test_yerine_baska_dosya(s):
        i = s.d.ekle('Damlama borusunu al', 'Bahçe'); y = s.d.kok / s.d.not_(i)['yol']; ozel = 'Kimseye göstermeyeceğim bambaşka bir yazı'; y.write_text(ozel, 'utf-8'); s.d.tara(0); s.d.tara(0)
        s.assertEqual(s.d.not_(i)['metin'], 'Damlama borusunu al'); s.assertNotEqual(s.d.not_(i)['yol'], y.relative_to(s.d.kok).as_posix()); s.d.tasi(i, 'Ev'); s.d.sil(i); s.assertEqual(y.read_text('utf-8'), ozel); s.assertEqual([(n['metin'], n['dis']) for n in s.d.notlar()], [(ozel, True)]); s.assertNotIn(ozel, str([s.d.durum(r['id']) for r in s.d.db.execute('select id from sira').fetchall()]))
        i = s.d.ekle('Kısa film için yer bak', 'Film'); y = s.d.kok / s.d.not_(i)['yol']; y.write_text(ozel, 'utf-8'); s.d.sil(i); s.assertEqual(y.read_text('utf-8'), ozel)
    def test_ust_bilgi_silinirse_ayni_not(s):
        i = s.d.ekle('Damlama borusunu al', 'Bahçe'); y = s.d.kok / s.d.not_(i)['yol']; y.write_bytes('Damlama borusunu al\r\nve köşeleri'.encode()); s.d.tara(0); s.assertEqual([(n['id'], n['metin']) for n in s.d.notlar()], [(i, 'Damlama borusunu al\nve köşeleri')]); s.d.duzenle(i, 'yeni'); s.assertIn(f'misola: {i}', s.oku(i))
    def test_geri_al_sonrakini_ezmez(s):
        i = s.d.ekle('A', 'X'); no = s.d.duzenle(i, 'B'); y = s.d.kok / s.d.not_(i)['yol']; y.write_text(y.read_text('utf-8').replace('B', 'C'), 'utf-8'); s.assertEqual(s.d.geri_al(no), 'degismis'); s.assertEqual(s.d.not_(i)['metin'], 'C'); s.assertIn('C', s.oku(i)); s.assertEqual(s.d.geri_al(), 'metin'); s.assertEqual(s.d.not_(i)['metin'], 'B')
    def test_kayip_yari_donerse(s):
        L = [s.d.ekle(f'not {k}', 'X') for k in range(12)]; Y = {i: s.d.kok / s.d.not_(i)['yol'] for i in L}; ic = {i: y.read_bytes() for i, y in Y.items()}
        for y in Y.values(): y.unlink()
        s.d.tara(0); s.assertEqual(len(s.d.kayip), 12); Y[L[0]].parent.mkdir(exist_ok=True)
        for i in L[:9]: Y[i].write_bytes(ic[i])
        s.d.tara(0); s.d.tara(0); s.assertEqual(sorted(s.d.kayip), sorted(L[9:])); s.assertEqual(len(s.d.notlar()), 12); s.d.kapat(); s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a'); s.d.tara(0); s.d.tara(0); s.assertEqual(len(s.d.notlar()), 12); s.d.kayip_karar(True); s.assertEqual(len(s.dosyalar()), 12); s.d.tara(0); s.assertEqual(s.d.kayip, []); Y[L[0]].unlink(); s.d.tara(0); s.assertEqual(len(s.d.notlar()), 11)
    def test_tam_arada_degisirse(s):
        for an in ('oku', 'yaz'):
            for is_ in (lambda i: s.d.duzenle(i, 'ekrandaki'), lambda i: s.d.tasi(i, 'Y')):
                i = s.d.ekle('ilk hâli', 'X'); y = s.d.kok / s.d.not_(i)['yol']; asil = {'oku': s.d._tazele, 'yaz': s.d._govde}[an]; bir = [1]
                def araya(*a):
                    r = asil(*a)
                    if bir: bir.pop(); y.write_text(y.read_text('utf-8').replace('ilk hâli', f'araya giren {an}'), 'utf-8')
                    return r
                setattr(s.d, {'oku': '_tazele', 'yaz': '_govde'}[an], araya); is_(i); delattr(s.d, {'oku': '_tazele', 'yaz': '_govde'}[an]); M = [n['metin'] for n in s.d.notlar()]; s.assertIn(f'araya giren {an}', M); s.assertEqual(len(M), 2); s.d.tara(0); s.assertEqual(len(s.d.notlar()), 2); s.assertEqual([y for y in s.d.kok.rglob('.*')], []); s.d.sil([n['id'] for n in s.d.notlar()])
    def test_eski_klasore_donus(s):
        i = s.d.ekle('bir', 'X'); j = s.d.ekle('orada değişecek', 'X'); eski = s.d.kok; yj = eski / s.d.not_(j)['yol']; s.d.kapat(); s.d = Defter(s.y / 'yeni', s.y / 'veri', 'a'); s.d.duzenle(i, 'iki'); yj.write_text(yj.read_text('utf-8').replace('orada değişecek', 'orada değişti'), 'utf-8'); s.d.kapat(); s.d = Defter(eski, s.y / 'veri', 'a'); s.d.tara(0)
        s.assertEqual(sorted((n['metin'], n['dis']) for n in s.d.notlar()), [('iki', False), ('orada değişecek', False), ('orada değişti', False)]); s.assertEqual(len(list(eski.rglob('*.md'))), 3)

if __name__ == '__main__': unittest.main()
