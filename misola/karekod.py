"""QR, alfanümerik kip, M düzeyi, sürüm 1-10."""
from itertools import groupby

HARF = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:'
# Veri sözcükleri, blok sayısı, blok başına düzeltme sözcükleri
TABLO = [(16, 1, 10), (28, 1, 16), (44, 1, 26), (64, 2, 18), (86, 2, 24),
         (108, 4, 16), (124, 4, 18), (154, 4, 22), (182, 5, 22), (216, 5, 26)]


def _carp(a, b):
    v = 0
    while b:
        if b & 1:
            v ^= a
        a = a << 1 ^ (0x11d if a & 128 else 0)
        b >>= 1
    return v


def _rs(veri, n):
    g, kok = [1], 1
    for _ in range(n):
        g = [x ^ _carp(y, kok) for x, y in zip(g + [0], [0] + g)]
        kok = _carp(kok, 2)
    b = list(veri) + [0] * n
    for i in range(len(veri)):
        a = b[i]
        for j, k in enumerate(g):
            b[i + j] ^= _carp(a, k)
    return b[-n:]


def _bitler(t):
    for v, (boy, sayi, hata) in enumerate(TABLO, 1):
        h = 9 if v < 10 else 11
        if 4 + h + len(t) // 2 * 11 + len(t) % 2 * 6 <= boy * 8:
            break
    else:
        raise ValueError('Kod uzun.')
    b = '0010' + f'{len(t):0{h}b}'
    for i in range(0, len(t), 2):
        x = HARF.index(t[i])
        b += f'{45 * x + HARF.index(t[i + 1]):011b}' if i + 1 < len(t) else f'{x:06b}'
    b += '0' * min(4, boy * 8 - len(b))
    b += '0' * (-len(b) % 8)
    veri = [int(b[i:i + 8], 2) for i in range(0, len(b), 8)]
    veri.extend([0xec, 0x11] * boy)
    blok, i = [], 0
    for j in range(sayi):
        n = boy // sayi + (j >= sayi - boy % sayi)
        blok.append(veri[i:i + n])
        i += n
    d = [a[j] for j in range(max(map(len, blok))) for a in blok if j < len(a)]
    d.extend(x for satir in zip(*(_rs(a, hata) for a in blok)) for x in satir)
    return v, ''.join(f'{x:08b}' for x in d) + '0000000'


def _bilgi(x, polinom, n):
    b = x << n
    for i in range(x.bit_length() - 1, -1, -1):
        if b >> (i + n) & 1:
            b ^= polinom << i
    return x << n | b


def _bicim(a, m):
    n, b = len(a), _bilgi(m, 0x537, 10) ^ 0x5412
    for i in range(15):
        x = 8 if i < 8 else 7 if i == 8 else 14 - i
        y = i if i < 6 else i + 1 if i < 8 else 8
        a[y][x] = a[8 if i < 8 else n - 15 + i][n - i - 1 if i < 8 else 8] = bool(b >> i & 1)
    a[n - 8][8] = True


def _sabit(v):
    n = 17 + v * 4
    a = [[None] * n for _ in range(n)]
    for i in range(n):
        a[i][6] = a[6][i] = i % 2 == 0
    for x, y in ((3, 3), (n - 4, 3), (3, n - 4)):
        for j in range(max(0, y - 4), min(n, y + 5)):
            for i in range(max(0, x - 4), min(n, x + 5)):
                a[j][i] = max(abs(i - x), abs(j - y)) not in (2, 4)
    merkez = [] if v == 1 else [6, n - 7] if v < 7 else [6, n // 2, n - 7]
    for x in merkez:
        for y in merkez:
            if (x, y) in ((6, 6), (6, n - 7), (n - 7, 6)):
                continue
            for j in range(-2, 3):
                for i in range(-2, 3):
                    a[y + j][x + i] = max(abs(i), abs(j)) != 1
    if v >= 7:
        z = _bilgi(v, 0x1f25, 12)
        for i in range(18):
            x, y = n - 11 + i % 3, i // 3
            a[y][x] = a[x][y] = bool(z >> i & 1)
    _bicim(a, 0)
    return a


def _maske(x, y, m):
    p = x * y
    return ((x + y) % 2, y % 2, x % 3, (x + y) % 3, (y // 2 + x // 3) % 2,
            p % 2 + p % 3, (p % 2 + p % 3) % 2, ((x + y) % 2 + p % 3) % 2)[m] == 0


def _ceza(a):
    n = len(a)
    puan = 0
    for satir in [*a, *zip(*a)]:
        d = [len(list(g)) for _, g in groupby(satir)]
        puan += sum(k - 2 for k in d if k >= 5)
        # Kenarın dışı beyaz. Bulucu deseni her ölçekte 1:1:3:1:1.
        if satir[0]:
            d.insert(0, 0)
        if satir[-1]:
            d.append(0)
        d[0] += n
        d[-1] += n
        for i in range(1, len(d) - 5, 2):
            k = d[i]
            if d[i:i + 5] == [k, k, 3 * k, k, k] and min(d[i - 1], d[i + 5]) >= k:
                puan += 40 * ((d[i - 1] >= 4 * k) + (d[i + 5] >= 4 * k))
    for r, t in zip(a, a[1:]):
        puan += 3 * sum(r[i] == r[i + 1] == t[i] == t[i + 1] for i in range(n - 1))
    return puan + 10 * (abs(20 * sum(map(sum, a)) - 10 * n * n) // (n * n))


def matris(yazi: str) -> list[list[bool]]:
    v, b = _bitler(yazi)
    a = _sabit(v)
    n, yer = len(a), []
    for sag in range(n - 1, 0, -2):
        if sag <= 6:
            sag -= 1
        for j in range(n):
            y = n - 1 - j if (sag + 1) & 2 == 0 else j
            for x in (sag, sag - 1):
                if a[y][x] is None:
                    yer.append((x, y))

    def boya(m):
        k = [r[:] for r in a]
        _bicim(k, m)
        for i, (x, y) in enumerate(yer):
            k[y][x] = (b[i] == '1') ^ _maske(x, y, m)
        return k

    return min(map(boya, range(8)), key=_ceza)
