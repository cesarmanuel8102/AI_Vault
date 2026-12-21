from pathlib import Path
import json,time,sys,base64,zlib
from lean.container import container
from lean.models.api import QCLanguage
r=Path(__file__).resolve().parent
api=container.api_client
def read(n):return json.loads((r/n).read_text(encoding='utf-8-sig'))
def save(n,x):(r/n).write_text(json.dumps(x),encoding='utf8')
if not (r/'project.json').exists():
    save('project.json',api.projects.create('Yoel expansion condicionada '+str(int(time.time())),QCLanguage.Python,None).projectId)
p=read('project.json')
if not (r/'compile.json').exists():
    for f in r.glob('*.py'):
        if f.name not in ('main.py','first_rebound_core.py','zero_dte_core.py'):continue
        s=f.read_text(encoding='utf-8-sig');compile(s,f.name,'exec')
        if f.name=='main.py':api.files.update(p,f.name,s)
        else:api.files.create(p,f.name,s)
    c=api.compiles.create(p).compileId
    while True:
        v=api.compiles.get(p,c)
        if v.state.value=='BuildSuccess':break
        if v.state.value=='BuildError':raise ValueError(str(v))
        time.sleep(3)
    save('compile.json',c)
c=read('compile.json')
if not (r/'id.json').exists():
    params=read('params.json') if (r/'params.json').exists() else {}
    while True:
        try:
            bid=api.backtests.create(p,c,'Screen frozen',params).backtestId;break
        except Exception as e:
            if 'spare' not in str(e).lower() and 'no available' not in str(e).lower():raise
            time.sleep(8)
    save('id.json',dict(projectId=p,backtestId=bid))
ids=read('id.json');print(ids,flush=True)
while True:
    d=api.get('backtests/read',ids)['backtest']
    if d.get('error'):raise RuntimeError(d['error'])
    if d['completed'] and d['progress']==1 and ('Evaluated' in d['runtimeStatistics'] or 'Entries' in d['runtimeStatistics']):break
    time.sleep(8)
save('result.json',d)
print(d['runtimeStatistics'].get('Evaluated'),d['runtimeStatistics'].get('Entries'),flush=True)
def log(tag):
    lines=[]
    while True:
        res=api.post('backtests/read/log',{**ids,'query':tag+'|','start':len(lines),'end':len(lines)+150})
        lines+=res['logs']
        if len(lines)>=int(res['length']):break
        if not res['logs']:raise ValueError('Incomplete')
    return [x.split(tag+'|',1)[1] for x in lines if tag+'|' in x]
if 'Evaluated' in d['runtimeStatistics']:
    obs=[x for line in log('DAY') for x in json.loads(line)]
    daily=[json.loads(x) for x in log('SCAN')]
    save('scan.json',{'symbols':obs,'daily':daily})
else:save('book.json',[json.loads(x) for x in log('BOOK')])


