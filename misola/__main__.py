import multiprocessing
import sys

sys.dont_write_bytecode = True
multiprocessing.freeze_support()      # Mac'te kütüphaneler yardımcı süreç açar. Bu satır olmazsa paketteki program yardımcı yerine ikinci bir Misola açar.
if '--sina' in sys.argv:
    from misola.sina import sina
    i = sys.argv.index('--sina')
    sys.exit(sina(*sys.argv[i + 1:i + 3]))
from misola.uygulama import calistir

sys.exit(calistir())
