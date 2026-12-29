"""Ana pencerenin sayfalarını örnek notlarla çizer. Kullanım: dene_pencere.py <resim klasörü>"""
import sys, time
from datetime import datetime, timedelta
from ortak import GECICI
import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from dene_cekirdek import Kaynak
from misola import ses as S
from misola.arayuz.ortak import yazitipleri
from misola.arayuz.tel import sahte_ses
from misola.ayar import Ayar
from misola.uygulama import Uygulama
q = QApplication([]); q.setQuitOnLastWindowClosed(False); yazitipleri(); a = Ayar(); a.koy(notlar=str(GECICI / 'notlar'), kisayol='Ctrl+Alt+F9', nota=False)
u = Uygulama(q, a, kaynak=Kaynak()); d = u.defter; simdi = datetime.now().astimezone().replace(microsecond=0); R = np.random.default_rng(4)
def ekle(m, k, saat, **b):
    y = np.concatenate([sahte_ses(np.arange(0, 4, .01) + R.uniform(0, 50))]) ** .8; w = [int(100 * v * (.75 + .25 * R.random())) for v in np.interp(np.linspace(0, 399, 96), range(400), y)]
    return d.ekle(m, k, (simdi - timedelta(hours=saat)).isoformat(), dalga=w, sure=4, kaynak='ses', **b)
for i, (k, L) in enumerate({'Bahçe': ['Otomatik sulama için zaman saatine bak', 'Damlama hortumunu uzat', 'Domates fidelerini al', 'Güney duvarını ölç'], 'Yeni ev': ['Salon boyası için usta ara', 'Taşınma günü elektrikçi gelsin', 'Salonun perdesini ölç'], 'Kısa film': ['Son sahne istasyonda geçsin', 'Yağmur sesini kaydet'], 'Araba': ['Kış lastiklerini ay sonunda taktır'], 'Tarifler': ['Mercimeğe bir tutam kimyon ekle'], 'Kitaplar': ['Yalnızlık üzerine olan bölümü yeniden oku'], 'Tatil': ['Eylülde kuzeye gidelim']}.items()):
    for j, m in enumerate(L): ekle(m, k, 24 * (2 + i * 3 + j) + 3)
i0 = ekle('Kapı kolunu değiştirmeyi unutma', None, .5, oner=['Yeni ev', 'Araba']); ekle('Domatesleri güney duvarının dibine dikelim', 'Bahçe', .4); ekle('Filmin son sahnesi yağmurda geçsin', 'Kısa film', .3); ekle('Salonun boyası kırık beyaz olsun', 'Yeni ev', .2)
i1 = ekle('Damlama borusunu 16’lık alayım, köşe parçalarını da unutmayayım', 'Bahçe', .1, neden=dict(tur='benzer', sozler=['damlama']))
if '--gercek' not in sys.argv: S.opus_yaz(a.veri / 'ses' / f'{i1}.opus', np.random.default_rng(0).standard_normal(32000).astype('f') * .05)
u._tazele(); u.ac(); w = u.pencere; w.resize(1440, 860)
def resim(ad, sn=1.5): QTest.qWait(int(sn * 1000)); w.grab().save(f'{sys.argv[1]}/{ad}.png')
def bekle(olsun, sn=5):
    son = time.monotonic() + sn
    while not olsun() and time.monotonic() < son: QTest.qWait(20)
if __name__ == '__main__':
    resim('1-akis'); w.not_ac(i1); resim('2-not', .5); y = w.ayrinti.yazi; y.setPlainText(y.toPlainText().replace('köşe', 'köşebent')); w.ayrinti.kaydet(); resim('3-duzelt', .3); print('fark', w.ayrinti.fark, d.not_(i1)['metin']); w.ayrinti.kapan()
    w.sayfa('konular'); resim('4-konular', .3); w.konu('Bahçe'); resim('5-konu', .3); sf = w.sayfalar['konu']; sf.secili = {n['id'] for n in sf.L[:2]}; w.secim_degisti(); sf.update(); resim('6-secim', .3); w.tasi(w.secili(), 'Yeni ev'); resim('7-tasindi', .3); w.bildir.g(); print('geri alındı', len(d.notlar(konu='Bahçe')))
    w.ara.setText('duvar'); resim('8-ara', .3); w.ara.clear(); w.sayfa('ayarlar'); resim('9-ayarlar', .3); b = GECICI / 'bulut'; b.mkdir(); u.esit_bagla(str(b)); bekle(w.kasa.isVisible); resim('12-anahtar', .3); an = w.kasa.anahtar; w.kasa.hide(); print(u.esit.tur(), u.esit.yazi()); w.yigin.currentWidget().verticalScrollBar().setValue(9999); resim('13-esit', .3); u.esles.kes(); [y.unlink() for y in a.veri.glob('esit.*') if y.is_file()]; u.esit_bagla(str(b)); bekle(w.kasa.isVisible); w.kasa.alan.setText('AAAA'); w.kasa._bagla(); resim('14-sor', .3); w.kasa.alan.setText(an); w.kasa._bagla(); bekle(lambda: not w.kasa.isVisible()); print('bağlandı', not w.kasa.isVisible()); L = list(d.kok.rglob('*.md'))[:9]; ic = {y: y.read_bytes() for y in L}; [y.unlink() for y in L]; d.tara(0); QTest.qWait(200); resim('15-kayip', .3); print('soru', w.kasa.isVisible()); w.kasa.soru[2][0][1](); w.kasa.hide(); print('geri kondu', len(list(d.kok.rglob('*.md'))) == len(d.notlar()), d.kayip); w.resize(1000, 700); w.sayfa('akis'); resim('10-dar')
    for n in d.notlar(): d.sil(n['id'])
    w.resize(1440, 860); w.sayfa('akis'); resim('11-bos'); u.kapat()
