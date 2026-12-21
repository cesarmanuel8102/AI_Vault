from pathlib import Path
import json
from lean.container import container
r=Path(__file__).resolve().parent
for row in json.loads((r/'corridas_qc.json').read_text(encoding='utf8')):
    ids={k:row[k] for k in ('projectId','backtestId')}
    data=container.api_client.get('backtests/read',ids)['backtest']
    assert data['completed'] and data['backtestId']==ids['backtestId'] and not data['error']
    (r/row['serie']/(row['brazo']+'.json')).write_text(json.dumps(data),encoding='utf8')

