"""Kodlayıcının tablolarını, maske ve alan hesabını kullanmadan geri oku."""
import json, unittest
from pathlib import Path
from ortak import GECICI
from misola.karekod import matris

VERI = Path(__file__).parent / 'veri'
BLOK = [([16], 10), ([28], 16), ([44], 26), ([32, 32], 18), ([43, 43], 24),
        ([27] * 4, 16), ([31] * 4, 18), ([38, 38, 39, 39], 22),
        ([36, 36, 36, 37, 37], 22), ([43, 43, 43, 43, 44], 26)]
BICIM = [0x5412, 0x5125, 0x5e7c, 0x5b4b, 0x45f9, 0x40ce, 0x4f97, 0x4aa0]


def oku(a):
    n = len(a)
    v = (n - 17) // 4
    assert all(len(r) == n and all(type(x) is bool for x in r) for r in a)
    ilk = a[8][:6] + a[8][7:9] + [a[i][8] for i in (7, 5, 4, 3, 2, 1, 0)]
    ikinci = [a[i][8] for i in range(n - 1, n - 8, -1)] + a[8][-8:]
    assert ilk == ikinci and a[n - 8][8]
    m = BICIM.index(int(''.join(str(int(x)) for x in ilk), 2))
    sabit = set()
    def alan(x, y, w, h):
        sabit.update((i, j) for i in range(x, x + w) for j in range(y, y + h))
    alan(0, 0, 9, 9)
    alan(0, n - 8, 9, 8)
    alan(n - 8, 0, 8, 9)
    alan(6, 0, 1, n)
    alan(0, 6, n, 1)
    if v >= 2:
        alan(n - 9, n - 9, 5, 5)
    if v >= 7:
        alan(0, n - 11, 6, 3)
        alan(n - 11, 0, 3, 6)
        for x, y in [(6, n // 2), (n // 2, 6), (n // 2, n // 2), (n // 2, n - 7), (n - 7, n // 2)]:
            alan(x - 2, y - 2, 5, 5)
        for z in (a, list(zip(*a))):
            assert sum(z[i][j + n - 11] << (3 * i + j) for i in range(6) for j in range(3)) == (
                0x07c94, 0x085bc, 0x09a99, 0x0a4d3)[v - 7]
    bit = ''
    sutun = [i for i in reversed(range(n)) if i != 6]
    for j in range(0, n - 1, 2):
        for y in (range(n) if j % 4 else reversed(range(n))):
            for x in sutun[j:j + 2]:
                if (x, y) in sabit:
                    continue
                p = x * y
                degis = [(x + y) % 2 == 0, y % 2 == 0, x % 3 == 0, (x + y) % 3 == 0,
                         (x % 6 < 3) == (y % 4 < 2), p % 6 == 0, p % 6 in (0, 1, 2),
                         (x + y) % 2 == (p % 3 == 1)][m]
                bit += str(int(a[y][x] != degis))
    boy, h = BLOK[v - 1]
    toplam = sum(boy) + h * len(boy)
    assert bit[8 * toplam:] == ('0000000' if 2 <= v <= 6 else '')
    ham = bytes(int(bit[i:i + 8], 2) for i in range(0, toplam * 8, 8))
    it, blok = iter(ham), [[] for _ in boy]
    for i in range(max(boy)):
        for k, b in zip(boy, blok):
            if i < k:
                b.append(next(it))
    us = [1]
    for _ in range(254):
        x = us[-1] * 2
        us.append(x if x < 256 else x ^ 285)
    log = {x: i for i, x in enumerate(us)}
    for i, b in enumerate(blok):
        for j in range(h):
            r = 0
            for x in b + list(ham[sum(boy) + i::len(boy)]):
                r = x ^ (us[(log[r] + j) % 255] if r else 0)
            assert r == 0, (v, i, j)
    veri = ''.join(f'{x:08b}' for b in blok for x in b)
    def al(k):
        nonlocal veri
        x, veri = veri[:k], veri[k:]
        return int(x, 2)
    assert al(4) == 2
    l = al(9 if v < 10 else 11)
    abc = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:'
    t = ''.join(abc[x] for _ in range(l // 2) for x in divmod(al(11), 45))
    return t + (abc[al(6)] if l % 2 else ''), ham


def ornekler():
    e = json.loads((VERI / 'esit_ornek.json').read_text('utf8'))
    return [dict(yazi=t, matris=[''.join(str(int(x)) for x in r) for r in matris(t)])
            for t in ('HELLO WORLD', 'MISOLA', e['kod_a'], e['kod_b'], '1234567890' * 18, 'ABC' * 103)]


class T(unittest.TestCase):
    def test_bilinen(s):
        t, b = oku(matris('HELLO WORLD'))
        s.assertEqual(t, 'HELLO WORLD')
        s.assertEqual(b, bytes.fromhex('20 5B 0B 78 D1 72 DC 4D 43 40 EC 11 EC 11 EC 11 C4 23 27 77 EB D7 E7 E2 5D 17'))

    def test_surumler(s):
        for v, n in enumerate((20, 38, 61, 90, 122, 154, 178, 221, 262, 311), 1):
            for k in (n - 1, n):
                t = (' ABC01234$%*+-./:' * 20)[:k]
                a = matris(t)
                s.assertEqual(len(a), 17 + 4 * v)
                s.assertEqual(oku(a)[0], t)

    def test_gecersiz(s):
        for t in ('A' * 312, 'abc', 'Ğ'):
            s.assertRaises(ValueError, matris, t)

    def test_ornekler(s):
        s.assertEqual(json.loads((VERI / 'karekod.json').read_text('utf8')), ornekler())
        for o in ornekler():
            s.assertEqual(oku(matris(o['yazi']))[0], o['yazi'])


if __name__ == '__main__':
    unittest.main()
