from prep import *
import sys
def pull(tag):
    m=js(tag+'.id.json')
    rt=js(tag+'.qc.json')['runtimeStatistics']
    size=int(rt['pieces'])
    def fetch(page):
        from lote import a,save
        parts={}
        for i in range(0,size,page):
            dest=Path(f'{tag}.trace{page}_{i}.json')
            if dest.exists():q=js(dest)
            else:
                q=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query='MV16 ',start=i,end=i+page))
                assert q['length']==size,(q['length'],size)
                save(dest,dict(length=q['length'],logs=q['logs']))
            for row in q['logs']:
                j,s=row.split('MV16 ',1)[1].strip().split(' ',1)
                assert parts.setdefault(int(j),s)==s
        assert len(parts)==size
        return ''.join(parts[i] for i in range(size))
    text=fetch(100)
    assert len(text)==int(rt['chars'])
    raw=text.encode()
    assert hashlib.sha256(raw).hexdigest().startswith(rt['mtHash'])
    Path(tag+'.datos').write_bytes(raw)
    print(tag,rt['mtHash'],size,len(text),len(raw))
if __name__=='__main__':pull('V16')
