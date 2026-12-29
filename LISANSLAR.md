# Başkalarından gelen parçalar / Third-party parts

Misola'nın kendi kodu [LICENSE](LICENSE) dosyasındaki koşullara bağlı. Aşağıdakiler kendi lisanslarıyla gelir ve o koşullara girmez.

Misola's own code is covered by [LICENSE](LICENSE). The parts below keep their own licenses.

| Parça / Part | Lisans / License | Nerede / Where |
|---|---|---|
| [Geologica](https://github.com/monokromskriftforlag/geologisk), [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) | SIL OFL 1.1 | `yazitipi` |
| [faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small), [faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) | MIT | `indir.py` |
| [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), [ONNX](https://huggingface.co/Xenova/multilingual-e5-small) | MIT | `indir.py` |
| [openWakeWord](https://github.com/dscripka/openWakeWord/blob/v0.5.1/README.md#license) 0.5.1, iki ses dosyası / two audio models | Proje sayfası hazır modelleri için CC BY-NC-SA 4.0 yazıyor; `embedding_model.onnx` [Google'ın Apache-2.0 lisanslı modelinden](https://tfhub.dev/google/speech_embedding/1) uyarlanmış. Değiştirilmeden, ücretsiz dağıtılır / The project page lists CC BY-NC-SA 4.0 for its pre-trained models; `embedding_model.onnx` is adapted from Google's Apache-2.0 model. Distributed unmodified and free of charge | `indir.py` |
| [Python](https://docs.python.org/3/license.html) | PSF-2.0 | Kurulum dosyaları; Mac'te [python-build-standalone](https://github.com/astral-sh/python-build-standalone) derlemesi / Installers; the Mac one uses the python-build-standalone build |
| PySide6 (Qt for Python) | LGPL-3.0 | `requirements.txt` |
| faster-whisper, CTranslate2, ONNX Runtime, sounddevice | MIT | `requirements.txt` |
| tokenizers | Apache-2.0 | `requirements.txt` |
| cryptography | Apache-2.0 / BSD-3-Clause | `requirements.txt` |
| NumPy | BSD-3-Clause | `requirements.txt` |
| [PyWinRT](https://github.com/pywinrt/pywinrt) | MIT | `requirements.txt` |
| [SoundFile](https://github.com/bastibe/python-soundfile) | BSD-3-Clause | `requirements.txt` |
| [libsndfile](https://github.com/libsndfile/libsndfile) | LGPL-2.1-or-later | SoundFile |
| [Ogg](https://xiph.org/ogg/), [Opus](https://opus-codec.org/license/) | BSD | libsndfile |
| [NVIDIA cuBLAS 12.9.2.10](https://pypi.org/project/nvidia-cublas-cu12/12.9.2.10/) | [NVIDIA CUDA Toolkit EULA](https://docs.nvidia.com/cuda/eula/index.html) | [nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl](https://files.pythonhosted.org/packages/20/e2/fc9a0e985249d873150276d5afb02e39a66817fedbf1a385724393e505ed/nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl) |

CTranslate2'nin paketindeki küçük `cudnn64_9.dll` yükleyicisi de NVIDIA lisansıyla gelir. Kurucu cuBLAS arşivini yalnız NVIDIA kartı varsa indirir. Microsoft Store paketinde cuBLAS'ın iki dosyası (`cublas64_12.dll`, `cublasLt64_12.dll`) ve modeller hazır gelir. Paketlerin sağladığı lisans dosyaları `_internal/lisanslar` içindedir. PyAV kaynak ortamında faster-whisper bağımlılığı olarak kurulabilir. Misola kurulumuna dahil edilmez.

The small `cudnn64_9.dll` loader inside the CTranslate2 package is also under NVIDIA's license. The installer downloads cuBLAS only on NVIDIA systems. The Microsoft Store package already contains two cuBLAS files (`cublas64_12.dll`, `cublasLt64_12.dll`) and the models. See `_internal/lisanslar` for license files provided by the packages. PyAV may be installed as a dependency of faster-whisper in the source environment. It is excluded from the Misola installer.
