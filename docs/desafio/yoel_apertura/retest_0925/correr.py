from pathlib import Path
import json,time
from lean.container import container
from lean.models.api import QCLanguage
r=Path(__file__).resolve().parent
api=container.api_client
def get(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,d):p.write_text(json.dumps(d),encoding='utf8')
cp=r/'compile.json'
if not cp.exists():
    proj=api.projects.create('Yoel 0925 breakout and reclaim '+str(int(time.time())),QCLanguage.Python,None).projectId
    for n in ['main.py','first_rebound_core.py','zero_dte_core.py']:
        (api.files.update if n=='main.py' else api.files.create)(proj,n,(r/n).read_text(encoding='utf-8-sig'))
    cid=api.compiles.create(proj).compileId
    while True:
        v=api.compiles.get(proj,cid)
        if v.state.value=='BuildError':raise ValueError(str(v))
        if v.state.value=='BuildSuccess':break
        time.sleep(2)
    save(cp,[proj,cid])
proj,cid=get(cp)
params=get(r.parent/'movimiento_20261221/cartera/params.json')
arms=['ETF-break','ETF-retest','TOP50-break','TOP50-retest']
while True:
    waiting=False
    for name in arms:
        dest=r/(name+'.json');ip=r/(name+'-id.json')
        if dest.exists() or (r/(name+'-error.json')).exists():continue
        waiting=True
        if not ip.exists():
            group,arm=name.split('-')
            try:
                bid=api.backtests.create(proj,cid,name,dict(params,group=group,arm=arm)).backtestId
            except Exception as e:
                if any(x in str(e).lower() for x in ('spare node','no available')):break
                raise
            save(ip,dict(projectId=proj,backtestId=bid));print(name,bid,flush=True)
        d=api.get('backtests/read',get(ip))['backtest']
        if d.get('error'):
            save(r/(name+'-error.json'),d);print(name,d['error'],flush=True);continue
        if d['completed'] and d['progress']==1 and 'Closed' in d['runtimeStatistics'] and (d['totalPerformance']['closedTrades'] or d['runtimeStatistics']['Entries']=='0'):
            save(dest,d);s=d['runtimeStatistics'];print('DONE',name,s['Entries'],s['Net Profit'],flush=True)
    if not waiting:break
    time.sleep(8)

