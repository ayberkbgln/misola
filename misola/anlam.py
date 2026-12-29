"""Yazının anlamı: her yazı 384 sayılık bir yöne çevrilir, anlamca yakın yazıların yönü de yakındır. Bilgisayarda çalışır, internete çıkmaz.
Model: multilingual-e5-small (MIT), `anlam/` klasöründe. Yoksa konu bulma yalnız kelimelerle sürer.
Yönler `veri/anlam.db` içinde durur, yazının kendisi durmaz; silinen notun yönü açılışta atılır."""
import hashlib, sqlite3, threading, time
import numpy as np

from .ayar import KOK, hata_yaz

KLASOR, EN, BOY = KOK / 'anlam', 256, 384              # EN: bakılan en çok parça
OMUR = 120                                             # sn: bu kadar kullanılmayan model bellekten çıkar


def oz(t):
    return hashlib.sha256(t.encode('utf-8', 'surrogatepass')).digest()[:16]


class Anlam:
    def __init__(s, veri, klasor=KLASOR):
        s.klasor, s.k, s.o, s.son = klasor, threading.RLock(), None, 0.
        s.var = (klasor / 'model_int8.onnx').is_file() and (klasor / 'tokenizer.json').is_file()
        s.y, s.yol, s.surum = {}, veri / 'anlam.db', 0  # {öz: yön}
        s.uyan, s.bitti, s.ip, s.istek = threading.Event(), threading.Event(), None, False

    # ---- model

    def _yukle(s):
        import onnxruntime as ort
        ort.disable_telemetry_events()
        from tokenizers import Tokenizer
        a = ort.SessionOptions()
        a.intra_op_num_threads, a.inter_op_num_threads = 2, 1
        a.add_session_config_entry('session.intra_op.allow_spinning', '0')      # boşta işlemci yakmasın
        a.add_session_config_entry('session.x64quantprecision', '1')            # AVX2 işlemcilerde 8 bitlik çarpım taşabiliyor, bu önler
        t = Tokenizer.from_file(str(s.klasor / 'tokenizer.json'))
        t.enable_truncation(EN)
        t.no_padding()
        o = ort.InferenceSession(str(s.klasor / 'model_int8.onnx'), a, providers=['CPUExecutionProvider'])
        s.t, s.girdi, s.o = t, {i.name for i in o.get_inputs()}, o

    def yon(s, yazilar):
        """[yazı] -> (n, 384) birim yönler."""
        with s.k:
            if s.o is None:
                s._yukle()
            s.son = time.monotonic()
            c = np.zeros((len(yazilar), BOY), np.float32)
            for i, y in enumerate(yazilar):             # tek tek: sayıları küçültülmüş model toplu işte komşu yazıdan etkileniyor
                n = np.array([s.t.encode('query: ' + y).ids], np.int64)
                g = dict(input_ids=n, attention_mask=np.ones_like(n), token_type_ids=np.zeros_like(n))
                h = s.o.run(None, {a: b for a, b in g.items() if a in s.girdi})[0][0].mean(0)
                c[i] = h / (np.linalg.norm(h) or 1)
            return c

    def bul(s, yazi, bekle=True):
        """Tek yazının yönü. bekle=False: ekranı bekletmez, model hazır değilse None döner."""
        v = s.y.get(oz(yazi))
        if v is not None or not s.var or not yazi.strip():
            return v
        if not s.k.acquire(blocking=bekle):
            return None
        try:
            return s.yon([yazi])[0] if bekle or s.o is not None else None
        except Exception:                               # bozuk model dosyası not almayı durdurmasın
            hata_yaz()
            s.var = False
            return None
        finally:
            s.k.release()

    # ---- arkada: notların yönleri

    def basla(s, yazilar, mesgul=lambda: False):
        """yazilar(): o anki bütün not ve konu yazıları."""
        if s.var and s.ip is None:
            s.yazilar, s.mesgul = yazilar, mesgul
            s.ip = threading.Thread(target=s._dongu, daemon=True, name='anlam')
            s.ip.start()

    def dur(s):
        s.bitti.set()
        s.uyan.set()
        if s.ip:
            s.ip.join(5)

    def isit(s):
        """Kayıt başladı: not bitene kadar model hazır olsun."""
        s.istek = True
        s.uyan.set()

    def _dongu(s):
        db = None
        while not s.bitti.is_set():
            s.uyan.clear()
            aciliyor = db is None
            try:
                if aciliyor:
                    db = sqlite3.connect(s.yol)
                    db.execute('create table if not exists y (oz blob primary key, v blob) without rowid')
                    s.y = {a: np.frombuffer(b, np.float16).astype(np.float32) for a, b in db.execute('select oz, v from y') if len(b) == 2 * BOY}
                    s.surum += 1
                    ilk = True
                if s.istek:
                    s.istek = False
                    s.bul('ısın')
                T = {oz(t): t for t in s.yazilar() if t.strip()}
                if ilk:
                    eski = [(a,) for a in s.y if a not in T]
                    s.y = {a: b for a, b in s.y.items() if a in T}
                    db.executemany('delete from y where oz=?', eski)
                    db.commit()
                    ilk = False
                yeni = [(a, t) for a, t in T.items() if a not in s.y]
                while yeni and not s.bitti.is_set() and s.var:
                    if s.mesgul():                      # kayıt sürerken işlemci konuşmaya kalsın
                        s.bitti.wait(.5)
                        continue
                    b, yeni = yeni[:8], yeni[8:]
                    V = s.yon([t for _, t in b])
                    s.y.update((a, v) for (a, _), v in zip(b, V))
                    db.executemany('insert or replace into y values (?,?)', [(a, v.astype(np.float16).tobytes()) for (a, _), v in zip(b, V)])
                    db.commit()
                    s.surum += 1
            except sqlite3.DatabaseError as e:
                if db is not None:
                    db.close()
                    db = None
                # SQLite bozuk dosya kodları, Python 3.10 yalnız metni verir.
                kod = getattr(e, 'sqlite_errorcode', 0) & 255
                if aciliyor and (kod in (11, 26) or str(e) in ('database disk image is malformed', 'file is not a database')):
                    try:
                        s.yol.unlink(missing_ok=True)
                    except OSError:
                        hata_yaz()
                s.bitti.wait(.5)
                continue
            except Exception:
                hata_yaz()
                s.var = False
            with s.k:
                if s.o is not None and time.monotonic() - s.son > OMUR:
                    s.o = s.t = None
            s.uyan.wait(30 if s.o is not None else None)
        if db is not None:
            db.close()
