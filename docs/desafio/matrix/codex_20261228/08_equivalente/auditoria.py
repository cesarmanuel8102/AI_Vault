import hashlib,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from collections import Counter
D=Path('resultado');D.mkdir(exist_ok=True)
TAGS=('EQ','FAM','MIX')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(t,n):t.to_csv(D/(n+'.csv'),index=False,float_format='%.9g')
def usd(x):return float(str(x).replace(',','').replace('$',''))
def same(a,b):return np.isclose(a,b,atol=1.e-5,rtol=0)
def historical():
    for line in Path('referencia/SHA256.txt').read_text().splitlines():
        h,f=line.split('  ',1)
        src=Path('referencia')/(('dyn_'+Path(f).name) if f.startswith('resultado/') else Path(f).name)
        if src.is_file():assert sha(src)==h,src
historical()
refs=pd.read_csv('referencia/decisiones.csv')
assert len(refs)==63 and refs.dia.is_unique and refs.E.sum()==54
controls=pd.read_csv('referencia/dyn_operaciones.csv').set_index(['arm','i'])
assert controls.index.is_unique
old=load('referencia/MEM.dec.json')
prior={int(s.split()[0]):s for s in old}
mem=load('referencia/MEM.qc.json')['runtimeStatistics']
def sizecheck(x,fix=None,strict=False):
    n,why,t,d,depth,cost,cap=x.split(',')
    n=int(n);t=float(t);d=float(d);depth=int(depth);cost=float(cost);cap=float(cap)
    if n:
        assert why=='ok' and t>0 and d>0 and n<=depth
        assert cost*n<=cap+1.e-4 and .79999<=d*n/t<=1.20001
        if fix is not None:assert n==fix
        if not strict:
            for j in (n-1,n+1):
                if 0<j<=depth and cost*j<=cap-1.e-5:assert abs(t-j*d)>=abs(t-n*d)-1.e-4
    else:assert why in ('target','delta','cap','depth','band')
    return dict(n=n,motivo=why,objetivo=t,delta=d,tamano=depth,costo=cost,tope=cap)

def trace(k):
    rows=[];plans=[];idx=set()
    for line in load(k+'.dec.json'):
        a,tail=line.split(' pnl ')
        i,reason,pick,actual,n,plan,check,depth,end,net,names=a.split()
        i=int(i);n=int(n);depth=int(depth);end=int(end);net=float(net)
        assert i not in idx
        idx.add(i)
        f=refs.loc[i]
        x,y=prior[i].split(' pnl ')
        assert x.split()[1]==reason and x.split()[-1]==names and y==tail,(k,i,'panel mismatch',y,tail)
        assert (reason=='ok')==f.E
        d=dict(i=i,dia=f.dia,ticker=f.ticker,metodo=k,filtro=reason,candidato=pick,operado=actual,unidades=n,salida=end,profundidad_salida=depth,neto_qc=net)
        p={}
        if plan!='-':
            for item in plan.split(';'):
                kind,values=item.split(':')
                sc=sizecheck(values)
                p[kind]=sc
                plans.append(dict(i=i,dia=f.dia,ticker=f.ticker,metodo=k,inst=kind,**sc))
        if pick!='CASH':
            assert pick in p
            if k!='FAM':assert p[pick]['n']>0
        if check!='-':
            r=sizecheck(check,n if n else None,True)
            d.update({'final_'+key:v for key,v in r.items()})
            if k!='FAM':assert bool(n)==bool(r['n'])
        if n:
            assert check!='-' and n>0 and actual==pick and f.E and depth>=n
            if k=='FAM':assert n==1
            else:assert n==p[pick]['n']==r['n']
        else:assert actual=='CASH' and not net and end==0
        d.update(cotizables=len(p),equiparables=sum(t['n']>0 for t in p.values()))
        rows.append(d)
    assert idx==set(range(63))
    return pd.DataFrame(rows).set_index('i').sort_index(),pd.DataFrame(plans)

