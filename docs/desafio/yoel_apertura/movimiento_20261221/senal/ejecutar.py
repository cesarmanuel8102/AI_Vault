import json, csv, re, time
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from lean.container import container
from lean.models.api import QCLanguage
root=Path(__file__).resolve().parent
archive=root.parents[1]/'controles_2_5'
def save(name,obj):
    (root/name).write_text(json.dumps(obj,indent=2),encoding='utf8')
def load(name):
    return json.loads((root/name).read_text(encoding='utf8'))
rows=[r for r in csv.DictReader((archive/'operaciones.csv').open()) if r['arm']=='m5']
cases=[]
for i,r in enumerate(sorted(rows,key=lambda r:(r['entry'],r['contract'])),1):
    t,option=r['contract'].split()
    tm=datetime.fromisoformat(r['entry']).astimezone(ZoneInfo('America/New_York'))
    assert tm.minute==31 and tm.second==0
    cases.append([i,tm.date().isoformat(),t,tm.hour,1 if option[6]=='C' else -1])
assert len(cases)==len({tuple(c[1:4]) for c in cases})==61
(root/'casos.py').write_text('CASES = '+repr(cases),encoding='utf8')
(root/'first_rebound_core.py').write_bytes((archive/'first_rebound_core.py').read_bytes())
api=container.api_client
if not (root/'project.json').exists():
    pid=api.projects.create('Yoel diagnostico direccional '+str(int(time.time())),QCLanguage.Python,None).projectId
    save('project.json',pid)
pid=load('project.json')
if not (root/'compile.json').exists():
    for name in ('main.py','casos.py','first_rebound_core.py'):
        code=(root/name).read_text(encoding='utf-8-sig')
        compile(code,name,'exec')
        (api.files.update if name=='main.py' else api.files.create)(pid,name,code)
    cid=api.compiles.create(pid).compileId
    while True:
        v=api.compiles.get(pid,cid)
        if v.state.value=='BuildSuccess':break
        if v.state.value=='BuildError':raise RuntimeError(str(v))
        time.sleep(2)
    save('compile.json',cid)
if not (root/'run.json').exists():
    while True:
        try:
            bid=api.backtests.create(pid,load('compile.json'),'61 senales - control pareado').backtestId
            break
        except Exception as e:
            if 'no spare nodes' not in str(e).lower():raise
            print('Nodo ocupado',flush=True)
            time.sleep(15)
    save('run.json',dict(projectId=pid,backtestId=bid))
ids=load('run.json')
print(ids,flush=True)
while True:
    r=api.get('backtests/read',ids)['backtest']
    if r.get('error'):
        save('resultado.json',r)
        raise RuntimeError(r['error'])
    if r.get('completed') and r.get('progress')==1:break
    print(r.get('status'),r.get('progress'),flush=True)
    time.sleep(15)
save('resultado.json',r)
lines=[]
while True:
    page=api.post('backtests/read/log',{**ids,'start':len(lines),'end':len(lines)+150,'query':'PAIR|'})
    lines+=page['logs']
    if len(lines)>=int(page['length']):break
    if not page['logs']:raise RuntimeError('Incomplete logs')
pairs=[json.loads(l.split('PAIR|')[1]) for l in lines if 'PAIR|' in l]
save('pares.json',pairs)
assert len({p[0] for p in pairs})==len(pairs)==61

