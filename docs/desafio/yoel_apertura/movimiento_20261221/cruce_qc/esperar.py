from pathlib import Path
from lean.container import container
import json,time,subprocess,sys
r=Path(__file__).resolve().parent
for attempt in range(60):
    h=json.loads((r.parent/'preapertura/ids.json').read_text(encoding='utf-8-sig'))
    if h.get('backtestId'):
        d=container.api_client.get('backtests/read',{k:h[k] for k in ('backtestId','projectId')})['backtest']
        if d.get('error'):raise ValueError(d['error'])
        if d.get('completed') and d.get('runtimeStatistics',{}).get('Archivo QC'):
            break
    time.sleep(10)
else:raise TimeoutError('No se finalizó la evaluación de las 9:25')
subprocess.run([sys.executable,'-B',str(r/'cloud.py')],check=True)

