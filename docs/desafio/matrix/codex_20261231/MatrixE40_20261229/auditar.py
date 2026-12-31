from prep import *
import ast
import pandas as pd
import numpy as np
from collections import Counter
from pathlib import Path
V=Path('D:/MatrixV15_20261229')
D=Path('resultado')
D.mkdir(exist_ok=True)
arms=['V14-E','E40']
def usd(x):return float(x.replace('$','').replace(',',''))
def checks():
    for tag in ('CINTA','E40'):
        m=js(tag+'.id.json');q=js(tag+'.qc.json')
        assert all(m[k]==q[k] for k in ('projectId','backtestId')) and q['completed'] and q['progress']==1
        assert m['protocol']==sha('PROTOCOLO.md') and m['sha256']==sha(tag+'.py')
        for k,h in m['modules'].items():assert sha(k)==h,k
        r=q['runtimeStatistics']
        assert r['invalid']=='0'
        print('QC',tag,m['projectId'],m['backtestId'],r['LastDay'],r['sessions'])
        if tag=='CINTA':
            assert int(q['statistics']['Total Orders'])==0
            tape=r
    assert r['LastDay']==tape['LastDay'] and r['sessions']==tape['sessions']==r['eval']
    yy=list(map(int,r['YearDays'].split(',')))
    assert sum(yy[:2])==501 and sum(yy)==int(r['sessions']) and sum(yy[2:]) in (749,750)
    print('Cobertura', yy, {k:r[k] for k in ('Remaining','invalid','stale_universe','no_universe','missing','considered','signals','chars')})
    assert all(int(r[k])==0 for k in ('Remaining','invalid','stale_universe','no_universe'))
    assert len(read('E40.datos'))==int(r['chars']) and sha('E40.datos').startswith(r['mtHash'])
    return r,q
