from pathlib import Path
import json,time
from lean.container import container
r=Path(__file__).resolve().parent
for w in ['original','recent','replica','extra']:
    ids=json.loads((r.parents[1]/'controles_2_5'/f'{w}-m5-id.json').read_text())
    for attempt in range(50):
        d=container.api_client.post('backtests/orders/read',{**ids,'start':0,'end':100})
        if 'orders' in d:
            (r/f'{w}-orders.json').write_text(json.dumps(d))
            print(w,d.keys(),str(d)[:450],flush=True)
            break
        time.sleep(8)
    else:raise RuntimeError(str(d))

