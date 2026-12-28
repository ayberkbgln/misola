"""Eşitleme: her cihazın kendi bulut kopyası var, dosyalar aralarında rastgele sırayla ve gecikerek taşınır."""
import json, os, random, shutil, sys, unittest, uuid
from pathlib import Path
from ortak import GECICI
from misola import esit as E
from misola.ayar import Ayar
from misola.defter import Defter
os.fsync = lambda f: None

class Cihaz:
    def __init__(s, kok, ad):
        s.y, s.ad = kok / ad, ad; s.bulut = s.y / 'bulut'; s.bulut.mkdir(parents=True); s.ac()
    def ac(s):
        s.a = Ayar(s.y / 'veri'); s.d = Defter(s.y / 'notlar', s.y / 'veri', s.ad); s.d.db.execute('pragma synchronous=off'); s.e = E.Esit(s.d, s.a)
    def hal(s): return {r['id']: (r['metin'], r['konu'], r['sil']) for r in s.d.db.execute('select * from nt where dis=0')}
    def metinler(s): return sorted(n['metin'] for n in s.d.notlar(en=9999))
def tasi(a, b, oran=1., R=random):
    n = 0
    for y in a.bulut.rglob('*.*'):
        h = b.bulut / y.relative_to(a.bulut)
        if y.is_file() and not h.exists() and R.random() < oran: h.parent.mkdir(parents=True, exist_ok=True); shutil.copy(y, h); n += 1
    return n
def yay(L):
    for _ in range(4):
        for c in L: c.e.tur()
        for a in L:
            for b in L:
                if a is not b: tasi(a, b)
    for c in L: c.e.tur()
def kur(n=2):
    k = GECICI / uuid.uuid4().hex[:8]; L = [Cihaz(k, f'c{i}') for i in range(n)]; an = L[0].e.kur(L[0].bulut)
    for c in L[1:]: tasi(L[0], c); c.e.katil(c.bulut, an)
    return L, an

