import json,time
from pathlib import Path
from lean.container import container
from lean.models.api import QCLanguage
r=Path(__file__).resolve().parent
api=container.api_client
def project(name,files):
    f=r/(name+'-compile.json')
    if f.exists():return json.loads(f.read_text())
    p=api.projects.create('Yoel 0925 2020-26 '+name+' '+str(int(time.time())),QCLanguage.Python,None).projectId
    for target,source in files:
        (api.files.update if target=='main.py' else api.files.create)(p,target,(r/source).read_text(encoding='utf-8-sig'))
    c=api.compiles.create(p).compileId
    while True:
        v=api.compiles.get(p,c)
        if v.state.value=='BuildSuccess':break
        if v.state.value=='BuildError':raise RuntimeError(str(v))
        time.sleep(2)
    f.write_text(json.dumps([p,c]));return p,c
def run(p,c,name,params):
    ids_file=r/(name+'-id.json');dest=r/(name+'.json')
    if dest.exists():return
    if not ids_file.exists():
        while True:
            try:bid=api.backtests.create(p,c,name,params).backtestId;break
            except Exception as e:
                if 'spare node' not in str(e).lower():raise
                time.sleep(10)
        ids_file.write_text(json.dumps(dict(projectId=p,backtestId=bid)))
    ids=json.loads(ids_file.read_text());print(name,ids,flush=True)
    while True:
        d=api.get('backtests/read',ids)['backtest']
        if d.get('error'):raise RuntimeError(d['error']+' '+str(d.get('stacktrace',''))[:500])
        if d['completed'] and d['progress']==1 and ('Days' if name=='lista' else 'Closed') in d['runtimeStatistics']:break
        time.sleep(7)
    dest.write_text(json.dumps(d));print('DONE',name,d['runtimeStatistics'].get('Net Profit'),flush=True)
p,c=project('fuente',[('main.py','screen.py')]);run(p,c,'lista',{})
base=json.loads((r.parent/'movimiento_20261221/cartera/params.json').read_text())
pars=dict(base,screen_key=str(p)+'/yoel-frozen-0925.json',window='new',start_year='2020',end_year='2026')
p,c=project('carteras',[(n,n) for n in ['main.py','first_rebound_core.py','zero_dte_core.py']])
for arm in ['todos','elegido','otros']:run(p,c,arm,dict(pars,arm=arm))

