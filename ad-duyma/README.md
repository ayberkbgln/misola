# Misola'nın kulağı

Adını duyunca uyanan küçük model. `misola.npz` bu proje için eğitilen karar modeli. Sesi sayılara çeviren iki dosya openWakeWord 0.5.1 sürümünden gelir; depoda durmaz, `indir.py` onları `model/` klasörüne indirir.

| Dosya | İşi |
|---|---|
| `dinle.py` | Canlı dinleyici. `Kulak.ver(ses)` "emin", "supheli" ya da boş döner. |
| `metin.py`, `uret.py` | Eğitim sözlerini yazar ve seslendirir. Seslendirici (Supertonic 3) bu depoda yok. |
| `hizala.py`, `ele.py` | Cümlede adın bittiği yeri bulur, bozuk seslendirmeleri ayıklar. |
| `ozellik.py`, `egit.py` | Yankı, gürültü ve müzik ekler, modeli eğitir. |

Uygulama yalnız `dinle.py`, `ozellik.py` ve `misola.npz` dosyalarını kullanır. Ötekiler modelin nasıl eğitildiğini gösterir.
