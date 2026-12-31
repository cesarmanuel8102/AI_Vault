from prep import *
import numpy as np
a,b=[js(n+'.datos') for n in ['V7R','V7Aux']]
p,q=[js(n+'.id.json') for n in ['V7R','V7Aux']]
assert p['modules']==q['modules'] and p['protocol']==q['protocol']
assert a[0][-2:]==b[0] and len(b[1])==6
assert np.allclose(a[1][-6:],b[1],rtol=0,atol=.0000001)
assert [r for r in a[-1] if r[0]>=20260701]==b[-1]
n=len(b[-1])
assert n>=15 and len(js('V7Aux.alt'))==n
partial=read('V7R.partial')
idx=1
for j in range(len(a[-1])-n):_,idx=json.JSONDecoder().raw_decode(partial,idx);idx+=1
new=partial[:idx]+read('V7Aux.alt')[1:]
assert new.startswith(partial) and len(new)==int(js('V7R.qc.json')['runtimeStatistics']['lenAlt'])
assert len(json.loads(new))==len(a[-1])
Path('V7R.alt').write_bytes(new.encode())
Path('V7R.alt.sha256').write_text(sha('V7R.alt'),encoding='ascii')
print(n,'overlapping event records matched, prefix',len(partial),'total',len(new),sha('V7R.alt'))

