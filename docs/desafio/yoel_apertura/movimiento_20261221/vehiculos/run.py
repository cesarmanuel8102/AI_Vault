from pathlib import Path
import json,time
from lean.container import container
from lean.models.api import QCLanguage
r=Path(__file__).resolve().parent
api=container.api_client
def save(n,v):(r/n).write_text(json.dumps(v,indent=1))
def get(n):return json.loads((r/n).read_text())
if not (r/'project.json').exists():
    save('project.json',api.projects.create('Vehiculos M5 shadow '+str(int(time.time())),QCLanguage.Python,None).projectId)
p=get('project.json')
if not (r/'build.json').exists():
    api.files.update(p,'main.py',(r/'main.py').read_text())
    files=api.files.get_all(p)
    fn='schedule_data.py'
    (api.files.update if any(x.name==fn for x in files) else api.files.create)(p,fn,(r/'schedule.py').read_text())
    cid=api.compiles.create(p).compileId
    while True:
        v=api.compiles.get(p,cid)
        if v.state.value=='BuildSuccess':break
        if v.state.value=='BuildError':raise RuntimeError(str(v))
        time.sleep(2)
    save('build.json',cid)
if not (r/'backtest.json').exists():
    while True:
        try:
            b=api.backtests.create(p,get('build.json'),'Pareado 61 M5 quote bars',{}).backtestId
            break
        except Exception as e:
            if not any(s in str(e).lower() for s in ['no spare','no available','node is busy']):raise
            print('Nodo ocupado',flush=True);time.sleep(25)
    save('backtest.json',dict(projectId=p,backtestId=b))
ids=get('backtest.json')
while True:
    d=api.get('backtests/read',ids)['backtest']
    print(ids,d['progress'],d.get('status'),flush=True)
    if d.get('error'):raise RuntimeError(d['error'])
    if d['completed'] and d['progress']==1 and 'Observed legs' in d['runtimeStatistics']:break
    time.sleep(15)
save('qc_result.json',d)
for tag in ['SEL','LEG']:
    lines=[]
    while True:
        resp=api.post('backtests/read/log',{**ids,'start':len(lines),'end':len(lines)+100,'query':tag+'|'})
        page=resp['logs'];lines+=page
        if len(lines)>=int(resp['length']):break
        assert page
    save(tag+'.json',[json.loads(x.split(tag+'|')[1]) for x in lines if tag+'|' in x])

