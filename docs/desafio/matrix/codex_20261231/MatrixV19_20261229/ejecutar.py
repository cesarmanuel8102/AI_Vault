from pathlib import Path
import subprocess,sys,time
def call(*args):
    subprocess.run([sys.executable,'-B','-X','utf8',*args],check=True)
if __name__=='__main__':
    if not Path('V19.id.json').exists():raise RuntimeError('Requiere ID de la corrida existente')
    for _ in range(220):
        if Path('V19.failed.json').exists():raise RuntimeError('Fallo en QC')
        if Path('V19.qc.json').exists():break
        time.sleep(10)
    else:raise TimeoutError()
    call('recoger.py','V19')
    call('extraer.py')
    call('auditar19.py')


