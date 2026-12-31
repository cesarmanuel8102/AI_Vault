from lote import run
from recoger import descargar
from extraer import pull
from pathlib import Path
import msvcrt
with open('nodo.lock','a+b') as f:
    f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
    run('V16')
    descargar('V16')
    pull('V16')

