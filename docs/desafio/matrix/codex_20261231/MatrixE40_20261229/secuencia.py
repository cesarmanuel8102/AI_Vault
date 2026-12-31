from pathlib import Path
from time import sleep
from subprocess import run
import sys,msvcrt
from datetime import datetime
def call(*args):
 print(datetime.now().isoformat(),args,flush=True)
 run([sys.executable,'-B','-X','utf8','-u',*args],check=True)
with open('secuencia.lock','a+b') as lock:
 lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 for _ in range(180):
    if Path('CINTA.qc.json').exists():break
    if Path('CINTA.failed.json').exists():raise RuntimeError('Error CINTA')
    sleep(9)
 else:raise TimeoutError('CINTA')
 call('construir.py')
 call('lote.py','E40')
 if not Path('E40.qc.json').exists():raise RuntimeError('Error E40')
 call('recoger.py','E40')
 call('extraer.py')
 if Path('auditar.py').exists():call('auditar.py')

