"""İki kurulum dosyasını doğrula ve tek indirmeye hazırla."""
import hashlib
from pathlib import Path
import sys
import zipfile

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
from misola import SURUM


def ozet(f):
    h = hashlib.sha256()
    while parca := f.read(4 << 20):
        h.update(parca)
    return h.hexdigest()


def hazirla(kaynak, hedef):
    exe = kaynak / 'Misola Kurulum.exe'
    paket = kaynak / 'Misola.paket'
    with zipfile.ZipFile(paket) as z:
        bas, *liste = z.read('dosyalar.txt').decode().splitlines()
        surum, boy = bas.split('\t')
        adlar = set(z.namelist())
        if (surum != SURUM or len(adlar) != len(liste) + 1 or len(adlar) != len(z.infolist())
                or not {'Misola.exe', 'Kaldir.exe'} <= adlar):
            raise ValueError('Sürüm veya içerik uyuşmuyor')
        adlar.remove('dosyalar.txt')
        toplam = 0
        for satir in liste:
            ad, n, sha = satir.split('\t')
            adlar.remove(ad)
            with z.open(ad) as f:
                if z.getinfo(ad).file_size != int(n) or ozet(f) != sha:
                    raise ValueError(ad)
            toplam += int(n)
            if ad == 'Kaldir.exe' and ozet_dosya(exe) != sha:
                raise ValueError('Kurulum programı bu pakete ait değil')
        if toplam != int(boy):
            raise ValueError('Eksik içerik')
    hedef.mkdir(exist_ok=True)
    isim = f'Misola-{surum}-Windows-x64.zip'
    # Geçici klasör açılmaz: yeni Python onu yalnız açan hesaba verir, içinden taşınan ZIP'i başka hesap açamaz.
    yol, belge = hedef / f'{isim}.yarim', hedef / f'{isim}.sha256.yarim'
    try:
        with zipfile.ZipFile(yol, 'w') as z:
            for dosya in (exe, paket, kaynak / 'Once oku.txt'):
                z.write(dosya, dosya.name)
        with zipfile.ZipFile(yol) as z:
            hata = z.testzip()
            if hata:
                raise ValueError(hata)
        belge.write_text(f'{ozet_dosya(yol)}  {isim}\n', 'ascii')
        yol.replace(hedef / isim)
        belge.replace(hedef / f'{isim}.sha256')
    finally:
        yol.unlink(missing_ok=True)
        belge.unlink(missing_ok=True)
    print(isim, len(liste), 'dosya doğrulandı')


def ozet_dosya(yol):
    with yol.open('rb') as f:
        return ozet(f)


if __name__ == '__main__':
    hazirla(KOK / 'Kurulum', KOK / 'Dagitim')
