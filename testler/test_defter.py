import itertools, json, os, shutil, time, unittest
from unittest.mock import patch
from ortak import GECICI, kilitli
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
        with kilitli(y): s.assertRaises(OSError, s.d.tasi, i, 'Ev')
        s.assertEqual(s.d.not_(i)['konu'], 'X'); s.assertEqual(len(s.dosyalar()), 1); s.assertTrue(s.dosyalar()[0].startswith('X/')); s.assertFalse((s.d.kok / 'Ev').exists()); s.assertIsNone(s.d.geri_al()); s.d.tasi(i, 'Ev'); s.assertEqual(s.d.not_(i)['konu'], 'Ev')
    def test_yaninda_giden_kilitliyse(s):
        """Konuyu açan notun yanına gelenlerden birinin dosyası açıksa yalnız o kutuda kalır, ötekiler tek işlemle geri alınır."""
        b, c = s.d.ekle('b'), s.d.ekle('c'); i = s.d.ekle('a', 'Araba')
        with kilitli(s.d.kok / s.d.not_(b)['yol']): s.d.tasi([b, c], 'Araba', secilen=[i], acan=i)
        s.assertEqual([s.d.not_(x)['konu'] for x in (i, b, c)], ['Araba', KUTU, 'Araba']); s.assertEqual(len(s.dosyalar()), 3); s.assertEqual(s.d.tara(), 0); s.d.geri_al(); s.assertEqual({s.d.not_(x)['konu'] for x in (i, b, c)}, {KUTU}); s.assertEqual(len(s.dosyalar()), 3)
    def test_yarim_kalmaz(s):
        """Birkaç nottan birinin dosyası açıksa hiçbiri kımıldamaz; dosya kapanınca aynı işlem baştan yapılır, not çoğalmaz."""
        L = [s.d.ekle(m) for m in 'abc']; yer = lambda: [s.d.not_(x)['konu'] for x in L]; yol = lambda i: s.d.kok / s.d.not_(i)['yol']
        with kilitli(yol(L[2])): s.assertRaises(OSError, s.d.tasi, L, 'Ev'); s.assertRaises(OSError, s.d.sil, L)
        s.assertEqual(yer(), [KUTU] * 3); s.assertEqual(sum(x.startswith('Ev/') for x in s.dosyalar()), 0); s.d.tasi(L, 'Ev'); s.assertEqual(len(s.dosyalar()), 3)
        with kilitli(yol(L[2])): s.assertRaises(OSError, s.d.geri_al)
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
    def test_klasor_gidince_silinmez(s):
        """Not klasörü taşınmış ya da adı değişmiş: az not olsa da silinmiş sayılmaz, sorulur."""
        L = [s.d.ekle(f'not {k}', 'X') for k in range(4)]
        s.d.kapat(); s.d.kok.rename(s.y / 'taşındı'); s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a'); s.d.tara(0)
        s.assertEqual((len(s.d.notlar()), sorted(s.d.kayip)), (4, sorted(L))); s.d.kayip_karar(True); s.assertEqual(len(s.dosyalar()), 4); s.assertEqual((s.d.tara(0), s.d.kayip), (0, []))
        shutil.rmtree(s.d.kok); yeni = s.d.ekle('tam o sırada', 'Y'); s.d.tara(0)      # açıkken gitti, yeni not klasörü yeniden açtı
        s.assertEqual((len(s.d.notlar()), sorted(s.d.kayip)), (5, sorted(L))); s.d.kayip_karar(True)
        (s.d.kok / s.d.not_(yeni)['yol']).unlink(); s.d.tara(0); s.assertEqual((len(s.d.notlar()), s.d.kayip), (4, []))      # tek tek silinen yine silinir
    def test_acilirken_kesilirse(s):
        """Klasör yokken açıldı, yeniden oluşturdu ve o an kapandı: sonraki açılış tek notu silinmiş sanmasın."""
        s.d.ekle('tek not', 'X'); s.d.kapat(); s.d.kok.rename(s.y / 'taşındı')
        with patch.object(Defter, '_adi_toparla', side_effect=KeyboardInterrupt): s.assertRaises(KeyboardInterrupt, Defter, s.y / 'notlar', s.y / 'veri', 'a')
        s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a'); s.d.tara(0); s.assertEqual((len(s.d.notlar()), len(s.d.kayip)), (1, 1))
    def test_uc_cihaz_her_sira(s):
        """Biri değiştirip başka kasada sildi, öteki habersiz değiştirdi: altı geliş sırası da aynı yere varır, silinen yazı dönmez."""
        i = s.d.ekle('ilk', 'X'); ilk = s.d.durum(i); D = []
        for ad in 'ab':
            d = Defter(s.y / ad, s.y / (ad + 'v'), ad); d.birles(ilk); D.append(d)
        a, b = D; a.duzenle(i, 'silinen'); x = a.durum(i); b.duzenle(i, 'yaşayan'); y = b.durum(i); a.sil(i); a.yazisiz_yap([i], ekle=True); t = a.durum(i); s.assertNotIn('silinen', str(t))
        for n, sira in enumerate(itertools.permutations([x, y, t])):
            h = Defter(s.y / f'h{n}', s.y / f'hv{n}', 'h'); [h.birles(json.loads(json.dumps(u))) for u in (ilk, *sira)]; s.assertEqual([q['metin'] for q in h.notlar()], ['yaşayan'], n); h.kapat()
        for d in D: d.kapat()
    def test_iki_kasada_ayri_silinirse(s):
        """İki cihaz notu başka kasada ayrı ayrı değiştirip sildi: not silinmiş kalır, oradaki yazı buraya gelmez, geri alınca kendi yazısı döner."""
        i = s.d.ekle('ilk', 'X'); b = Defter(s.y / 'b', s.y / 'bv', 'b'); b.birles(s.d.durum(i))
        for d, m in ((s.d, 'özel a'), (b, 'özel b')): d.duzenle(i, m); d.sil(i); d.yazisiz_yap([i], ekle=True)
        s.d.birles(b.durum(i)); u = s.d.durum(i); s.assertEqual((u['sil'], u['metin'], s.d.notlar()), (1, 'Silindi', [])); s.d.geri_al(); s.assertEqual([n['metin'] for n in s.d.notlar()], ['özel a']); b.kapat()
    def test_eski_tasima_yaziyi_ezmez(s):
        """Başka kasada silinen nota buradan daha eski bir taşıma gelirse not silinmiş kalır, geri alınca yazısı yerindedir."""
        i = s.d.ekle('ilk', 'X'); b = Defter(s.y / 'b', s.y / 'bv', 'b', saat=lambda: time.time() - 3600); b.birles(s.d.durum(i)); b.tasi(i, 'Y'); s.d.duzenle(i, 'özel'); s.d.sil(i); s.d.yazisiz_yap([i], ekle=True)
        s.d.birles(b.durum(i)); s.assertEqual(s.d.notlar(), []); s.d.geri_al(); s.assertEqual([n['metin'] for n in s.d.notlar()], ['özel']); b.kapat()
    def cihazlar(s, *adlar):
        for ad in adlar: d = Defter(s.y / ad, s.y / (ad + 'v'), ad); s.addCleanup(d.kapat); yield d
    def test_birlesmis_hal_silineni_diriltmez(s):
        """İki cihaz aynı notu değiştirdi. Biri kazanan yazıyı silerken ötekinin iki yazıyı da bilen paketi yoldaydı: silinen yazı dönmez, öteki yazı durur."""
        a = s.d; b, = s.cihazlar('b'); i = a.ekle('ilk', 'X'); b.birles(a.durum(i)); b.duzenle(i, 'öteki'); time.sleep(.002); a.duzenle(i, 'silinecek'); b.birles(a.durum(i)); yolda = b.durum(i); s.assertEqual(yolda['metin'], 'silinecek')
        a.sil(i); sil = a.durum(i); a.birles(yolda); b.birles(sil)
        for d in (a, b): s.assertNotIn('silinecek', [n['metin'] for n in d.notlar()]); s.assertIn('öteki', [n['metin'] for n in d.notlar()])
    def test_silmelerden_sonra_tasima(s):
        """İki cihaz ayrı ayrı değiştirip sildi, üçüncüsü habersiz sonra taşıdı: not yaşar ve paketler hangi sırayla gelirse gelsin aynı yazıyı gösterir."""
        i = s.d.ekle('ilk', 'X'); ilk = s.d.durum(i); a, b, c = s.cihazlar('a', 'b', 'c'); [d.birles(ilk) for d in (a, b, c)]
        a.duzenle(i, 'bir'); x = a.durum(i); a.sil(i); xs = a.durum(i); time.sleep(.002); b.duzenle(i, 'iki'); b.sil(i); ys = b.durum(i); time.sleep(.002); c.tasi(i, 'Y'); t = c.durum(i); G = set()
        for n, sira in enumerate(itertools.permutations([x, xs, ys, t])): h, = s.cihazlar(f'h{n}'); [h.birles(json.loads(json.dumps(u))) for u in sira]; G.add(tuple((q['metin'], q['konu']) for q in h.notlar()))
        s.assertEqual(G, {(('iki', 'Y'),)})
    def test_baska_notun_gelmesi_silmeyi_unutturmaz(s):
        """Başka kasada silinen not burada başka bir yazıyla yaşıyor. Araya bambaşka bir not girse de sonradan silinince gider."""
        i, j = s.d.ekle('ilk', 'X'), s.d.ekle('ikinci', 'X'); b, = s.cihazlar('b'); b.birles(s.d.durum(i)); b.duzenle(i, 'burada yazılan'); s.d.duzenle(i, 'orada yazılan'); s.d.sil(i); s.d.sil(j)
        s.d.yazisiz_yap([i], ekle=True); s.d.birles(b.durum(i)); s.assertEqual([n['metin'] for n in s.d.notlar()], ['burada yazılan']); s.d.yazisiz_yap([j], ekle=True); b.sil(i); s.d.birles(b.durum(i)); s.assertEqual(s.d.notlar(), [])
    def test_bos_cihaz_kopyayi_ilk_seferde_acar(s):
        """İki yazıyı birden taşıyan paket yeni cihaza gelince ikisi de ilk seferde görünür, ikinci gelişi bir şey değiştirmez."""
        b, h = s.cihazlar('b', 'h'); i = s.d.ekle('ilk', 'X'); b.birles(s.d.durum(i)); b.duzenle(i, 'öteki'); time.sleep(.002); s.d.duzenle(i, 'kazanan'); b.birles(s.d.durum(i)); u = b.durum(i)
        for _ in range(2): h.birles(json.loads(json.dumps(u))); s.assertEqual(sorted(n['metin'] for n in h.notlar()), ['kazanan', 'öteki'])
    def test_silinen_kopyanin_yazisi_yeniden_yazilirsa(s):
        """Kopya silindi, sonra aynı söz yeniden yazıldı ve yarışı yine kaybetti: yeni yazılan kaybolmaz, eski kopyanın silinmesi de geçerli kalır."""
        a = s.d; b, = s.cihazlar('b'); i = a.ekle('ilk', 'X'); b.birles(a.durum(i)); a.duzenle(i, 'süt al'); time.sleep(.002); b.duzenle(i, 'kazanan'); a.birles(b.durum(i)); k, = [n['id'] for n in a.notlar() if n['metin'] == 'süt al']; time.sleep(.002); a.sil(k)
        b.birles(a.durum(i)); time.sleep(.002); a.duzenle(i, 'süt al'); time.sleep(.002); b.duzenle(i, 'yine kazanan')
        for _ in range(2): a.birles(b.durum(i)); s.assertEqual(sorted(n['metin'] for n in a.notlar()), ['süt al', 'yine kazanan'])
    def test_ayri_silmelerden_biri_geri_alinirsa(s):
        """İki cihaz notu başka kasada ayrı ayrı değiştirip sildi, biri öteki silmeden önce geri aldı. Silmeleri tek tek gören de birleşik hâlini gören de aynı sonuca varır."""
        i = s.d.ekle('ilk', 'X'); ilk = s.d.durum(i); a, b, c, h, k = s.cihazlar('a', 'b', 'c', 'h', 'k'); [d.birles(ilk) for d in (a, b)]
        a.duzenle(i, 'yazı a'); a.sil(i); a.yazisiz_yap([i], ekle=True); x = a.durum(i); a.geri_al(); geri = a.durum(i)
        time.sleep(.002); b.duzenle(i, 'yazı b'); b.sil(i); b.yazisiz_yap([i], ekle=True); z = b.durum(i); c.birles(x); c.birles(z)
        for d, L in ((h, [x, z, geri]), (k, [json.loads(json.dumps(c.durum(i))), geri])): [d.birles(u) for u in L]
        s.assertEqual([n['metin'] for n in h.notlar()], [n['metin'] for n in k.notlar()]); s.assertEqual([n['metin'] for n in h.notlar()], ['yazı a'])
    def yedekten(s):
        """Not, yedek alındıktan sonra yaşananları unutmuş aynı cihaz."""
        i = s.d.ekle('ilk', 'X'); s.d.kapat(); shutil.copytree(s.y / 'veri', s.y / 'yedekv'); shutil.copytree(s.y / 'notlar', s.y / 'yedek'); s.d = Defter(s.y / 'notlar', s.y / 'veri', 'a'); y = Defter(s.y / 'yedek', s.y / 'yedekv', 'a'); s.addCleanup(y.kapat); return i, y
    def test_yedekten_donunce_silinen_kopya_olmaz(s):
        i, y = s.yedekten(); s.d.duzenle(i, 'silinmişti'); s.d.sil(i); time.sleep(.002); y.duzenle(i, 'yedekten sonra'); u = s.d.durum(i); y.ayir(u); y.birles(u); s.assertEqual([n['metin'] for n in y.notlar()], ['yedekten sonra'])
    def test_yedekten_donunce_unutulan_yazi_kalir(s):
        """Veri aynı yere yedekten döndü, kimlik de aynı. Not yazılıp silindi: yedekten önce yazılıp gönderilmiş olan ayrı not olarak kalır, zaten bilinen eski hâl geri gelmez."""
        i = s.d.ekle('ilk', 'X'); ilk = s.d.durum(i); s.d.kapat(); [shutil.copytree(s.y / a, s.y / ('y_' + a)) for a in ('veri', 'notlar')]; ac = lambda: Defter(s.y / 'notlar', s.y / 'veri', 'a'); s.d = ac(); b, = s.cihazlar('b')
        time.sleep(.002); s.d.duzenle(i, 'unutulan'); u = s.d.durum(i); kim = s.d.cihaz; b.birles(u); s.d.kapat(); [(shutil.rmtree(s.y / a), (s.y / ('y_' + a)).rename(s.y / a)) for a in ('veri', 'notlar')]; s.d = ac(); s.assertEqual(s.d.cihaz, kim)
        time.sleep(.002); s.d.duzenle(i, 'sonradan'); s.d.sil(i); s.d.yeni_cihaz()
        for q in (ilk, u): s.d.ayir(q); s.d.birles(q)
        for r in s.d.db.execute('select id from sira').fetchall(): b.birles(s.d.durum(r['id']))
        for d in (s.d, b): s.assertEqual([n['metin'] for n in d.notlar()], ['unutulan'])
    def test_yedekten_donunce_ozel_yazi_sizmaz(s):
        """Yedekten dönen cihaz notu başka kasada değiştirip sildi. Buradaki iki silme gelince not silinmiş kalır, orada yazılan gönderilmez."""
        i, y = s.yedekten(); b, = s.cihazlar('b'); b.birles(s.d.durum(i)); s.d.sil(i); s.d.yazisiz_yap([i], ekle=True); b.sil(i); time.sleep(.002); y.duzenle(i, 'özel'); y.sil(i); y.yazisiz_yap([i], ekle=True)
        y.birles(b.durum(i)); u = s.d.durum(i); y.ayir(u); y.birles(u); s.assertEqual(y.notlar(), []); s.assertNotIn('özel', json.dumps(y.durum(i), ensure_ascii=False))
    def test_klasor_gidip_donerse(s):
        s.d.ekle('tek not', 'X'); g = s.y / 'taşındı'; s.d.kok.rename(g); s.d.tara(0); s.d.kok.mkdir(); s.d.tara(0); s.assertEqual((len(s.d.notlar()), len(s.d.kayip)), (1, 1))
        s.d.kok.rmdir(); g.rename(s.d.kok); s.d.tara(0); s.d.tara(0); s.assertEqual((len(s.d.notlar()), s.d.kayip), (1, []))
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
