"""Análisis descriptivo posterior a V15. Python 3.11, sin dependencias."""
from pathlib import Path
import csv, sys, itertools, statistics
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'V15'/'resultado'
rows=list(csv.DictReader((base/'mensual.csv').read_text(encoding='utf-8-sig').splitlines()))
def key(s):
    return ''.join(c for c in 'RQAP' if c in s) or 'V14-E'
for u,cost in itertools.product(('all','ex'),('neto','estres')):
    values={(x['mes'],x['metodo']):float(x[cost]) for x in rows if x['muestra']==u}
    months=sorted(set(m for m,k in values))
    assert len(months)==36
    def v(s,m=None):
        return values[m,key(s)] if m else sum(values[b,key(s)] for b in months)
    print(u,cost,'RQAP vs V14-E',v('RQAP')-v(''))
    total=0
    for c in 'RQAP':
        margins=[]
        for order in itertools.permutations('RQAP'):
            prefix=order[:order.index(c)]
            margins.append(v((*prefix,c))-v(prefix))
        avg=statistics.mean(margins)
        total+=avg
        print(c,'Shapley',round(avg,2),'min',min(margins),'max',max(margins),'mejora en',sum(x>0 for x in margins),'de 24 ordenaciones')
    assert abs(total-(v('RQAP')-v('')))<1e-6
    for s in ('','Q','R','RQ'):
        inter=[v(s+'AP',m)-v(s+'A',m)-v(s+'P',m)+v(s,m) for m in months]
        print('Interaccion AP sobre',key(s),sum(inter),'por año',[sum(inter[i:i+12]) for i in (0,12,24)],'meses +/-',sum(x>0 for x in inter),sum(x<0 for x in inter),'sin mejor mes',sum(inter)-max(inter))

