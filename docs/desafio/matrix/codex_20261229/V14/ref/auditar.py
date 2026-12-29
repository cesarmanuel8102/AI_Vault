from prep import *
import numpy as np,pandas as pd
from collections import Counter
from mf_signals_2022 import ROWS_2022
from mf_signals_2023 import ROWS_2023
from mf_signals_2024 import ROWS_2024
from mf_signals_2025 import ROWS_2025
from mf_signals_2026 import ROWS_2026
signals=ROWS_2022+ROWS_2023+ROWS_2024+ROWS_2025+ROWS_2026
D=Path('resultado')
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
def money(x):return float(x.replace('$','').replace(',',''))
def verify(tag,pre,protocol):
    m=js(pre+'.id.json');q=js(pre+'.qc.json')
    assert all(m[k]==q[k] for k in ['projectId','backtestId']) and q['completed'] and q['progress']==1
    assert m['sha256']==sha(pre+'.py') and m['protocol']==sha(protocol)
    for k,h in m['modules'].items():assert h==sha('ref/'+k if tag!='V12' and Path('ref/'+k).exists() else k)
    rt=q['runtimeStatistics']
    assert all(int(rt[k])==0 for k in ('Remaining','invalid','missing','stale_universe','no_universe'))
    assert rt['learned']=='582' and rt['considered']=='2217' and rt['eval']=='749' and rt['LastDay']=='2026-12-24'
    orders=js(pre+'.orders.json')
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])==-money(rt['Fees'])
    flow=[];pos=Counter();cash=10000
    for o in orders:
        e=o['events'][-1]
        side,i,k=o['tag'].split('|')
        i=int(i)
        d=1 if side=='E' else -1
        assert e['status']=='filled' and sum(v['fillQuantity']!=0 for v in o['events'])==1
        assert o['type']==0 and e['fillQuantity']==o['quantity']==d and e['orderFeeAmount']==1
        t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        assert t==pd.Timestamp(o['time']) and str(t.date())==signals[i][0]
        minute=t.hour*60+t.minute
        assert (minute==632 if d==1 else minute>632)
        contract=o['symbol']['value']
        assert contract[-15:-9]==t.strftime('%y%m%d')
        pos[contract]+=d
        assert 0<=pos[contract]<=2 and len([v for v in pos.values() if v])<=1
        qd=o['orderSubmissionData']
        b=qd['bidPrice'];a=qd['askPrice']
        assert a>=b>0 and abs(e['fillPrice']-(a if d>0 else b))<1.e-7
        price=round(100*e['fillPrice']);cash-=d*price+1
        assert cash>=0
        flow.append(dict(i=i,dia=signals[i][0],sym=contract,minute=minute,side=d,prima=price,flujo=-price*d-1,anchura=round((a-b)*100),saldo=cash))
    assert not any(pos.values()) and money(rt['Equity'])==cash==money(q['statistics']['End Equity']) and money(rt['Holdings'])==0
    df=pd.DataFrame(flow)
    save(df,'ordenes_'+tag)
    print(tag,len(df),cash-10000,q['backtestId'])
    return df
labels=['all','ex']
def refdata():
    a=pd.read_csv('ref/ordenes_V4.csv').set_index('i')
    assert len(a)==163 and a.neto.sum()==1070
    assert sha('ref/AUD.datos').startswith(js('ref/AUD.qc.json')['runtimeStatistics']['mtHash'])
    assert sha('ref/V10.datos').startswith(js('ref/V10.qc.json')['runtimeStatistics']['mtHash'])
    for tag,key,pr in [('V4','TRES','4'),('V10','V10','10'),('V11','V11','')]:
        native=verify(tag,'ref/'+key,'ref/PROTOCOLO'+pr+'.md')
        ref=pd.read_csv('ref/detalle.csv')
        num={'V4':'V4','V10':'V10','V11':'RFO'}[tag]
        z=ref[(ref.metodo==num)&(ref.muestra=='all')&(ref.compra==1)].set_index('i')
        g=native.groupby('i')
        assert g.flujo.sum().equals(z.neto.astype('int64')) or (g.flujo.sum()==z.neto).all()
        assert (g.sym.first()==z.contrato).all()
    return a
