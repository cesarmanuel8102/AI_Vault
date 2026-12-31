from prep import *
import ast
V=Path('D:/MatrixV15_20261229')
def get(name):
    m=js(V/'V15.id.json')
    h=m['sha256'] if name=='V15.py' else m['modules'][name]
    assert sha(V/name)==h
    return read(V/name)
def persist(file,b):
    p=Path(file)
    if p.exists():assert p.read_bytes()==b,p
    else:
        assert not Path('E40.project').exists()
        p.write_bytes(b)
def program(file,text):
    compile(text,file,'exec')
    persist(file,text.encode())
def prepare():
    for n in ['mf_signals_v4.py','mf_signals_entry.py','mf_signals_learn.py']:
        get(n)
        persist(n,(V/n).read_bytes())
    s=get('V15.py').replace('self.set_end_date(2026,12,24)','self.set_end_date(2026,12,28)').replace('effective.year<2023 or (effective.year==2023','effective.year<2021 or (effective.year==2021').replace('effective.year<2024','effective.year<2022').replace('self.assess=self.year>=2024','self.assess=self.year>=2022')
    s=s.replace("self.c['eval']+=1","self.c['eval']+=1\n            self.c['d'+str(self.year)]+=1")
    s=s.replace('        self.study.finish(self)',"""        self.set_runtime_statistic('YearDays',','.join(str(self.c['d'+str(y)]) for y in range(2022,2027)))
        self.study.finish(self)""")
    program('E40.py',s)
    s=get('mf_signals_v15.py')
    x="if (r['S'] and m==632 or not r['S'] and m in (637,638)) and route(15,r,0)==m:"
    assert s.count(x)==1
    s=s.replace(x,"if (q.year<2024 or str(q.day)>'2026-12-24') and (r['S'] and m==632 or not r['S'] and m==640) and route(23,r,0)==m:")
    s=s.replace("r['tag'],r['vol'],*r['cond']", "r['tag'],r['vol'],round(float(r['s'].id.strike_price)*1000),*r['cond']")
    program('mf_signals_v15.py',s)
def tape():
    from lote import a,save
    m=js('CINTA.id.json')
    q=js('CINTA.qc.json')
    assert m['protocol']==sha('PROTOCOLO.md') and m['sha256']==sha('CINTA.py')
    rt=q['runtimeStatistics']
    print(rt['sessions'],rt['LastDay'],rt['eval'],rt['tapeP'],rt['tapeS'])
    assert rt['LastDay'] in ('2026-12-24','2026-12-28') and int(rt['sessions'])-int(rt['eval'])==501
    n=int(rt['tapeP'])+int(rt['tapeS'])
    lines=[]
    for i in range(0,n,150):
        p=Path(f'CINTA_{i}.json')
        if not p.exists():
            r=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],start=i,end=i+150,query='MFT '))
            assert r['length']==n,(r['length'],n)
            save(p,r['logs'][:150])
        lines.extend(js(p))
    tape={}
    for line in lines:
        day,g,k,d,t,s,dc,wc=line.split('MFT ')[1].split()
        assert day not in tape and g in ('P','S')
        tape[day]=[day,k,int(d),int(t),int(s),float(dc),float(wc),g]
    assert n==len(tape)
    for year in range(2022,2027):
        f='mf_signals_%d.py'%year
        old=ast.literal_eval(get(f).split('=',1)[1])
        rows=[tape[d] for d in sorted(tape) if int(d[:4])==year]
        common=[x for x in rows if x[0]<='2026-12-24' and (year>=2024 or x[-1]=='P')]
        assert len(common)==len(old),(year,len(common),len(old))
        for x,y in zip(common,old):
            assert x[:5]==y[:5] and x[-1]==y[-1] and x[5 if x[3]==0 else 6]==y[5 if y[3]==0 else 6],(x,y)
            if year>=2024:assert x==y
            x[:]=y
        print(year,len(rows),'P',sum(v[-1]=='P' for v in rows),'verified',len(common))
        program(f,'ROWS_%d = [\n'%year+''.join('    '+repr(v)+',\n' for v in rows)+']\n')
if __name__=='__main__':
    prepare()
    tape()

