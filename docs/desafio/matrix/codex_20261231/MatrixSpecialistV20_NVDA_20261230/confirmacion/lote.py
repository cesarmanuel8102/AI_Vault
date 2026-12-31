from pathlib import Path
import sys, time,json,hashlib,datetime,os
from lean.container import container
from lean.models.api import QCLanguage
a=container.api_client
def show(*x):print(datetime.datetime.now().isoformat(timespec='seconds'),*x,flush=True)
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,d):
 t=p.with_suffix('.temp');t.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8');t.replace(p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(tag):
 source=Path(tag+'.py'); receipt=Path(tag+'.id.json'); dest=Path(tag+'.qc.json')
 if dest.exists():return
 def prior(i):return i['backtestId'] in ('937f5fcfa16ef9f0488718b36a1a0bd2','046b5e37d50cd94b91fc2ca0e488ff57','9154f26fbf809a79a3b50ce2776d970f')
 name='NV20-'+tag+('-19-21-' if tag=='ANT' else '-16-18-' if tag=='HIST' else '-22-26-')+sha(source)[:9]
 if not receipt.exists():
  if Path(tag+'.failed.json').exists():raise RuntimeError('Previous failure')

  project=Path(tag+'.project')
  if not project.exists():
   pid=a.projects.create('NV Confirm20 '+tag+' '+str(int(time.time())),QCLanguage.Python,None).projectId
   save(project,{'pid':pid,'tag':tag})
  pid=read(project)['pid'];assert read(project)['tag']==tag
  runs=a.get('backtests/list',{'projectId':pid})['backtests']
  runs=[i for i in runs if not prior(i)]
  assert not any(i['name']!=name for i in runs)
  parts=sorted(Path('.').glob('mf_signals_*.py')) 
  remote={f["name"]:f["content"] for f in a.get("files/read",{"projectId":pid})["files"]}
  if runs:
   assert all(remote[m.name].strip()==m.read_text(encoding="utf8").strip() for m in parts)
   assert remote["main.py"].strip()==source.read_text(encoding="utf8").strip()
   bid=runs[0]['backtestId']
  else:
   for m in parts:
    text=m.read_text(encoding="utf8")
    if m.name in remote:assert remote[m.name].strip()==text.strip()
    else:a.files.create(pid,m.name,text)
   a.files.update(pid,'main.py',source.read_text(encoding='utf8'))
   check={f["name"]:f["content"] for f in a.get("files/read",{"projectId":pid})["files"]}
   assert all(check[m.name].strip()==m.read_text(encoding="utf8").strip() for m in parts)
   assert check["main.py"].strip()==source.read_text(encoding="utf8").strip()
   org=a.projects.get(pid,None).organizationId
   for tick in range(480):
    nodes=a.post('nodes/read',{'organizationId':org})['backtest']
    if any(not nd.get('busy') for nd in nodes):break
    if tick%5==0:show('BUSY',tag,[n.get('projectId') for n in nodes])
    time.sleep(34)
   else:raise TimeoutError('No free node')
   cid=a.compiles.create(pid).compileId
   for _ in range(50):
    v=a.compiles.get(pid,cid)
    if v.state.value=='BuildSuccess':break
    if v.state.value=='BuildError':raise RuntimeError(str(v)[:500])
    time.sleep(3)
   else:raise TimeoutError('compile')
   for attempt in range(576):
    if attempt%10==0:show('Waiting for node',tag)
    running=a.get('backtests/list',{'projectId':pid})['backtests']
    running=[i for i in running if not prior(i)]
    if running:
     assert len(running)==1 and running[0]['name']==name
     bid=running[0]['backtestId']
     break
    try:bid=a.backtests.create(pid,cid,name,{}).backtestId;break
    except Exception as e:
     if not any(z in str(e).lower() for z in ('spare node','no free node','no available backtest')):raise
     show('OCCUPIED_WAIT',tag);time.sleep(25)
   else: raise TimeoutError('No free node')
  save(receipt,dict(modules={f.name:sha(f) for f in parts},projectId=pid,backtestId=bid,sha256=sha(source),protocol=sha(Path('PROTOCOLO.md'))))
 info=read(receipt);assert info['sha256']==sha(source)
 ids={k:info[k] for k in ('projectId','backtestId')}
 show(name,ids)
 last=-1; errors=0
 for _ in range(450):
  try:
   d=a.get('backtests/read',ids)['backtest'];errors=0
  except Exception:
   errors+=1
   if errors>6:raise
   time.sleep(20);continue
  assert d['name']==name
  if d.get('error') or d['status'] in ['Stopped','Runtime Error','Cancelled']:
   save(Path(tag+'.failed.json'),{k:d.get(k) for k in ('status','error','stacktrace')});raise RuntimeError(str(d['error'])[:450])
  if d['completed'] and d['progress']==1 and (d.get('runtimeStatistics') or {}).get('nObs'):
   save(dest,{k:d.get(k) for k in ('name','projectId','backtestId','statistics','runtimeStatistics','progress','status','created','backtestStart','backtestEnd','completed','snapshotId')})
   show('DONE',tag,d['runtimeStatistics']['nObs']);return
  if d['progress']>=last+0.1:show(tag,d['progress']);last=d['progress']
  time.sleep(23)
 raise TimeoutError(tag)
if __name__=='__main__':
 for tag in sys.argv[1:]:
  try:run(tag)
  except Exception as e:
   show('BLOCK',tag,type(e).__name__,str(e)[:450])
   raise
 show('END')
