def parse(t):
    head,*exits=t.split('/')
    k,*vals=head.split(',')
    f,y,z,*x=map(int,vals)
    u=dict(k=k,flags=f,y=[y/10000,z/10000],valid=bool(x),orig=f&1,rank=[bool(f&2),bool(f&4)])
    if x:u['h']=x[0]
    if f and x:
        assert len(x)==4
        _,bits,prem,trig=x
        two,b0,b1,f0,f1,g0,g1,d=[(bits>>j)&1 for j in range(8)]
        u.update(two=two,big=[b0,b1],fast=[f0,f1],alt=[g0,g1],d=d,trig=trig,prem=prem)
        for key,ex in zip('HFT',exits):
            if not ex:u[key]=u['H'];continue
            vs=list(map(int,ex.split(',')))
            hm,pnl,cost,late=vs[:4]
            u[key]=dict(hm=hm,z=pnl,c=cost,l=late,z2=vs[4] if len(vs)>4 else pnl,c2=vs[5] if len(vs)>4 else cost,l2=vs[6] if len(vs)>4 else late)
        assert u['H']['z']==u['h']
    return u
def readlog():
    rt=js('V12.qc.json')['runtimeStatistics']
    assert sha('V12.datos').startswith(rt['mtHash']) and len(read('V12.datos'))==int(rt['chars'])
    days={}
    for line in read('V12.datos').split('|'):
        i,*ts=line.split(';');i=int(i)
        pool=[parse(t) for t in ts]
        assert len({p['k'] for p in pool})==len(pool)
        (base,)=[p for p in pool if p['orig']]
        days[i]=(base,pool)
    print('QC',rt['learn12'],len(days))
    assert len(days)==203 and list(days)==sorted(days)
    return days
def check(a,days):
    src=js('ref/AUD.datos')
    ten=pd.read_csv('ref/contrafactual.csv').set_index('i')
    for j,lab in enumerate(labels):
        old=pd.read_csv('ref/predicciones_'+lab+'.csv').set_index('i')
        assert [t[0] for t in src[lab]['pred']]==list(old.index)
        np.testing.assert_allclose([t[5] for t in src[lab]['pred']],old.R,atol=1e-6)
        hist=[];keys=[]
        for i,(b,allp) in days.items():
            if j and b['k']=='NVDA':continue
            pool=[p for p in allp if not(j and p['k']=='NVDA')]
            best=sorted(pool,key=lambda p:(-p['y'][j],p['k']))[0]
            assert [p for p in allp if p['rank'][j]]==[best]
            for p in pool:
                if p['flags'] and p['valid']:
                    if not len(hist)<20:
                        assert p['big'][j]==int(p['y'][j]>max(0,np.percentile(hist[-20:],75)))
                    else:assert not p['big'][j]
            hist.append(b['y'][j])
            if not b['valid']:continue
            keys.append(i);t=a.loc[i];v=ten.loc[i]
            assert b['k']==t.ticker and b['h']==t.neto and b['prem']==round(100*t.compra)
            assert b['H']['hm']==t.salida//100*60+t.salida%100 and b['H']['c']==2*t.cruce and b['H']['l']==v.HLnet
            assert abs(b['y'][j]-old.loc[i,'R'])<1.e-6
            for fast,field in [('fast','rel'),('alt','joint')]:
                flag=int(v.cut and v[('e' if j else '')+field]<=0)
                assert flag==b[fast][j],(i,j,field)
                if flag:assert b['F']['z']==v.Fnet and b['F']['l']==v.FLnet
        assert list(old.index)==keys
        print(lab,'score+exit matched',len(keys))
