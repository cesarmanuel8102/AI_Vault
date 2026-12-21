from decimal import Decimal as D
from pathlib import Path
import csv
r=Path(__file__).resolve().parent
rows=list(csv.DictReader((r/'posiciones.csv').open(encoding='utf-8-sig')))
out=[]
for g in ('ETF','TOP50'):
    by_arm={}
    for a in ('break','retest'):
        selected=[t for t in rows if t['grupo']==g and t['brazo']==a]
        if not selected:break
        by_arm[a]={(t['contrato'].split()[0],t['entrada_utc'][:10],t['contrato'].split()[1][6]):D(t['neto']) for t in selected}
        assert len(by_arm[a])==len(selected)
    if len(by_arm)!=2:continue
    a,b=by_arm['break'],by_arm['retest']
    for tag,keys in [('ambas',set(a)&set(b)),('solo_ruptura',set(a)-set(b)),('solo_retesteo',set(b)-set(a))]:
        x=sum(a.get(k,0) for k in keys);y=sum(b.get(k,0) for k in keys)
        out.append(dict(grupo=g,clase=tag,n=len(keys),ruptura_neto=x,retesteo_neto=y,cambio=y-x))
for row in out:print(row)
if out:
    with (r/'atribucion.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)

