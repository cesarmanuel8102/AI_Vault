from prep import *
import sys
tag=sys.argv[1]
from lote import a,save

def pull():
    m=js(f'{tag}.id.json')
    rt=js(f'{tag}.qc.json')['runtimeStatistics']
    size=(int(rt['lenAlt'])+799)//800
    def grab(prefix,pg,label):
        parts={}
        for i in range(0,size,pg):
            dest=Path(f'{tag}.{label}.alts{i}.json')
            if dest.exists():q=js(dest)
            else:
                q=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query=prefix,start=i,end=i+pg))
                assert q['length']==size,(q['length'],size)
                save(dest,dict(length=q['length'],logs=q['logs']))
            for row in q['logs']:
                j,s=row.split('ALTNV ',1)[1].strip().split(' ',1)
                assert parts.setdefault(int(j),s)==s
        assert sorted(parts)==list(range(size))
        return ''.join(parts[i] for i in range(size))
    s=grab('ALTNV ',100,'a')
    assert len(s)==int(rt['lenAlt'])
    raw=s.encode()
    sha=hashlib.sha256(raw).hexdigest()
    if rt.get('digestAlt'):assert rt['digestAlt']=='m'+str(int(sha[:13],16)),rt['digestAlt']
    else:assert grab('ALTNV',78,'b')==s
    Path(f'{tag}.alt').write_bytes(raw)
    Path(f'{tag}.alt.sha256').write_text(sha,encoding='ascii')
    print('trace',size,len(s),len(raw),sha)
if __name__=='__main__':pull()




