"""Modelleri sabit sürümden indirir, SHA-256 ile doğrular. Kullanım: ortam\\Scripts\\python indir.py
Yarıda kalırsa yeniden çalıştır, inmiş dosyaları bir daha indirmez."""
import hashlib, sys, urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
HF = 'https://huggingface.co'
KUCUK = f'{HF}/Systran/faster-whisper-small/resolve/536b0662742c02347bc0e980a01041f333bce120'
TURBO = f'{HF}/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'
ANLAM = f'{HF}/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78'
KULAK = 'https://github.com/dscripka/openWakeWord/releases/download/v0.5.1'
DOSYALAR = [
    ('motor/modeller/whisper-small/config.json', f'{KUCUK}/config.json', 'b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828', 2370),
    ('motor/modeller/whisper-small/model.bin', f'{KUCUK}/model.bin', '3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671', 483546902),
    ('motor/modeller/whisper-small/tokenizer.json', f'{KUCUK}/tokenizer.json', 'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab', 2203239),
    ('motor/modeller/whisper-small/vocabulary.txt', f'{KUCUK}/vocabulary.txt', '34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913', 459861),
    ('motor/modeller/whisper-turbo/config.json', f'{TURBO}/config.json', 'b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e', 2263),
    ('motor/modeller/whisper-turbo/model.bin', f'{TURBO}/model.bin', 'e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da', 1617884929),
    ('motor/modeller/whisper-turbo/preprocessor_config.json', f'{TURBO}/preprocessor_config.json', '7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711', 340),
    ('motor/modeller/whisper-turbo/tokenizer.json', f'{TURBO}/tokenizer.json', '297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd', 2710337),
    ('motor/modeller/whisper-turbo/vocabulary.json', f'{TURBO}/vocabulary.json', 'c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1', 1068114),
    ('anlam/model_int8.onnx', f'{ANLAM}/onnx/model_int8.onnx', '4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c', 118054593),
    ('anlam/tokenizer.json', f'{ANLAM}/tokenizer.json', '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39', 17082730),
    ('ad-duyma/model/embedding_model.onnx', f'{KULAK}/embedding_model.onnx', '70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f', 1326578),
    ('ad-duyma/model/melspectrogram.onnx', f'{KULAK}/melspectrogram.onnx', 'ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f', 1087958),
]


CUBLAS = '12.9.2.10'
TEKER = f'nvidia_cublas_cu12-{CUBLAS}-py3-none-win_amd64.whl'
ARSIV = ('@cublas.whl', 553162896, '623f43027d40d44ceadf0043f002bd25cf353e8f13ce90b9a87057019f560661', 'kart',
         f'https://files.pythonhosted.org/packages/20/e2/fc9a0e985249d873150276d5afb02e39a66817fedbf1a385724393e505ed/{TEKER}')
# Boylar ve özetler tekerin kendi RECORD kaydından. Yalnız ekran kartı varken gereken iki dosya; cudnn ve nvblas hiç yüklenmiyor.
DLL = [
    ('cublas64_12.dll', 102518272, '52ce5ba0ec5327d39be6021f0f9362d2ed4d64d7206f9b5afc06398d827b8e82'),
    ('cublasLt64_12.dll', 668673536, '71705a7cf0923f4ab034d0d2620bbfc989ff669ac3d79f868b7a7c597ca559c5'),
]


def indirilecek():
    for yer, adres, sha, boy in DOSYALAR:
        kosul = 'buyuk' if '/whisper-turbo/' in yer else 'hep'
        yield '_internal/' + yer, boy, sha, kosul, adres
    yield ARSIV
    for ad, boy, sha in DLL:
        yer = 'nvidia/cublas/bin/' + ad
        yield '_internal/motor/' + yer, boy, sha, 'kart', f'{ARSIV[0]}!{yer}'


def ozet(y):
    h = hashlib.sha256()
    with y.open('rb') as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def indir(yer, adres, beklenen, boy):
    hedef = KOK / yer
    if hedef.is_file() and hedef.stat().st_size == boy and ozet(hedef) == beklenen:
        return 'hazır'
    hedef.parent.mkdir(parents=True, exist_ok=True)
    yarim = hedef.with_name(hedef.name + '.yarim')
    with urllib.request.urlopen(adres, timeout=60) as r, yarim.open('wb') as f:
        while b := r.read(1 << 20):
            f.write(b)
    if yarim.stat().st_size != boy or ozet(yarim) != beklenen:
        yarim.unlink()
        raise OSError(f'Dosya beklenenle aynı değil: {yer}')
    yarim.replace(hedef)
    return 'indi'


if __name__ == '__main__':
    for d in DOSYALAR:
        print(d[0], '...', end=' ', flush=True)
        try:
            print(indir(*d), flush=True)
        except OSError as e:
            sys.exit(f'olmadı: {e}\nYeniden çalıştırırsan kaldığı dosyadan sürer.')
