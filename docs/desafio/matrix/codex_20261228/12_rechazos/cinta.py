from prep import *
from collections import defaultdict,Counter
import numpy as np,pandas as pd
from itertools import combinations
D=Path('resultado')
panel=pd.read_csv('ref/panel.csv')
base={int(s.split()[0]):s.split() for s in js('ref/AMP.log.json')}
prev={int(s.split()[0]):s.split() for s in js('ref/LIQ.log.json')}
assert len(base)==len(prev)==749
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
def equal(a,b):return abs(a-b)<1.e-6
def report():
    raw=read('casos.txt').split('|')
    rt=js('REG.qc.json')['runtimeStatistics']
    checks=js('lecturas.json')
    assert len(raw)==2217 and sha('casos.txt')==checks['sha256']
    assert len(read('casos.txt'))==int(rt['chars']) and int(rt['pieces'])==checks['pieces'] and js('REG.id.json')['backtestId']==checks['backtestId']
    assert read('AUD.py').split('        payload=json.dumps')[0]==read('REG.py').split('        # Informe estadístico')[0]
    rows=[];book=defaultdict(list)
    funds=set('XLB XLC XLI XLP XLRE XLU XLV XLY TLT GLD SLV HYG EEM EFA USO'.split())
    def put(r,end):
        r.update(neto=None,estres=None,medio=None,cruce=None)
        if len(end)==1:
            r['estado']={'sinE':'sin_entrada','sinX':'sin_salida','sinR':'sin_ref','veto':'falla_revalidacion'}[end[0]]
        else:
            pnl=int(end[0]);cost=int(end[1])/2
            assert cost>=0 and len(end)==2
            r.update(neto=pnl,medio=pnl+cost+2,cruce=cost,estres=pnl-cost-2,estado='medido')
    seen=set();history=Counter();snap={};last=-1;quarter=None
    for line in raw:
        main,*aux=line.split(';')
        j,k,why,*e=main.split(',')
        i=int(j);z=panel.loc[i];day=z.dia
        assert i>=last and (i,k) not in seen and k in base[i][9].split(',') and prev[i][3]=='CASH'
        last=i;seen.add((i,k))
        q=(day[:4],(int(day[5:7])-1)//3)
        if q!=quarter:
            snap=history.copy();quarter=q
        r=dict(i=i,dia=day,mes=day[:7],anio=day[:4],ticker=k,grupo='F' if k in funds else 'A',motivo=why,cap=z.D,tipo='ATM',representante=False,admisible=False)
        put(r,e)
        rows.append(r)
        if not aux:continue
        kind,n,p,adj,veto,adjveto,*rest=aux[0].split(',')
        rank=int(rest.pop())
        ready=rest!=['veto']
        rec=r if kind=='ATM' else dict(r)
        if kind=='ITM':rows.append(rec)
        if ready and kind=='ATM':assert rest==e
        assert kind in ('ATM','ITM') and int(n)==snap.get((k,kind),0)
        rec.update(tipo=kind,representante=True,n=int(n),pred=float(p),ajustada=float(adj),impulso=-rank,veto=int(veto),veto_apr=int(adjveto),admisible=ready)
        if kind=='ITM' or ready:put(rec,rest)
        if ready and rec['neto'] is not None:history[k,kind]+=1
        book[i].append(rec)
    counts=Counter(i for i,k in seen)
    for i,t in base.items():assert counts[i]==(int(t[8]) if prev[i][3]=='CASH' else 0)
    df=pd.DataFrame(rows)
    atm=df[df.tipo=='ATM']
    assert Counter(atm.motivo)==Counter(model=1683,abs=363,rel=13,atm=152,cost=3,**{'pass':3})
    save(df,'alternativas');save(atm,'casos_2217')
    print('ATM',atm.estado.value_counts().to_dict(),'contratos',len(df))
    print('representantes',df.representante.sum(),'dias',len(book),'admisibles',df.admisible.sum(),'dias',df[df.admisible].i.nunique())
    return book,df


def decision(tag,book):
    result={}
    for i in sorted(base):
        options=book.get(i,[])
        if tag=='AUD':options=[]
        score='pred' if tag=='ORD' else 'impulso'
        value={'APR':'veto_apr','SIN':'veto'}.get(tag)
        if value:options=[r for r in options if r[value] in (1,3)]
        if not options:result[i]=('-',None,None);continue
        r=min(options,key=lambda z:(-z[score],z['ticker']))
        ok=r['admisible'] and (not value or r[value]==3)
        if ok:assert r['estado']=='medido'
        result[i]=(r['ticker'],r['tipo'] if ok else None,r if ok else None)
    return result
if __name__=='__main__':
    book,t=report()
    for tag in ['AUD','MEC','APR','ORD','SIN']:
        r=decision(tag,book)
        print(tag,sum(a!='-' for a,b,c in r.values()),sum(b is not None for a,b,c in r.values()))


