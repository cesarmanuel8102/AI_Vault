from prep import *
from lote import a,save

def pull():
    m=js('V19.id.json')
    rt=js('V19.qc.json')['runtimeStatistics']
    size=(int(rt['len19'])+799)//800
    def grab(prefix,pg,label):
        parts={}
        for i in range(0,size,pg):
            dest=Path(f'V19.{label}.trace{i}.json')
            if dest.exists():q=js(dest)
            else:
                q=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query=prefix,start=i,end=i+pg))
                assert q['length']==size,(q['length'],size)
                save(dest,dict(length=q['length'],logs=q['logs']))
            for row in q['logs']:
                j,s=row.split('MV19 ',1)[1].strip().split(' ',1)
                assert parts.setdefault(int(j),s)==s
        assert sorted(parts)==list(range(size))
        return ''.join(parts[i] for i in range(size))
    s=grab('MV19 ',100,'a')
    assert len(s)==int(rt['len19'])
    raw=s.encode()
    sha=hashlib.sha256(raw).hexdigest()
    if rt.get('sig19'):assert rt['sig19']=='t'+str(int(sha[:12],16)),rt['sig19']
    else:assert grab('MV19',78,'b')==s
    Path('V19.datos').write_bytes(raw)
    Path('V19.sha256').write_text(sha,encoding='ascii')
    print('trace',size,len(s),len(raw),sha)
if __name__=='__main__':pull()

