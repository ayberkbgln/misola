"""Bilgisayarın eşitleme biçimini telefonunkiyle karşılaştırmak için. mobil/cekirdek/testler/esit.test.ts çağırır.
capraz.py: sabit örneği yazar. capraz.py uret: yeni şifreli örnekler. capraz.py oku < telefon.json: telefonun yazdıklarını açar."""
import json, sys
from pathlib import Path
from unittest.mock import patch

kok = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(kok))
from misola import esit as E
from misola.karekod import matris

ornek = kok / 'mobil/cekirdek/testler/referans/capraz.json'
HAM, KASA, AD = bytes(range(16)), '0123456789abcdef01234567', 'pc-123abc/00000001-000102030405'
SID, K = bytes(range(8)), bytes(range(32))
V = {'pc-123abc': 1}
L = [dict(id='abcdef0123456789abcd', tarih='2026-12-29T23:12:45+03:00', cakisma=None, metin='Kış, öğle ve çay ☕', mv=V, mz=100, mc='pc-123abc', konu='Günlük', renk='#A9C8FF',
          sil=0, sg={}, yv=V, yz=100, yc='pc-123abc', dalga=[0, 22, 100], sure=1.25, kaynak='ses')]


class Tut:
    """Yazılanı elde tutan sahte yer."""
    def __init__(s, L=()):
        s.L = []
        for ad, b in L:
            s.yaz(ad, b)

    def yaz(s, ad, b):
        s.L.append((type('D', (), dict(ad=ad, kimlik=ad, boy=len(b), an=''))(), b))

    def liste(s): return [d for d, _ in s.L]
    def oku(s, d, en): return next(b for q, b in s.L if q is d)


def uret():
    y = Tut()
    E.cevapla(y, KASA, HAM, SID, K)
    iv = bytes(range(12))
    dene = iv + E._sifre(HAM, KASA).encrypt(iv, b'misola', KASA.encode())
    return dict(kasa=KASA, anahtar=E.anahtar_yaz(HAM), ad=AD, b=E._paket(HAM, KASA, AD, L).hex(), notlar=L, kasaDosyasi=json.dumps(dict(surum=1, kasa=KASA, dene=dene.hex())),
                kodA=E.kod_a(HAM), cevapAd=y.L[0][0].ad, cevap=y.L[0][1].decode(), matris=[''.join('01'[v] for v in s) for s in matris(E.kod_a(HAM))])


def oku(o):
    assert E._coz(HAM, KASA, o['ad'], bytes.fromhex(o['b'])) == L
    kasa = o['kasaDosyasi'].encode()                    # telefon kasasına kendi kimliğini üretir
    assert E._dene(kasa, HAM) == json.loads(kasa)['kasa']
    assert E.kod_oku(o['kodA']) == ('A', HAM)
    tur, sid, k = E.kod_oku(o['kodB'])
    b = E.KodB()
    b.sid, b.k = sid, k
    assert tur == 'B' and b.dene(Tut([(o['cevapAd'], o['cevap'].encode())])) == HAM
    print('tamam')


if __name__ == '__main__':
    if sys.argv[1:] == ['oku']:
        oku(json.load(sys.stdin))
    elif sys.argv[1:] == ['uret']:
        print(json.dumps(uret()))
    else:
        with patch('misola.esit.secrets.token_bytes', lambda n: bytes(range(n))):
            ornek.write_text(json.dumps(uret(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
