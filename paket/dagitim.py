"""Tek kurulum dosyasını çalıştırmadan doğrula, dağıtım kopyasını ve özetini yaz."""
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path, PureWindowsPath

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
from misola import SURUM
from paket.paketle import icerik

AD = 'Misola-Kurulum.exe'


def ozet(f):
    h = hashlib.sha256()
    while parca := f.read(4 << 20):
        h.update(parca)
    return h.hexdigest()


def ozet_dosya(yol):
    with yol.open('rb') as f:
        return ozet(f)


def kaynaklar(exe, hedef, kurucu):
    # ReflectionOnlyLoadFrom giriş noktasını çalıştırmaz. İkinci işlem kapanınca exe kilidi kalkar.
    komut = r"""
$ErrorActionPreference = 'Stop'
$a = [Reflection.Assembly]::ReflectionOnlyLoadFrom($env:DOSYA)
$v = [Diagnostics.FileVersionInfo]::GetVersionInfo($env:DOSYA)
if ($a.GetName().Version.ToString() -ne $env:SURUM -or $v.FileVersion -ne $env:SURUM -or $v.ProductName -ne 'Misola') {throw 'surum'}
$adlar = @('misola.ico','yazi.txt')
if ($env:KURUCU -eq '1') {$adlar += 'Misola.paket','indirilecek.txt'}
if (Compare-Object $adlar $a.GetManifestResourceNames() -CaseSensitive) {throw 'kaynak'}
foreach ($ad in $adlar) {
    $s = $a.GetManifestResourceStream($ad)
    if (!$s.Length) {throw $ad}
    $f = [IO.File]::Create((Join-Path $env:CIKTI $ad))
    try {$s.CopyTo($f)} finally {$f.Dispose(); $s.Dispose()}
}
"""
    ortam = dict(os.environ, DOSYA=str(exe.resolve()), CIKTI=str(hedef.resolve()), SURUM=SURUM + '.0', KURUCU=str(int(kurucu)))
    p = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', komut], env=ortam, capture_output=True)
    if p.returncode:
        raise ValueError(f'Sürüm veya gömülü kaynak hatası: {exe.name}. {p.stderr.decode(errors="replace")}')


def dogrula(exe, d):
    kaynaklar(exe, d, True)
    with zipfile.ZipFile(d / 'Misola.paket') as z:
        adlar = z.namelist()
        if len({a.lower() for a in adlar}) != len(adlar) or not {'Misola.exe', 'Kaldir.exe', 'dosyalar.txt'} <= set(adlar):
            raise ValueError('Eksik veya yinelenen dosya')
        bas, *liste = z.read('dosyalar.txt').decode().splitlines()
        surum, boy = bas.split('\t')
        if surum != SURUM or len(adlar) != len(liste) + 1:
            raise ValueError('Sürüm veya içerik uyuşmuyor')
        boylar = {}
        for satir in liste:
            ad, n, sha = satir.split('\t')
            if (ad in boylar or ad == 'dosyalar.txt' or ad not in adlar or PureWindowsPath(ad).anchor
                    or '\\' in ad or ':' in ad or any(q in ('', '.', '..') for q in ad.split('/'))):
                raise ValueError(ad)
            with z.open(ad) as f:
                if z.getinfo(ad).file_size != int(n) or ozet(f) != sha:
                    raise ValueError(ad)
            boylar[ad] = int(n)
        if sum(boylar.values()) != int(boy):
            raise ValueError('Toplam boy uyuşmuyor')
        icerik(boylar, (d / 'indirilecek.txt').read_text('utf-8'))
        (d / 'Kaldir.exe').write_bytes(z.read('Kaldir.exe'))
    alt = d / 'kaldir'
    alt.mkdir()
    kaynaklar(d / 'Kaldir.exe', alt, False)
    for ad in ('yazi.txt', 'misola.ico'):
        if ozet_dosya(alt / ad) != ozet_dosya(d / ad):
            raise ValueError('Kaldırıcı bu kuruluma ait değil')
    return len(liste)


def hazirla(kaynak, hedef):
    exe = kaynak / AD
    with tempfile.TemporaryDirectory(dir=kaynak) as d:
        sayi = dogrula(exe, Path(d))
    hedef.mkdir(parents=True, exist_ok=True)
    # Kopya hedef klasörün erişim izinlerini alır.
    yol, belge = hedef / f'{AD}.yarim', hedef / f'{AD}.sha256.yarim'
    try:
        shutil.copyfile(exe, yol)
        belge.write_text(f'{ozet_dosya(yol)}  {AD}\n', 'ascii')
        yol.replace(hedef / AD)
        belge.replace(hedef / f'{AD}.sha256')
    finally:
        yol.unlink(missing_ok=True)
        belge.unlink(missing_ok=True)
    print(AD, sayi, 'dosya doğrulandı')


if __name__ == '__main__':
    hazirla(KOK / 'Kurulum', KOK / 'Dagitim')
