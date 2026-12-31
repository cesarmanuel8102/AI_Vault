from pathlib import Path
from csv import DictReader
from itertools import accumulate
import hashlib,sys
f=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'MatrixV16_20261229'/'resultado'/'senales.csv'
assert hashlib.sha256(f.read_bytes()).hexdigest()=='ab51a4cfc8d581514c2c7a429953982d8e0302bb40173b2330bcb9cdd745c0a3'
data=list(DictReader(f.open(encoding='utf-8-sig')))
for u in ['all','ex']:
    rows=sorted((r for r in data if r['universo']==u),key=lambda r:r['dia'])
    assert len(rows)==len(set(r['dia'] for r in rows))
    for group in ['call','put','rescate']:
        sub=[r for r in rows if (r['tipo'] if int(r['S']) else 'rescate')==group]
        for flag in ['0','1']:
            p=[int(r['neto']) for r in sub if r['vS']==flag]
            print(u,group,flag,'N',len(p),'Pérdidas',sum(i<0 for i in p),'Neto',sum(p),'Media',round(sum(p)/len(p),2))
    tests={'base':lambda r:False,'solo_calls':lambda r:r['tipo']=='call' and int(r['S']),'solo_rescates':lambda r:not int(r['S'])}
    for key,test in tests.items():
        keep=[r for r in rows if not(test(r) and int(r['vS']))]
        p=[int(r['neto']) for r in keep]
        nav=list(accumulate(p,initial=10000))
        dd=min(v-max(nav[:j+1]) for j,v in enumerate(nav))
        print(u,key,len(p),'neto',sum(p),'peor',min(p),'dd',dd,'estrés',sum(float(r['estres']) for r in keep))

