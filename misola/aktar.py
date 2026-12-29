"""Notu dışarı verir: kopyala, var olan dosyaya ekle, yeni dosya aç, paylaş. Asıl not yerinde kalır."""
import itertools, os, time
from datetime import datetime
from pathlib import Path

from . import sistem
from .ayar import yaz
from .defter import temiz_ad

AYLAR = 'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
GUNLER = 'Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar'.split()
UZANTI = ('.md', '.markdown', '.txt')


def tarih_yaz(t, saat=True):
    d = datetime.fromisoformat(t)
    return f'{d.day} {AYLAR[d.month - 1]} {d.year}' + (f' {d:%H.%M}' if saat else '')


def metin(notlar):
    """Tek not: konusu, tarihi, yazısı. Çok not: konu başlıkları altında, eskiden yeniye."""
    if len(notlar) == 1:
        n = notlar[0]
        return f"{n['konu']}, {tarih_yaz(n['tarih'])}\n\n{n['metin']}\n"
    o, konular = [], {}
    for n in sorted(notlar, key=lambda n: n['tarih']):
        konular.setdefault(n['konu'], []).append(n)
    for k, L in konular.items():
        o.append(f'## {k}\n\n' + '\n'.join(f"- {tarih_yaz(n['tarih'])}: " + n['metin'].replace('\n', '\n  ') for n in L) + '\n')
    return '\n'.join(o)


def dosyaya_ekle(yol, notlar):
    """Dosyanın sonuna ekler, içindekine dokunmaz. Dönen: geri almak için eklenen bölüm."""
    yol = Path(yol)
    if yol.suffix.lower() not in UZANTI:
        raise ValueError('Yalnız .md ve .txt dosyalarına eklenebilir.')
    with sistem.tek_basina(yol) as f:
        b = f.read()
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('Bu dosyanın yazı biçimi tanınmadı, dokunmadım.') from None
        satir = '\r\n' if '\r\n' in t else '\n'
        ara = '' if not t.strip() else '\n' if t.endswith('\n') else '\n\n'
        ek = (ara + metin(notlar)).replace('\n', satir).encode('utf-8')
        f.seek(0, 2)
        f.write(ek)
        f.flush()
        os.fsync(f.fileno())
    return str(yol), ek


def eklemeyi_geri_al(yol, ek):
    """Dosyanın sonu hâlâ eklenen bölümse çıkarır. Sonradan yazıldıysa dokunmaz."""
    with sistem.tek_basina(yol) as f:
        b = f.read()
        if not b.endswith(ek):
            return False
        f.truncate(len(b) - len(ek))
    return True


def yeni_dosya(yol, notlar):
    yaz(yol, metin(notlar))


def dosya_adi(notlar):
    return (temiz_ad(' '.join(notlar[0]['metin'].split()[:7]) if len(notlar) == 1 else notlar[0]['konu']) or 'Misola notu') + '.md'


def paylasim_sil(klasor, yas=86400):
    """Paylaşırken yazılan geçici kopyaları siler. Yenisini başka uygulama hâlâ okuyor olabilir, bir gün durur."""
    for y in Path(klasor).glob('*.md'):
        try:
            if time.time() - y.stat().st_mtime >= yas:
                y.unlink()
        except OSError:                                 # başka programda açık, sonraki bakımda silinir
            pass


def paylas(klasor, notlar, pencere=0):
    """Sistemin paylaş penceresini açar. Not, oraya geçici bir dosya olarak gider."""
    k = Path(klasor)
    k.mkdir(parents=True, exist_ok=True)
    paylasim_sil(k)
    ad = Path(dosya_adi(notlar))
    y = next(q for n in itertools.count(1) if not (q := k / (f'{ad.stem} {n}.md' if n > 1 else ad.name)).exists())      # öncekini başka uygulama hâlâ okuyor olabilir
    yaz(y, metin(notlar))
    acildi = sistem.paylas(y, pencere)
    if not acildi:
        y.unlink(missing_ok=True)
    return acildi
