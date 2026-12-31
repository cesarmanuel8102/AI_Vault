from pathlib import Path
import subprocess,sys,time
def call(*args):
    subprocess.run([sys.executable,'-B','-X','utf8',*args],check=True)
if __name__=='__main__':
    if not Path('V17.id.json').exists():raise RuntimeError('Requiere ID de la corrida existente')
    for _ in range(220):
        if Path('V17.failed.json').exists():raise RuntimeError('Fallo en QC')
        if Path('V17.qc.json').exists():break
        time.sleep(10)
    else:raise TimeoutError()
    call('recoger.py','V17')
    call('extraer.py')
    call('auditar17.py')

