import sys

sys.dont_write_bytecode = True
if '--sina' in sys.argv:
    from misola.sina import sina
    i = sys.argv.index('--sina')
    sys.exit(sina(*sys.argv[i + 1:i + 3]))
from misola.uygulama import calistir

sys.exit(calistir())
