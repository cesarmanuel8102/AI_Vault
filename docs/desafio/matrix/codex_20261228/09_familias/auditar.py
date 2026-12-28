from generar import *
from collections import Counter
import re
import numpy as np
import pandas as pd
dst=Path('resultado')
dst.mkdir(exist_ok=True)
def save(t,n):t.to_csv(dst/(n+'.csv'),index=False,float_format='%.10g')
def js(f):return json.loads(read(f))
def usd(x):return float(str(x).replace(',','').replace('$',''))
def same(a,b):return np.isclose(a,b,rtol=0,atol=1.e-5)
ARMS=['VB','FAM','ZERO','SCAN']
def trace(k,tape):
    rows=[]
    for l in js(k+'.logs.json'):
        fields=l.split()
        if len(fields)==10:
            assert fields[5]=='none' and fields[4]=='CASH'
            fields.append('none')
        i,day,reason,pick,action,valid,risk,pnl,end,hit,values=fields
        i=int(i)
        z=tape.loc[i]
        assert day==z.dia
        live=[] if valid=='none' else valid.split(',')
        assert action=='CASH' or (action==pick and action in live)
        if day<'2024':assert pick==action=='CASH'
        if k in ['ZERO','SCAN']:assert action in ['ATM','ITM','CASH']
        assert (action=='CASH')==(int(end)==0)
        if action=='CASH':assert float(pnl)==0
        else:
            p={x.split('=')[0]:float(x.split('=')[1]) for x in values.split(',')}
            assert same(float(pnl),p[action])
        rows.append(dict(arm=k,i=i,dia=day,ticker=z.ticker,grupo=z.grupo,estado=reason,pick=pick,activo=action,n=len(live),riesgo=float(risk),neto=float(pnl),fin=int(end),mov=int(hit),sombra=values))
    d=pd.DataFrame(rows).sort_values('i').set_index('i')
    assert list(d.index)==list(tape.index if k=='SCAN' else tape[tape.grupo=='P'].index)
    return d

def reconstruct(k,idx,z,orders,d):
    side=z.lado;inventory=Counter();gross=mid=fee=entry=0.
    names=[];st=[];dates=set();starts=set();ends=set();ids=[]
    kind=('ATM' if z.dte==0 else 'SEM') if k=='VB' else d.loc[idx,'activo']
    mult=1 if kind=='SUB' else 100
    assert len(orders)==(4 if kind in ['CRE','DEB'] else 2)
    for o in sorted(orders,key=lambda u:u['id']):
        evs=[v for v in o['events'] if v['status'].lower() in ('filled','partiallyfilled')]
        assert len(evs)==1
        e=evs[0]
        qt=e['fillQuantity'];price=e['fillPrice'];sym=o['symbol']['value'];sid=o['symbol']['id']
        t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        assert abs(qt)==1 and same(qt,o['quantity']) and same(e['orderFeeAmount'],1.)
        assert t==pd.Timestamp(o['time']) and str(t.date())==z.dia
        h=o['orderSubmissionData'];b=h['bidPrice'];a=h['askPrice']
        assert a>=b>0 and same(price,a if qt>0 else b),(idx,price,a,b)
        tags=o['tag'].split('|')
        if k!='VB':assert tags[1:]==[str(idx),kind]
        assert sym.split()[0]==('META' if z.ticker=='FB' else z.ticker)
        inventory[sid]+=qt
        if tags[0]=='E':
            assert t.hour==10 and t.minute==32 and inventory[sid]==qt
            names.append(('+' if qt>0 else '-')+sym);entry+=price*mult*qt;starts.add(t)
            if kind=='SUB':assert side==qt
            else:
                m=re.search(r'(\d{6})([CP])(\d{8})$',sym)
                assert m
                right=1 if m[2]=='C' else -1
                assert right==(-side if kind=='CRE' else side)
                if kind not in ('CRE','DEB'):assert qt==1
                dt=(pd.Timestamp('20'+m[1])-pd.Timestamp(z.dia)).days
                assert (dt==0 if kind in ('ATM','ITM') else 5<=dt<=10)
                st.append(int(m[3])/1000);dates.add(dt)
                if k=='VB':
                    assert dt==z.dte and int(m[3])==z.strike and int(tags[2])==side
                    assert float(tags[-1])<=(z.D if dt==0 else z.W)+1.e-5
        else:
            assert tags[0] in ('X','T') and inventory[sid]==0
            ends.add(t)
        gross-=qt*mult*price
        mid-=qt*mult*(a+b)/2
        fee+=e['orderFeeAmount'];ids.append(o['id'])
    assert len(starts)==len(ends)==1 and not any(inventory.values()) and len(dates)<=1
    fr=next(iter(starts));to=next(iter(ends))
    assert fr<to
    risk=abs(entry)
    if kind in ('DEB','CRE'):
        width=abs(st[0]-st[1])*100
        assert 0<(entry if kind=='DEB' else -entry)<width and sum(t.startswith('+') for t in names)==1
        if kind=='CRE':risk=width+entry
    limit=(z.D if z.dte==0 else z.W) if kind=='SUB' else (z.D if kind in ('ATM','ITM') else z.W)
    assert 0<risk<=limit+1.e-5
    if k!='VB':
        assert same(risk,d.loc[idx,'riesgo']) and same(gross-fee,d.loc[idx,'neto']) and d.loc[idx,'fin']==100*to.hour+to.minute
    return dict(arm=k,i=idx,dia=z.dia,mes=z.dia[:7],anio=z.dia[:4],grupo=z.grupo,ticker=z.ticker,lado=side,inst=kind,contrato=';'.join(sorted(names)),ids=' '.join(map(str,ids)),salida=to.strftime('%H:%M'),riesgo=risk,tope=limit,medio=mid,cruce=mid-gross,fee=fee,neto=gross-fee,tension=gross-2*fee-(mid-gross))