def maskname(m):return ''.join(k for t,k in enumerate('ABCD') if m&(1<<t)) or 'V4'
def construct(p,j,m,extra=None):
    valid=p['valid'];score=p['y'][j]
    take=valid and not(m&4 and score<=0)
    if extra in ('V10','V10R','V11R','Cjoint'):
        take=valid and (extra in ('V10','V10R') or score>0)
    if not take:return (0,0,0,0,0,0,0,0,'-')
    n=1+int(bool(m&2 and p['two'] and p['big'][j]))
    fast=bool(m&4 and p['fast'][j])
    if extra=='V10R':fast=bool(p['fast'][j])
    if extra in ('V10','Cjoint'):fast=bool(p['alt'][j])
    choice='F' if fast else 'T' if extra=='Ext' or (m&8 and p['d']) else 'H'
    a=p[choice]
    z=a['z']+(n-1)*a['z2']
    stress=z-2*n-(a['c']+(n-1)*a['c2'])/2
    return (1,n,n*p['prem'],z,stress,a['l']+(n-1)*a['l2'],a['hm'],a['z2'],choice)
def reconstruct(days,lab):
    j=labels.index(lab);rows=[];poolrecords=[]
    rt=js('V12.qc.json')['runtimeStatistics']
    for i,(b,pool) in days.items():
        if j and b['k']=='NVDA':continue
        pool=[p for p in pool if not(j and p['k']=='NVDA')]
        top=next(r for r in pool if r['rank'][j])
        for p in pool:poolrecords.append(dict(i=i,dia=signals[i][0],ticker=p['k'],original=p is b,top=p is top,score=p['y'][j],valid=p['valid'],h3=p.get('h',None)))
        for m,extra in [(k,None) for k in range(16)]+[(0,k) for k in ['V10','V10R','V11R','Cjoint','Ext']]:
            p=top if m&1 else b
            trade,n,premium,net,stress,late,hm,second,way=construct(p,j,m,extra)
            d=signals[i][0]
            rows.append(dict(muestra=lab,i=i,dia=d,year=int(d[:4]),mes=d[:7],metodo=extra or maskname(m),original=b['k'],ticker=p['k'],valid=p['valid'],score=p['y'][j],h3=p.get('h'),trade=trade,n=n,prima=premium,neto=net,estres=stress,demora=late,minuto=hm,segunda=second,salida=way,doble_posible=p.get('two',0),trigger=p.get('trig',0),extiende=p.get('d',0),limite=p.get('big',[0,0])[j]))
    df=pd.DataFrame(rows);save(df,'detalle_'+lab)
    pooldf=pd.DataFrame(poolrecords);save(pooldf,'candidatas_'+lab)
    for m in range(16):
        t=df[(df.metodo==maskname(m))&(df.trade==1)]
        assert list(map(int,rt['arms'+str(j)+str(m//4)].split(';')[m%4].split(',')))==[len(t),t.neto.sum(),t.neto.min() if len(t) else 0]
    ref=pd.read_csv('ref/detalle.csv')
    for name,num in [('V4','V4'),('V10R','V10R'),('V10','V10'),('V11R','R')]:
        x=df[df.metodo==name].set_index('i')
        y=ref[(ref.muestra==lab)&(ref.metodo==num)].set_index('i')
        for col in ['neto','estres','demora']:
            assert (x.loc[y.index,col]==y[col]).all() and (x.loc[~x.index.isin(y.index),col]==0).all()
    if not j:
        native=verify('V12','V12','PROTOCOLO.md')
        sub=df[(df.metodo=='ABCD')&(df.trade==1)].set_index('i')
        g=native.groupby('i')
        assert (g.flujo.sum()==sub.neto).all() and (g.side.size()==sub.n*2).all()
        assert (native[native.side==1].groupby('i').prima.sum()==sub.prima).all()
        assert (native[native.side==-1].groupby('i').minute.min()==sub.minuto).all()
        assert (sub.neto-2*sub.n-g.anchura.sum()/2==sub.estres).all()
    return df,pooldf
if __name__=='__main__':
    a=refdata();days=readlog();check(a,days)
    for lab in labels:reconstruct(days,lab)

