from prep import *
from lote import a,save
def pull(u):
    m=js('V18.id.json')
    rt=js('V18.qc.json')['runtimeStatistics']
    size=(int(rt['size'+u])+799)//800
    parts={}
    prefix='MV18'+u+' '
    for i in range(0,size,100):
        dest=Path(f'V18.{u}.trace{i}.json')
        if dest.exists():q=js(dest)
        else:
            q=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query=prefix,start=i,end=i+100))
            assert q['length']==size,(q['length'],size)
            save(dest,dict(length=q['length'],logs=q['logs']))
        for row in q['logs']:
            j,s=row.split(prefix,1)[1].strip().split(' ',1)
            assert parts.setdefault(int(j),s)==s
    assert len(parts)==size
    text=''.join(parts[i] for i in range(size))
    assert len(text)==int(rt['size'+u])
    raw=text.encode()
    if 'traceid'+u in rt:assert hashlib.sha256(raw).hexdigest().startswith(rt['traceid'+u])
    else:
        altpath=Path('V18.conjunto.json')
        if not altpath.exists():
            alt=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query='MV18',start=0,end=100))
            assert alt['length']==sum((int(rt['size'+k])+799)//800 for k in '01')
            save(altpath,dict(length=alt['length'],logs=alt['logs']))
        rows=js(altpath)['logs']
        parsed=sorted(row.split(prefix,1)[1].strip().split(' ',1) for row in rows if prefix in row)
        assert [int(v[0]) for v in parsed]==list(range(size))
        assert ''.join(v[1] for v in parsed)==text
        Path('V18.'+u+'.sha256').write_text(hashlib.sha256(raw).hexdigest(),encoding='ascii')
    Path('V18.'+u+'.datos').write_bytes(raw)
    print(u,hashlib.sha256(raw).hexdigest(),size,len(text),len(raw))
if __name__=='__main__':
    for u in '01':pull(u)


