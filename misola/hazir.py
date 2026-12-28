"""Hazır konular: herkesin not aldığı günlük işler. Kullanıcı daha hiç konu açmamışken de Misola öneri yapabilsin diye.
Konu, kullanıcı öneriye basınca ya da not açıkça oraya aitse açılır. `anlam/konular.npz` testler/konu_egit.py ile öğretilir."""
import re, zlib
import numpy as np

from .anlam import BOY, KLASOR
from .defter import kat

KONU = {a: dict(zip(('tr', 'en', 'de', 'es', 'fr'), b.split('|'))) for a, b in dict(
    alisveris='Alışveriş|Shopping|Einkauf|Compras|Courses', ev='Ev|Home|Zuhause|Casa|Maison', araba='Araba|Car|Auto|Coche|Voiture',
    saglik='Sağlık|Health|Gesundheit|Salud|Santé', okul='Okul|School|Schule|Estudios|École', para='Para|Money|Finanzen|Dinero|Argent',
    yemek='Yemek|Food|Kochen|Cocina|Cuisine', seyahat='Seyahat|Travel|Reisen|Viajes|Voyages', aile='Aile ve arkadaşlar|Family and friends|Familie und Freunde|Familia y amigos|Famille et amis',
    bahce='Bahçe|Garden|Garten|Jardín|Jardin', spor='Spor|Sport|Sport|Deporte|Sport', kultur='Film ve kitap|Film and books|Filme und Bücher|Cine y libros|Films et livres',
    hayvan='Evcil hayvan|Pets|Haustiere|Mascotas|Animaux', teknoloji='Teknoloji|Tech|Technik|Tecnología|Technologie').items()}
KONU['is'] = dict(tr='İş', en='Work', de='Arbeit', es='Trabajo', fr='Travail')
KONU['fikir'] = dict(tr='Fikirler', en='Ideas', de='Ideen', es='Ideas', fr='Idées')
# Kullanıcının kendi açtığı konu başka adla da olsa aynı konudur
ES = dict(alisveris='market pazar alinacaklar groceries lista', ev='evim house haus wohnung hogar', araba='otomobil arac arabam auto', okul='ders dersler universite university',
          para='butce faturalar budget finance', yemek='tarif tarifler mutfak recipes rezepte recetas recettes', seyahat='tatil gezi trip urlaub vacaciones vacances', aile='aile arkadaslar family familie familia famille',
          bahce='bitkiler cicekler plants pflanzen plantas plantes', spor='antrenman fitness gym training', kultur='film filmler dizi kitap kitaplar muzik books movies', hayvan='kedi kopek kedim kopegim cat dog katze hund', teknoloji='bilgisayar telefon internet computer')
ES['is'] = 'isler ofis office buro job'
ES['fikir'] = 'fikir fikirlerim projeler projelerim idea idee projects projekte proyectos projets'
SAY = 8192


def izler(metin):
    """Kelimelerin baş harfleri, SAY gözden birine düşer. Anlam yakınlığının kaçırdığı 'silecek', 'egzoz' gibi sözleri bunlar yakalar."""
    return sorted({zlib.crc32((str(n) + w[:n]).encode()) % SAY for w in re.findall(r'[^\W\d_]+', kat(metin)) if len(w) >= 3 for n in (4, 6)})


class Hazir:
    def __init__(s, klasor=KLASOR):
        s.ad = {kat(b): a for a, d in KONU.items() for b in d.values()} | {b: a for a, d in ES.items() for b in d.split()}
        try:
            z = np.load(klasor / 'konular.npz')
            s.W, s.b, s.K, s.orta, s.sira = z['W'], z['b'], z['K'].astype(np.float32), z['orta'], [str(a) for a in z['ad']]
            if sorted(s.sira) != sorted([*KONU, 'yok']) or not s.pay(np.ones(BOY), 'deneme').sum() > .99:
                raise ValueError('konular.npz bu sürümün değil')
        except Exception:                               # dosya yok ya da bozuk: yalnız kullanıcının kendi konuları
            s.W = None

    def pay(s, v, metin):
        """Notun her hazır konuya ait olma olasılığı, s.sira sırasıyla."""
        v, i = v - s.orta, izler(metin)
        z = v / (np.linalg.norm(v) + 1e-9) @ s.W + s.b + s.K[i].sum(0) / max(1, len(i)) ** .5
        z = np.exp(z - z.max())
        return z / z.sum()

    def puan(s, v, metin=''):
        """v: yazının yönü. Dönen: [(anahtar, olasılık)] en iyiden başlayarak. 'yok' hiçbirine benzemiyor demek."""
        return [] if s.W is None or v is None else sorted(zip(s.sira, s.pay(v, metin).tolist()), key=lambda q: -q[1])
