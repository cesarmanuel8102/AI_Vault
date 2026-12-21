from pathlib import Path
from datetime import datetime
from collections import defaultdict
import json,csv
r=Path(__file__).resolve().parent
archive=r.parents[1]/'controles_2_5'
rows=[]; legs=[]
for w in ['extra','replica','original','recent']:
    bt=json.loads((archive/f'{w}-m5.json').read_text())
    book=json.loads((archive/f'{w}-m5-trace.json').read_text())['BOOK']
    live={}
    for oid,c,t,q,px,b,a,bs,az,cap in sorted(book):
        if q>0:
            assert c not in live
            i=len(rows)
            trades=[u for u in bt['totalPerformance']['closedTrades'] if oid in u['orderIds']]
            assert sum(x['quantity'] for x in trades)==q
            rows.append(dict(i=i,w=w,c=c,orders=[],net=sum(x['profitLoss']-x['totalFees'] for x in trades),fees=sum(x['totalFees'] for x in trades),qc=bt['backtestId']))
            live[c]=[i,q]
        i,remain=live[c]
        rows[i]['orders'].append([t[:19],q])
        legs.append(dict(i=i,oid=oid,t=t,q=q,px=px,b=b,a=a,bs=bs,az=az,cap=cap))
        if q<0:
            live[c][1]+=q
            if not live[c][1]:del live[c]
    assert not live
assert len(rows)==61 and len(legs)==165
(r/'signals.json').write_text(json.dumps(rows,indent=1))
with (r/'archive.csv').open('w',newline='') as f:
    out=csv.DictWriter(f,fieldnames=legs[0]);out.writeheader();out.writerows(legs)
(r/'schedule.py').write_text('SIGNALS = '+repr([[v['i'],v['c'],v['orders']] for v in rows]))

