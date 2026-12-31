"""Diagnóstico posterior a V16. Requiere Python 3 y senales.csv. Sin backtest nuevo."""
from pathlib import Path
from collections import defaultdict
import csv, sys, hashlib
here=Path(__file__).resolve().parent
f=Path(sys.argv[1]) if len(sys.argv)>1 else here.parent/'MatrixV16_20261229'/'resultado'/'senales.csv'
with f.open(encoding='utf-8-sig') as handle: rows=list(csv.DictReader(handle))
print('senales.csv',hashlib.sha256(f.read_bytes()).hexdigest())
table=[]
for u in ['all','ex']:
 for side in ['call','put']:
    direct=[r for r in rows if r['universo']==u and r['tipo']==side and int(r['S'])]
    assert len(direct)==len(set(r['dia'] for r in direct))
    for level in ['libre','año','ticker','año+ticker']:
        groups=defaultdict(list)
        for r in direct:
            key=(r['dia'][:4] if 'año' in level else '*',r['ticker'] if 'ticker' in level else '*')
            groups[key].append((int(r['vS']),int(r['neto'])))
        observed=0;control=0.;n=0;v=0;keys=[]
        for key,pts in groups.items():
            k=sum(tag for tag,pnl in pts)
            observed-=sum(pnl for tag,pnl in pts if tag)
            control-=k*sum(pnl for tag,pnl in pts)/len(pts)
            if 0<k<len(pts):
                n+=len(pts);v+=k;keys.append('/'.join(key))
        table.append([u,side,level,len(direct),observed,round(control,2),round(observed-control,2),n,v,' '.join(keys)])
        print(*table[-1])
with (here/'composicion.csv').open('w',encoding='utf-8',newline='') as fh:
 w=csv.writer(fh)
 w.writerow(['universo','lado','control','directas','delta_observada','delta_media_azar','ventaja_sobre_azar','operaciones_en_grupos_mixtos','vetadas_en_grupos_mixtos','grupos_mixtos'])
 w.writerows(table)

