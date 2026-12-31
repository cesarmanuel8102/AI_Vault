from prep import *
from lote import a
r=js('V7R.id.json');f=js('V7Full.id.json')
assert r['modules']==f['modules'] and r['protocol']==f['protocol']
assert sha('V7Full.py')==f['sha256']
assert read('V7R.py').split("        for j in range(0,len(raw)")[0]==read('V7Full.py').split("        self.set_runtime_statistic('digestAlt'")[0]
rt=js('V7R.qc.json')['runtimeStatistics'];ft=js('V7Full.qc.json')['runtimeStatistics']
for k in ['predMS','digestMS','lenMS','lenAlt','nObs']+['arm'+str(i) for i in range(22)]:
    assert rt[k]==ft[k],(k,rt[k],ft[k])
if not Path('V7Full.full.json').exists():
    end=a.post('backtests/read/log',dict(projectId=f['projectId'],backtestId=f['backtestId'],query='MSFULL ',start=0,end=3))
    Path('V7Full.full.json').write_text(json.dumps(end['logs']),encoding='utf8')
p=js('V7Full.full.json')
assert len(p)==1 and p[0].split('MSFULL ')[-1].strip()==sha('V7R.datos')
new=read('V7Full.alt')
assert new.startswith(read('V7R.partial')) and len(new)==int(rt['lenAlt'])
assert len(js('V7Full.alt'))==len(js('V7R.datos')[-1])
assert sha('V7Full.alt')==read('V7Full.alt.sha256')
Path('V7R.alt').write_bytes(new.encode())
Path('V7R.alt.sha256').write_text(sha('V7R.alt'),encoding='ascii')
print('same 22 arms, predictions, primary SHA, partial alt prefix, total',len(new),sha('V7R.alt'))