def audit_fill(i,dec,orders,k):
    f=refs.loc[i];kind=dec.operado;n=int(dec.unidades)
    ctrl=controls.loc[(kind,i)]
    c=Counter();pnl=mid=fees=entry=0.;names=[];ends=set();ent=set();contracts=0
    mult=1 if kind=='SUB' else 100
    for o in sorted(orders,key=lambda z:z['id']):
        side,idx,typ=o['tag'].split('|')
        assert int(idx)==i and typ==kind and side in ('E','X')
        fills=[ev for ev in o['events'] if ev['status'].lower() in ('filled','partiallyfilled')]
        assert len(fills)==1
        ev=fills[0];q=ev['fillQuantity'];price=ev['fillPrice']
        assert abs(q)==n and ev['orderFeeAmount']==1
        at=pd.Timestamp(ev['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        assert at==pd.Timestamp(o['time']) and str(at.date())==f.dia
        z=o['orderSubmissionData'];a=z['askPrice'];b=z['bidPrice']
        assert a>=b>0 and same(price,a if q>0 else b)
        sid=o['symbol']['id'];sym=o['symbol']['value']
        c[sid]+=q
        if side=='E':
            assert (at.hour,at.minute)==(10,32) and c[sid]==q
            ent.add(at);names.append(('+' if q>0 else '-')+sym)
            entry+=price*q*mult
        else:
            assert c[sid]==0 and at.hour*100+at.minute==dec.salida
            ends.add(at)
        pnl-=price*q*mult
        mid-=(a+b)*.5*q*mult
        fees+=ev['orderFeeAmount']
        contracts+=abs(q) if mult==100 else 1
    assert len(ent)==len(ends)==1 and not any(c.values())
    assert len(orders)==(4 if kind in ('CRE','DEB') else 2)
    contract=';'.join(sorted(names))
    assert contract==ctrl.contract
    minutos=(next(iter(ends))-next(iter(ent))).total_seconds()/60
    assert minutos>=ctrl.minutos>0
    if minutos==ctrl.minutos:
        assert same(pnl,(ctrl.neto+ctrl.fee)*n)
        assert same(mid,ctrl.medio*n)
    assert same(dec.final_costo,ctrl.riesgo)
    risk=ctrl.riesgo*n
    if kind=='CRE':
        strikes=[float(t[-8:])/1000 for t in names]
        assert entry<0 and same(risk,abs(strikes[0]-strikes[1])*100*n+entry)
    else:assert same(abs(entry),risk)
    assert same(ctrl.limite,dec.final_tope) and risk<=ctrl.limite+1.e-5
    assert same(pnl-fees,dec.neto_qc)
    spread=mid-pnl
    assert spread>=-.0001
    return dict(metodo=k,i=i,dia=f.dia,anio=f.anio,mes=f.mes,ticker=f.ticker,inst=kind,lado=f.lado,contrato=contract,n=n,minutos=minutos,riesgo=risk,tope=ctrl.limite,objetivo=dec.final_objetivo,delta=dec.final_delta*n,ratio=dec.final_delta*n/dec.final_objetivo if dec.final_objetivo else None,medio=mid,cruce=spread,comision=fees,neto=pnl-fees,tension=pnl-2*fees-spread,por_contrato=pnl-2*contracts-spread)

def check(k):
    q=load(k+'.qc.json');m=load(k+'.id.json');rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and all(q[a]==m[a] for a in ['projectId','backtestId'])
    assert sha(k+'.py')==m['sha256'] and sha('PROTOCOLO.md')==m['protocol']
    assert int(rt['sessions'])==501 and rt['signals']=='63' and rt['passedE']=='54'
    assert rt['Remaining']==rt['invalid']==rt['missing']=='0' and usd(rt['Holdings'])==0.
    for j in range(8):assert rt['train'+str(j)]==mem['train'+str(j)]
    if k=='EQ':assert all(rt['error'+y]==mem['error'+y] for y in ('2022','2023'))
    assert int(rt['updateChosen'])+int(rt['updateOther'])==263
    decisions,plans=trace(k)
    orders=load(k+'.orders.json')
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    group={}
    for o in orders:group.setdefault(int(o['tag'].split('|')[1]),[]).append(o)
    assert set(group)==set(decisions[decisions.unidades>0].index)
    rows=[audit_fill(i,decisions.loc[i],group[i],k) for i in sorted(group)]
    df=pd.DataFrame(rows,columns='metodo i dia anio mes ticker inst lado contrato n minutos riesgo tope objetivo delta ratio medio cruce comision neto tension por_contrato'.split())
    assert int(rt['open'])==int(rt['close'])==len(df)==int(rt['updateChosen'])
    net=df.neto.sum()
    assert same(net,float(rt['net'])) and same(net,usd(q['statistics']['End Equity'])-10000)
    assert same(-df.comision.sum(),usd(rt['Fees']))
    assert (df.riesgo+df.comision/2<=10000+df.neto.cumsum().shift(1,fill_value=0)).all()
    info=dict(metodo=k,**m,ordenes=len(orders),saldo=usd(q['statistics']['End Equity']),residuo=rt['Remaining'],retrasos=rt['delayed'],falla_final=rt['refused'],sin_entrada=rt['miss_pick'],descartadas=rt['updateOther'])
    print(k,'conjunto',int((decisions.equiparables>0).sum()),'fechas',len(df),'entradas',int(df.n.sum()),'unidades',len(orders),'ordenes',rt['Remaining'],'residuales')
    return df,decisions,plans,info
if __name__=='__main__':
    for k in TAGS:
        if Path(k+'.dec.json').exists():check(k)

