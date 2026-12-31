from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
p=Path('resultado')/tag;p.mkdir(exist_ok=True,parents=True)
ref=Path(r'D:\MatrixDiscoveryV23_NVDA_20261230')/'resultado'/tag
rid=js(tag+'.id.json');qc=js(tag+'.qc.json');rt=qc['runtimeStatistics']
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert all(rid[k]==qc[k] for k in ['backtestId','projectId'])
assert rid['protocol']==sha('PROTOCOLO.md')=='26484cb3d287ff065c83781299b2e29592d3258afc33a05fb1c923c33a6a6745'
assert rid['sha256']==sha(tag+'.py') and all(sha(k)==v for k,v in rid['modules'].items())
assert rid['modules']==js('ANT.id.json')['modules']
def logs(term,n):
    file=p/(term+'.json')
    if not file.exists():
        from lote import a
        rows=[]
        for i in range(0,n,80):
            r=a.post('backtests/read/log',dict(projectId=rid['projectId'],backtestId=rid['backtestId'],query=term+' ',start=i,end=min(i+80,n)))
            assert int(r['length'])==n,(term,r['length'],n)
            rows.extend(json.loads(t.split(term+' ',1)[1]) for t in r['logs'])
        assert len(rows)==n,(len(rows),n)
        file.write_text(json.dumps(rows),encoding='utf8')
    assert len(js(file))==n
    return js(file)
def store_df(f,k):
    f.to_csv(p/(k+'.csv'),index=False,float_format='%.10g',encoding='utf-8-sig')
