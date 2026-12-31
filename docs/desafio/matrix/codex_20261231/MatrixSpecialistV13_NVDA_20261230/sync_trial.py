from prep import *
from lote import a
pid=js('V13.project')['pid'];assert pid==41947977
assert not a.get('backtests/list',{'projectId':pid})['backtests']
k='mf_signals_v13.py'
r={i['name']:i['content'] for i in a.get('files/read',{'projectId':pid})['files']}
new=read(k)
old=new.replace(' and (not self.selected or r[11] is not None)','')
assert r[k].strip() in [old.strip(),new.strip()]
if r[k].strip()!=new.strip():a.files.update(pid,k,new)
print('ready',pid)
