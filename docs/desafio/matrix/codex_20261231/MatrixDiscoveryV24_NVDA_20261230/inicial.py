from prep import *
from lote import a
r=js("inicial/DYN.id.json")
rt=js("inicial/DYN.qc.json")["runtimeStatistics"]
for key,n in json.loads(rt["Counts24"]).items():
    d=a.post("backtests/read/log",dict(projectId=r['projectId'],backtestId=r['backtestId'],query=key+' ',start=0,end=n))
    v=[json.loads(x.split(key+' ',1)[1]) for x in d['logs']]
    assert len(v)==n
    Path('inicial/'+key+'.json').write_text(json.dumps(v),encoding='utf8')
    if key=='Money24':
        for z in v:print(z['i'],z['n'],z['net'],z['stress'])