class T(unittest.TestCase):
    def test_gider_gelir(s):
        (a, b), _ = kur(); i = a.d.ekle('Boru al', 'Bahçe', dalga=[1, 50, 99], kaynak='ses'); yay([a, b]); n = b.d.not_(i); s.assertEqual((n['metin'], n['konu'], n['dalga'], n['renk']), ('Boru al', 'Bahçe', [1, 50, 99], a.d.renk('Bahçe'))); s.assertIn('Boru al', (b.d.kok / n['yol']).read_text('utf-8'))
        b.d.duzenle(i, 'Boru aldım'); a.d.tasi(i, 'Ev'); yay([a, b]); s.assertEqual(a.hal(), b.hal()); s.assertEqual((a.d.not_(i)['metin'], b.d.not_(i)['konu']), ('Boru aldım', 'Ev')); b.d.sil(i); yay([a, b]); s.assertEqual(a.metinler(), []); s.assertEqual(a.e.bekleyen(), 0)
        n = len(list(a.bulut.rglob('*.mis'))); yay([a, b]); s.assertEqual(len(list(a.bulut.rglob('*.mis'))), n)
    def test_cakisma(s):
        L, _ = kur(3); a, b, c = L; i = a.d.ekle('ilk', 'X'); yay(L); a.d.duzenle(i, 'A yazdı'); b.d.duzenle(i, 'B yazdı'); c.d.duzenle(i, 'C yazdı'); yay(L)
        for x in L: s.assertEqual(x.metinler(), ['A yazdı', 'B yazdı', 'C yazdı'])
        s.assertEqual(a.hal(), b.hal()); s.assertEqual(b.hal(), c.hal()); i = a.d.ekle('silinecek', 'X'); yay(L); a.d.sil(i); b.d.duzenle(i, 'ama değişti'); yay(L); s.assertTrue(all('ama değişti' in x.metinler() for x in L))
    def test_kopya_gormeyene_de_gider(s):
        L, _ = kur(3); a, b, c = L; i = a.d.ekle('ilk', 'X'); yay(L); a.d.duzenle(i, 'A yazdı'); b.d.duzenle(i, 'B yazdı'); a.e.tur(); b.e.tur(); tasi(a, b); tasi(b, a); a.e.tur(); b.e.tur(); (kazanan := a.d.not_(i)['metin']); a.d.duzenle(i, 'A bir daha'); a.e.tur()
        for y in sorted((a.bulut / E.ALT / a.d.cihaz).glob('*.mis'))[-2:]: h = c.bulut / y.relative_to(a.bulut); h.parent.mkdir(exist_ok=True, parents=True); shutil.copy(y, h); c.e.tur()
        yay(L); s.assertEqual(a.hal(), c.hal()); s.assertEqual(b.hal(), c.hal()); s.assertIn(({'A yazdı', 'B yazdı'} - {kazanan}).pop(), c.metinler())
    def test_rastgele(s):
        for tohum in range(*map(int, os.environ.get('TOHUM', '0:15').split(':'))):
            R = random.Random(tohum); L, _ = kur(3); idler = []
            for adim in range(45):
                x, h = R.choice(L), R.random(); var = [i for i in idler if i in x.hal() and not x.hal()[i][2]]
                if h < .25 or not var: idler.append(x.d.ekle(f'not {adim}', R.choice('ABC')))
                elif h < .45: x.d.duzenle(R.choice(var), f'yazı {adim}')
                elif h < .55: x.d.tasi(R.choice(var), R.choice('ABCD'))
                elif h < .62: x.d.sil(R.choice(var))
                elif h < .67: y = x.d.kok / x.d.not_(R.choice(var))['yol']; y.write_text(y.read_text('utf-8') + f'\nobsidian {adim}', 'utf-8'); x.d.tara(0)
                elif h < .70: x.d.kapat(); x.ac()
                elif h < .85: x.e.tur()
                else: tasi(x, R.choice([q for q in L if q is not x]), R.random(), R)
            yay(L); yay(L); s.assertEqual(L[0].hal(), L[1].hal(), tohum); s.assertEqual(L[1].hal(), L[2].hal(), tohum); s.assertEqual([x.e.bekleyen() for x in L], [0] * 3)
            for x in L: s.assertEqual(sorted(y.read_text('utf-8').split('---\n\n', 1)[1].strip() for y in x.d.kok.rglob('*.md')), x.metinler()); x.d.kapat()
    def test_cevrimdisi(s):
        (a, b), _ = kur(); yay([a, b]); a.bulut.rename(a.y / 'cikti'); a.d.ekle('yolda 1', 'X'); a.d.ekle('yolda 2', 'X'); s.assertEqual(a.e.tur(), 'yok'); s.assertEqual(a.e.bekleyen(), 2); s.assertFalse(a.bulut.exists()); a.d.kapat(); a.ac(); (a.y / 'cikti').rename(a.bulut); yay([a, b]); s.assertEqual(b.metinler(), ['yolda 1', 'yolda 2'])
    def test_sifre(s):
        (a, b), an = kur(); a.d.ekle('gizli yazı', 'Gizli konu'); a.e.tur()
        for y in a.bulut.rglob('*'):
            s.assertNotIn('Gizli', y.name)
            if y.is_file(): s.assertNotIn(b'gizli', y.read_bytes().lower())
        s.assertNotIn(E.anahtar_oku(an).hex().encode(), a.e.dosya.read_bytes()); s.assertEqual(a.e.anahtar(), an); s.assertEqual(E.anahtar_oku(an.lower().replace('-', ' ')), E.anahtar_oku(an))
        s.assertRaises(E.AnahtarYanlis, E.anahtar_oku, an[:-1] + ('A' if an[-1] != 'A' else 'B')); s.assertRaises(E.AnahtarYanlis, E.anahtar_oku, 'kısa'); c = Cihaz(a.y.parent, 'c9'); tasi(a, c); s.assertRaises(E.AnahtarYanlis, c.e.katil, c.bulut, E.anahtar_yaz(b'x' * 16)); s.assertFalse(c.a['esit']['acik']); s.assertRaises(FileExistsError, c.e.kur, c.bulut)
    def test_bozuk(s):
        (a, b), _ = kur(); a.d.ekle('sağlam', 'X'); a.e.tur(); y = next(a.bulut.rglob('*.mis')); asil = y.read_bytes(); h = b.bulut / y.relative_to(a.bulut); h.parent.mkdir(parents=True)
        for q in (asil[:40], asil[:-1], b'', asil[:-1] + bytes([asil[-1] ^ 1]), b'MIS1' + b'0' * 99): h.write_bytes(q); b.e.tur(); s.assertEqual(b.metinler(), []); s.assertEqual(len(b.e.bozuk), 1)
        h.rename(h.with_name('00000009-' + 'a' * 12 + '.mis')).write_bytes(asil); b.e.tur(); s.assertEqual(b.metinler(), []); h.write_bytes(asil); h.with_name('00000001-aa (1).mis').write_bytes(b'x'); h.with_name('00000009-' + 'a' * 12 + '.mis').unlink(); b.e.tur(); s.assertEqual(b.metinler(), ['sağlam']); s.assertEqual((b.e.bozuk, b.e.hal), ({}, 'tamam'))
        k = b.bulut / E.ALT / 'kasa.json'; k.write_text('{}'); b.d.ekle('yerel', 'X'); s.assertIn(b.e.tur(), ('kasa', 'bozuk')); s.assertEqual(b.e.bekleyen(), 1)
    def test_zararli_icerik(s):
        (a, b), _ = kur(); i = a.d.ekle('x', 'X'); u = a.d.durum(i)
        for k in (dict(id='../../kaçak'), dict(tarih='dün'), dict(cakisma='a\nmisola: b'), dict(metin=5), dict(mv={'a': 1 << 70}), dict(dalga=['x']), dict(mv=[1])): s.assertRaises((ValueError, TypeError), E._temiz, dict(u, **k))
        b.d.birles(E._temiz(dict(u, id='a' * 20, konu='../../dışarı', tarih='2026-01-01\n10:00:00'))); y = (b.d.kok / b.d.not_('a' * 20)['yol']).resolve(); s.assertTrue(y.is_relative_to(b.d.kok.resolve())); s.assertIn('tarih: 2026-01-01T10:00:00\n', y.read_text('utf-8'))
    def test_dizin_kaybolursa(s):
        (a, b), _ = kur(); i = a.d.ekle('eski yazı', 'X'); a.d.duzenle(i, 'ikinci'); a.d.duzenle(i, 'üçüncü'); yay([a, b]); a.d.kapat(); y = next(a.d.kok.rglob('*.md')); y.write_text(y.read_text('utf-8').replace('üçüncü', 'dizin yokken yazıldı'), 'utf-8')
        for q in (a.y / 'veri').glob('misola.db*'): q.unlink()
        a.ac(); a.d.tara(); yay([a, b]); s.assertEqual(a.hal(), b.hal()); s.assertIn('dizin yokken yazıldı', b.metinler())
    def test_yedekten_donerse(s):
        (a, b), _ = kur(); i = a.d.ekle('bir', 'X'); yay([a, b]); a.d.kapat(); shutil.copytree(a.y / 'veri', a.y / 'yedek'); shutil.copytree(a.y / 'notlar', a.y / 'yedek not'); a.ac(); a.d.duzenle(i, 'iki'); a.d.duzenle(i, 'üç'); yay([a, b]); a.d.kapat()
        for x, z in (('yedek', 'veri'), ('yedek not', 'notlar')): shutil.rmtree(a.y / z); (a.y / x).rename(a.y / z)
        a.ac(); eski = a.d.cihaz; a.d.duzenle(i, 'yedekten sonra'); yay([a, b]); s.assertNotEqual(a.d.cihaz, eski); s.assertEqual(a.hal(), b.hal()); s.assertEqual(b.metinler(), ['yedekten sonra', 'üç'])
    def test_topla(s):
        (a, b), _ = kur(); E.TOPLA, t = 5, E.TOPLA; i = [a.d.ekle(f'n{k}', 'X') for k in range(3)]
        for k in range(8): a.d.duzenle(i[0], f'sürüm {k}'); a.e.tur()
        k = a.bulut / E.ALT / a.d.cihaz; n = len(list(k.iterdir())); a.e._topla(a.e.kok); s.assertEqual(len(list(k.iterdir())), n); an = json.loads(a.d.bilgi('esit_sil'))['an']; a.e._topla(a.e.kok, an + E.SILME + 9); s.assertLess(len(list(k.iterdir())), 6); yay([a, b]); s.assertEqual(a.hal(), b.hal()); s.assertEqual(b.metinler(), ['n1', 'n2', 'sürüm 7']); E.TOPLA = t
    def test_yarim_yazma(s):
        (a, b), _ = kur(); a.d.ekle('x', 'X'); asil, k = E.yaz, a.d.cihaz
        def patla(y, v): asil(y, v); raise OSError('disk')
        E.yaz = patla; s.assertEqual(a.e.tur(), 'yok'); E.yaz = asil; s.assertEqual(a.e.bekleyen(), 1); yay([a, b]); s.assertEqual(b.metinler(), ['x']); s.assertEqual(a.d.cihaz, k)
    def test_disaridakiler_gitmez(s):
        (a, b), _ = kur(); (a.d.kok / 'Günlük').mkdir(); (a.d.kok / 'Günlük' / 'özel.md').write_text('benim', 'utf-8'); a.d.tara(); yay([a, b]); s.assertEqual(b.metinler(), []); s.assertEqual(a.metinler(), ['benim'])
    # ---- incelemede bulunan açıklar
    def test_yedek_bulut_gec_gelirse(s):
        for once_yazar in (1, 3):
            (a, b), _ = kur(); i = a.d.ekle('bir', 'X'); yay([a, b]); a.d.kapat()
            for z in ('veri', 'notlar', 'bulut'): shutil.copytree(a.y / z, a.y / f'yedek {z}')
            a.ac(); a.d.duzenle(i, 'iki'); a.e.tur(); a.d.duzenle(i, 'üç'); a.e.tur(); sakli = a.y / 'sonra gelecek'; shutil.copytree(a.bulut, sakli); a.d.kapat()
            for z in ('veri', 'notlar', 'bulut'): shutil.rmtree(a.y / z); (a.y / f'yedek {z}').rename(a.y / z)
            a.ac()
            for k in range(once_yazar): a.d.duzenle(i, f'yedekten sonra {k}'); a.e.tur()
            tasi(a, b); b.e.tur(); shutil.copytree(sakli, a.bulut, dirs_exist_ok=True); yay([a, b]); yay([a, b]); s.assertEqual(a.hal(), b.hal()); s.assertEqual(a.d.not_(i)['metin'], f'yedekten sonra {once_yazar - 1}'); s.assertIn('üç', b.metinler()); s.assertIn('üç', a.metinler())
    def test_kopyalanan_bilgisayar(s):
        (a, b), _ = kur(); i = a.d.ekle('bir', 'X'); yay([a, b]); a.d.kapat(); c = a.y.parent / 'kopya'; shutil.copytree(a.y, c); a.ac(); C = Cihaz.__new__(Cihaz); C.y, C.ad, C.bulut = c, 'c0', c / 'bulut'; C.ac(); C.a.koy(esit=dict(acik=True, klasor=str(C.bulut))); s.assertNotEqual(C.d.cihaz, a.d.cihaz)
        C.d.db.execute("select 1"); a.d.duzenle(i, 'a yazdı'); a.d.duzenle(i, 'a yine'); C.d.duzenle(i, 'kopya yazdı'); yay([a, b, C]); yay([a, b, C]); s.assertEqual(a.hal(), b.hal()); s.assertEqual(a.hal(), C.hal()); s.assertEqual(sorted(x for x in b.metinler()), ['a yine', 'kopya yazdı'])
    def test_buyuk_notlar(s):
        (a, b), _ = kur(); P, a_ = E.PARTI_BOY, [a.d.ekle(f'{k} ' + 'uzun yazı ' * 300, 'X') for k in range(8)]; E.PARTI_BOY = 8000
        try:
            dev = a.d.ekle('dev ' * 3000, 'X'); yay([a, b]); s.assertEqual(len(b.d.notlar()), 8); s.assertEqual(a.e.bekleyen(), 1); s.assertGreater(len(list(a.bulut.rglob('*.mis'))), 3); s.assertIn('1 not sırada', a.e.yazi())
        finally: E.PARTI_BOY = P
        yay([a, b]); s.assertEqual(a.hal(), b.hal())
    def test_bozuk_tam_kopya_eskileri_sildirmez(s):
        (a, b), _ = kur(); E.TOPLA, t = 5, E.TOPLA; i = a.d.ekle('x', 'X')
        for k in range(7): a.d.duzenle(i, f'sürüm {k}'); a.e.tur()
        bek = json.loads(a.d.bilgi('esit_sil')); k = a.bulut / E.ALT / a.d.cihaz; y = k / f"{bek['yeni'][0]}.mis"; y.write_bytes(y.read_bytes()[:-3]); a.e._topla(a.e.kok, bek['an'] + E.SILME + 9); s.assertTrue(all((k / f'{e}.mis').exists() for e in bek['eski'])); E.TOPLA = t
    def test_dizin_kaybi_once_eslesme(s):
        (a, b), _ = kur(); i = a.d.ekle('eski', 'X'); yay([a, b]); a.d.kapat(); y = next(a.d.kok.rglob('*.md')); y.write_text(y.read_text('utf-8').replace('eski', 'yerelde yazılan'), 'utf-8')
        for q in (a.y / 'veri').glob('misola.db*'): q.unlink()
        a.ac(); yay([a, b]); s.assertEqual(a.hal(), b.hal()); s.assertIn('yerelde yazılan', b.metinler()); s.assertFalse(any(n['dis'] for n in a.d.notlar()))
    def test_sahte_dosya_silineni_diriltmez(s):
        (a, b), _ = kur(); i = a.d.ekle('silinecek', 'X'); yay([a, b]); a.d.sil(i); (a.bulut / E.ALT / a.d.cihaz / ('00000099-' + 'b' * 12 + '.mis')).write_bytes(b'MIS1' + b'x' * 80); k = a.d.cihaz; yay([a, b]); s.assertEqual(a.d.cihaz, k); s.assertEqual((a.metinler(), b.metinler()), ([], []))
    def test_eski_kasaya_silme_ulasir(s):
        """Silme daha gitmeden başka klasöre geçip dönen cihaz, ilk klasördekilere silmeyi yine bildirir."""
        (a, b), an = kur()
        i, m = a.d.ekle('Boru al'), a.d.ekle('Yalnız ilk klasörde silindi')
        yay([a, b])
        s.assertIn(i, b.hal())
        a.d.sil(m)                                      # çevrimdışı: daha gönderilmedi
        an2 = a.e.kur(a.y / 'baska')
        a.d.tasi(i, 'Gizli konu')
        a.d.duzenle(i, 'Yalnız ikinci klasöre yazdım')
        a.d.sil(i)
        j = a.d.ekle('Yalnız ikinci klasörde')
        a.d.sil(j)
        a.e.birak()
        a.e.katil(a.bulut, an)
        yay([a, b])
        s.assertEqual(b.hal()[i], ('Boru al', 'Gelen Kutusu', 1))      # silindiği gelir, ikinci klasörde yazılan gelmez
        s.assertNotIn(j, b.hal())                       # orada açılıp silinen not buraya sızmaz
        a.e.katil(a.y / 'baska', an2)                   # ikinci klasör de ilkinde silineni öğrenmez
        s.assertEqual(b.hal()[m][2], 1)
        s.assertEqual([r[0] for r in a.d.db.execute('select id from sira where id=?', (m,))], [])

    def test_baska_kasada_yazilan_cakismayla_sizmaz(s):
        (a, b), an = kur()
        i, j = a.d.ekle('Boru al'), a.d.ekle('Süt al')
        yay([a, b])
        a.e.kur(a.y / 'baska')
        for n in (i, j):
            a.d.duzenle(n, 'Yalnız ikinci klasöre yazdım')
            a.d.sil(n)
        b.d.duzenle(i, 'Boru aldım')                    # öteki cihaz aynı notu bu arada değiştirdi
        b.e.tur()
        tasi(b, a)
        a.e.katil(a.bulut, an)
        yay([a, b])
        s.assertEqual(a.hal()[i], b.hal()[i])
        s.assertEqual(b.metinler(), ['Boru aldım'])     # onun yazısı yaşar
        s.assertFalse([1 for h in b.hal().values() if 'ikinci' in h[0]])

    def test_sade_silme_yedekten_sonraki_yaziyi_yemez(s):
        (a, b), an = kur()
        i = a.d.ekle('Boru al')
        yay([a, b])
        u = dict(a.d.durum(i), sil=1, metin='Silindi', mv={}, sg={a.d.cihaz: 9}, yv={a.d.cihaz: 9})
        a.d.saat = lambda x=a.d.saat: x() + 60
        a.d.duzenle(i, 'Yedekten sonra yazdım')
        a.d.yeni_cihaz()
        a.d.ayir(u)
        a.d.birles(u)
        s.assertEqual(a.metinler(), ['Yedekten sonra yazdım'])

    def test_kasa_degisip_donerse(s):
        (a, b), an = kur(); i = a.d.ekle('bir', 'X'); yay([a, b]); b2 = a.y / 'baska'; b2.mkdir(); a.e.kur(b2); a.d.duzenle(i, 'iki'); a.e.tur(); k = a.d.cihaz; a.e.katil(a.bulut, an); yay([a, b]); s.assertEqual(a.d.cihaz, k); s.assertEqual((a.metinler(), b.metinler()), (['iki'], ['iki']))
if __name__ == '__main__': unittest.main()