def audit(k,tape):
    m=js(k+'.id.json');q=js(k+'.qc.json');r=q['runtimeStatistics'];s=q['statistics']
    assert m['sha256']==sha(k+'.py') and m['protocol']==sha('PROTOCOLO.md')
    assert q['completed'] and q['progress']==1 and all(m[key]==q[key] for key in ('projectId','backtestId'))
    assert r['LastDay']=='2026-12-24' and r['Remaining']==r['invalid']=='0' and usd(r['Holdings'])==0.
    orders=js(k+'.orders.json')
    assert len(orders)==len({o['id'] for o in orders})==int(s['Total Orders'])
    d=trace(k,tape) if k!='VB' else None
    if d is not None:
        old=js('ref/FAM.qc.json')['runtimeStatistics']
        base=int(old['train0'])
        known=d[d.grupo=='P']
        training=[]
        for j,period in enumerate(pd.period_range('2022Q1','2026Q4',freq='Q')):
            number=base+int(known.loc[known.dia<str(period.start_time.date()),'n'].sum())
            code='train'+str(j)
            if j<8:assert number==int(old[code])
            if j==8:assert number==3870
            if code in r:assert int(r[code])==number
            training.append(dict(arm=k,trimestre=str(period),reconstruido=number,qc=r.get(code,'')))
        assert int(r['countRows'])==base+int(known.n.sum())
        save(pd.DataFrame(training),'entrenamiento_'+k)
        assert all(np.allclose(np.fromstring(r['error'+str(y)],sep=' '),np.fromstring(old['error'+str(y)],sep=' ')) for y in (2022,2023) if 'error'+str(y) in r)
    lookup={day:i for i,day in enumerate(tape.dia)}
    groups={}
    for o in orders:
        day=str(pd.Timestamp(o['time']).tz_convert('America/New_York').date())
        assert day>='2024-01-01'
        i=lookup[day]
        groups.setdefault(i,[]).append(o)
    cols='arm i dia mes anio grupo ticker lado inst contrato ids salida riesgo tope medio cruce fee neto tension'.split()
    trades=pd.DataFrame([reconstruct(k,i,tape.loc[i],groups[i],d) for i in sorted(groups)],columns=cols)
    for c in cols[-7:]:trades[c]=trades[c].astype(float)
    if d is not None:
        assert set(groups)==set(d.index[d.activo!='CASH'])
        entry_ids={int(o['tag'].split('|')[1]) for o in orders if o['tag'].startswith('E|')}
        exit_ids={int(o['tag'].split('|')[1]) for o in orders if o['tag'].startswith('X|')}
        assert set(groups)==entry_ids==exit_ids
        if 'open' in r:assert int(r['open'])==len(entry_ids)
        assert len(groups)==int(r['close']) and same(trades.neto.sum(),float(r['net']))
    else:
        assert len(groups)==int(r['orders_in'])==int(r['orders_out'])
        assert (trades.grupo=='P').all()
    assert same(10000+trades.neto.sum(),usd(s['End Equity'])) and same(-trades.fee.sum(),usd(r['Fees']))
    assert (trades.riesgo+trades.fee/2<=10000+trades.neto.cumsum().shift(1,fill_value=0)).all()
    print(k,'sesiones',r['eval'],'órdenes',len(orders),'entradas',len(groups),'residuo',r['Remaining'],'neto',round(trades.neto.sum(),2),'peor',trades.neto.min())
    return trades,d,dict(arm=k,**m,n=len(groups),sesiones=r['eval'],saldo=usd(s['End Equity']),ordenes=len(orders),residuo=r['Remaining'],sin_cierre_observado=r.get('missing',r.get('missing_exit')),retrasos=r.get('late',r.get('late_trade')),fallo_entrada=r.get('miss_pick',r.get('rawMiss')))
if __name__=='__main__':
    t=pd.read_csv('panel.csv')
    for k in ARMS:
        if k=='VB' or Path(k+'.logs.json').exists():audit(k,t)