def readcash(rt):
    sig=sum([ast.literal_eval(read(f'mf_signals_{year}.py').split('=',1)[1]) for year in range(2022,2027)],[])
    assert len(sig)==int(rt['signals'])==len(set(x[0] for x in sig))
    data=[];ids=[]
    for line in read('E40.datos').split('|'):
        header,*tail=line.split('/')
        i,k,d,tag,vol,strike,a,b,e,eq,sign,*rest=header.split(',')
        i=int(i);d=int(d);day=sig[i][0]
        assert len(tail)==7 and len(rest)==6 and d in (-1,1)
        ids.append(i)
        quotes={}
        for t,v in zip([632,636,637,638,639,640,641],tail):
            if v=='-':continue
            ask,bid,width,end,lag=map(int,v.split(','))
            assert 0<min(ask,bid) and min(width,lag)>=0 and t<end-lag<=692
            quotes[t]=(ask,bid,width,end,lag)
        if 632 not in quotes:
            assert not quotes
            continue
        scanner=int(int(tag)>0)
        for method in arms:
            t=632 if scanner else (638 if method=='V14-E' else 640) if int(e)==1 and 638 in quotes else 0
            buy,sale,w,end,lag=quotes.get(t,(0,0,0,0,0))
            trade=int(t in quotes)
            data.append(dict(dia=day,i=i,metodo=method,ticker=k,tipo='call' if d==1 else 'put',strike=int(strike),S=scanner,E=int(e),trade=trade,entrada=t*trade,fin=end,demora=lag,prima=buy,sale=sale,ancho=w,neto=sale-buy-2*trade,estres=sale-buy-4*trade-w/2))
    assert sorted(set(ids))==ids and len(ids)==int(rt['learn15'].split(',')[-1])
    df=pd.DataFrame(data)
    assert not df.duplicated(['dia','metodo']).any()
    for j,label in enumerate(['all','ex']):
        u=df if not j else df[df.ticker!='NVDA']
        for method,index in zip(arms,[0,23]):
            m=u[(u.metodo==method)&(u.trade==1)]
            chk=list(map(int,rt[f'arms{j}{index//4}'].split(';')[index%4].split(',')))
            assert [len(m),m.neto.sum(),m.neto.min()]==chk,(label,method,chk)
        prior=pd.read_csv(V/'resultado'/('detalle_'+label+'.csv'))
        prior=prior[prior.metodo.isin(arms)].set_index(['dia','metodo']).sort_index()
        test=u[(u.dia>='2024')&(u.dia<='2026-12-24')].set_index(['dia','metodo']).sort_index()
        assert prior.index.equals(test.index),(label,prior.index.symmetric_difference(test.index))
        for k in ('ticker','tipo','S','trade','entrada','fin','demora','prima','sale','ancho','neto','estres'):
            assert (prior[k]==test[k]).all(),(label,k,test[prior[k]!=test[k]].head())
        assert (prior.contrato.str[-8:].astype(int)==test.strike).all()
        print('Control histórico idéntico',label,len(test)//2,'oportunidades')
    return df[(df.dia<'2024')|(df.dia>'2026-12-24')].copy()
def fills(df,rt,q):
    z=df[(df.metodo=='E40')&(df.trade==1)].set_index('i')
    orders=js('E40.orders.json')
    assert len(orders)==len({o['id'] for o in orders})==int(q['statistics']['Total Orders'])==len(z)*2
    assert len(orders)==-usd(rt['Fees'])
    pos=None;cash=10000;seen=set()
    for o in orders:
        e=o['events'][-1]
        assert e['status']=='filled' and sum(t['fillQuantity']!=0 for t in o['events'])==1
        side,i,k=o['tag'].split('|');i=int(i);assert k in ('ATM','ITM')
        x=z.loc[i]
        t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        assert t==pd.Timestamp(o['time']) and str(t.date())==x.dia
        sym=o['symbol']['value']
        assert sym[-15:-9]==t.strftime('%y%m%d') and int(sym[-8:])==x.strike and sym[-9]==x.tipo[0].upper()
        assert sym[:-15].strip()==x.ticker or {x.ticker,sym[:-15].strip()}=={'FB','META'}
        if side=='E':
            assert pos is None and i not in seen
            pos=(i,sym);seen.add(i);qty=1;minute=x.entrada;px=x.prima
        else:
            assert side=='X' and pos==(i,sym)
            pos=None;qty=-1;minute=x.fin;px=x.sale
        assert t.hour*60+t.minute==minute
        assert o['type']==0 and o['quantity']==e['fillQuantity']==qty and e['orderFeeAmount']==1
        quote=o['orderSubmissionData']
        assert 0<quote['bidPrice']<=quote['askPrice']
        assert abs(e['fillPrice']-quote['askPrice' if qty==1 else 'bidPrice'])<1e-7 and abs(100*e['fillPrice']-px)<1.e-5
        cash-=qty*px+1
        assert cash>=0
    assert set(z.index)==seen and pos is None and usd(rt['Holdings'])==0
    assert cash==usd(rt['Equity'])==usd(q['statistics']['End Equity'])==10000+z.neto.sum()
    print('Órdenes conciliadas',len(orders),'saldo nativo',cash,'comisiones',rt['Fees'])
def summary(x):
    v=x[x.trade==1];pn=v.neto
    nav=np.r_[10000,10000+pn.cumsum()]
    peak=np.maximum.accumulate(nav)
    return dict(n=len(v),gana=int((pn>0).sum()),base=int(v.S.sum()),rescates=len(v)-int(v.S.sum()),neto=pn.sum(),estres=v.estres.sum(),peor=pn.min(),dd=min(nav-peak),dd_pct=round(100*min(nav/peak-1),5),retrasos=int((v.demora>0).sum()))
def analyze(z,rt):
    out=[];diffs=[]
    z.drop(columns=['prima','sale','ancho']).to_csv(D/'operaciones.csv',index=False)
    for subset,mask in [('2022-23',z.dia<'2024'),('2022',z.dia.str.startswith('2022')),('2023',z.dia.str.startswith('2023')),('posterior',z.dia>'2026-12-24')]:
        if subset=='posterior' and rt['LastDay']<='2026-12-24':continue
        for label,u in [('all',z[mask]),('ex',z[mask&(z.ticker!='NVDA')])]:
            books=[u[u.metodo==m].set_index('dia').sort_index() for m in arms]
            a,b=books
            assert a.index.equals(b.index) and (b.trade<=a.trade).all()
            for m,c in zip(arms,books):
                out.append(dict(periodo=subset,universo=label,metodo=m,casos=len(a),**summary(c)))
            diff=b.neto-a.neto
            result=dict(periodo=subset,universo=label,delta=diff.sum(),delta_estres=(b.estres-a.estres).sum(),sin_mejor=diff.sum()-max([0,*diff]),cambian=int((a.entrada!=b.entrada).sum()),omitidas=int(a.trade.sum()-b.trade.sum()),mejoran=int((diff>0).sum()),empeoran=int((diff<0).sum()))
            if subset=='2022-23':
                s=diff.groupby(diff.index.str[:7]).sum().reindex(pd.period_range('2022-01','2023-12',freq='M').astype(str),fill_value=0)
                draws=np.random.default_rng(152912).choice(s.to_numpy(),size=(50000,24)).sum(axis=1)
                result['lo'],result['hi']=np.quantile(draws,[.025,.975])
            diffs.append(result)
    for name,rs in [('resumen',out),('diferencias',diffs)]:
        t=pd.DataFrame(rs)
        t.to_csv(D/(name+'.csv'),index=False)
        print(t.to_string(index=False))
if __name__=='__main__':
    rt,q=checks()
    z=readcash(rt)
    fills(z,rt,q)
    analyze(z,rt)

