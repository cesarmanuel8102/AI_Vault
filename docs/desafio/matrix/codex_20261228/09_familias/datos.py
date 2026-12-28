from generar import *
import csv,ast,time
def fetch(k,expected):
    from lote import a,save
    m=json.loads(read(k+'.id.json'))
    dest=Path(k+'.logs.json')
    if not dest.exists():
        logs=[]
        for start in range(0,expected,150):
            r=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],start=start,end=start+150,query='MFT '))
            assert r['length']==expected,(k,r['length'],expected)
            logs+=r['logs'][:150]
        lines=[s.split('MFT ',1)[1] for s in logs]
        assert len(lines)==expected==len(set(lines)),(len(lines),len(set(lines)),expected)
        save(dest,lines)
    return json.loads(read(dest))
def original():
    return ast.literal_eval(next(l for l in source('FAM').splitlines() if l.startswith('SIGNALS='))[8:])
def parse(lines):
    items=[]
    for s in lines:
        day,group,k,d,dt,st,dc,wc=s.split()
        assert group in ('P','S')
        t=(day,k,int(d),int(dt),int(st),float(dc),float(wc),group)
        assert t[2] in (-1,1) and (t[3]==0 or (group=='P' and 5<=t[3]<=10)) and min(t[4:7])>0
        items.append(t)
    assert len(set(t[0] for t in items))==len(items)
    items.sort()
    orig=original()
    earlier=[r[:-1] for r in items if r[0]<'2024']
    print('replay',len(earlier),'vs',len(orig),'signals diff',len(set(t[:5] for t in earlier)^set(t[:5] for t in orig)))
    assert [r[:5] for r in earlier]==[r[:5] for r in orig]
    assert all(u[5 if u[3]==0 else 6]==v[5 if u[3]==0 else 6] for u,v in zip(earlier,orig))
    return [tuple(r)+('P',) for r in orig]+[v for v in items if '2024'<=v[0]<='2026-12-24']
if __name__=='__main__':
    r=json.loads(read('VB.qc.json'))['runtimeStatistics']
    n=int(r['tapeP'])+int(r['tapeS'])
    items=parse(fetch('VB',n))
    assert n==len(items)
    with open('panel.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('dia ticker lado dte strike D W grupo'.split());w.writerows(items)
    print(len(items),r['eval'],r['tapeP'],r['tapeS'],sha('panel.csv'))

