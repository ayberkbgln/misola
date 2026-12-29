"""İşletim sistemine bağlı her şey burada durur, programın geri kalanı hangi bilgisayarda olduğunu bilmez."""
import sys

MAC = sys.platform == 'darwin'
if MAC:
    from .mac import *
else:
    from .windows import *
