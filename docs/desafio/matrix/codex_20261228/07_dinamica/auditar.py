from pathlib import Path
import re,sys,json,hashlib
from collections import Counter,defaultdict
import numpy as np,pandas as pd
from datetime import date
root=Path('resultado')
root.mkdir(exist_ok=True)
def save(df,name):
    df.to_csv(root/(name+'.csv'),index=False)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
def usd(x):return float(str(x).replace(',','').replace('$',''))
ARMS='BASE MEM SUB ATM ITM SEM DEB CRE'.split()
refs=pd.read_csv('referencia/decisiones.csv')
refs['medio']=refs['mid']
refs['V3B']=refs.V3&refs.VAL
assert refs.dia.is_unique and len(refs)==63 and refs.V3.sum()==11 and refs.E.sum()==54 and refs.V3B.sum()==8
assert np.isclose(refs[refs.V3].neto.sum(),-12) and np.isclose(refs[refs.V3B].neto.sum(),71)
def decisions(tag):
    rows=[]
    for line in read(tag+'.dec.json'):
        index,reason,chosen,actual,names,pnl,*values=line.split()
        assert pnl=='pnl'
        row=dict(arm=tag,i=int(index),reason=reason,pick=chosen,actual=actual)
        used=[] if names=='none' else names.split(',')
        assert (reason=='ok')==bool(refs.loc[int(index),'E'])
        assert actual in used+['CASH']
        assert actual=='CASH' or chosen==actual
        if values!=['none']:
            for pair in values:
                key,val=pair.split('=')
                assert key in used and key not in row
                row[key]=float(val)
        assert len(used)==len([k for k in ARMS[2:] if k in row])
        rows.append(row)
    df=pd.DataFrame(rows).set_index('i').sort_index()
    assert df.index.tolist()==list(range(63))
    for f in ARMS[2:]:
        if f not in df:df[f]=np.nan
    return df
def trade(idx,kind,orders):
    orig=refs.loc[idx]
    mult=1 if kind=='SUB' else 100
    side=int(orig.lado)
    inventory=Counter()
    totals=Counter()
    ids=[];names=[];strikes=[];dates=[];entry=set();exit=set();fees=0;global_tags=set()
    for o in sorted(orders,key=lambda o:o['id']):
        tag,i,arg=o['tag'].split('|')
        assert int(i)==idx and arg==kind and tag in ('E','X')
        global_tags.add(tag)
        filled=[e for e in o['events'] if e['status'].lower() in ('filled','partiallyfilled')]
        assert len(filled)==1
        e=filled[0];qty=e['fillQuantity'];price=e['fillPrice']
        assert abs(qty)==1 and qty==o['quantity']
        ts=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
        assert str(ts.date())==orig.dia and ts==pd.Timestamp(o['time'])
        assert e['orderFeeAmount']==1.
        fees+=e['orderFeeAmount']
        data=o['orderSubmissionData']
        a,b=data['askPrice'],data['bidPrice']
        assert a>=b>0
        assert np.isclose(price,a if qty>0 else b,atol=1e-6,rtol=0),(idx,kind,price,b,a)
        sym=o['symbol']['value']
        id0=o['symbol']['id']
        inventory[id0]+=qty
        namestr=sym.split()[0]
        assert namestr==orig.ticker or (orig.ticker=='FB' and namestr=='META')
        if tag=='E':
            assert (ts.hour,ts.minute)==(10,32)
            entry.add(ts)
            names.append(('+' if qty>0 else '-')+sym)
            ids.append(id0)
            if kind=='SUB':assert side==qty
            else:
                m=re.search(r'(\d{6})([CP])(\d{8})$',sym)
                assert m
                right=1 if m[2]=='C' else -1
                assert right==(-side if kind=='CRE' else side)
                dte=(pd.Timestamp('20'+m[1])-pd.Timestamp(orig.dia)).days
                assert dte==0 if kind in ('ATM','ITM') else 5<=dte<=10
                dates.append(dte)
                strikes.append((int(m[3])*.001,qty))
            totals['debit']+=qty*mult*price
        else:
            assert id0 in ids and inventory[id0]==0
            exit.add(ts)
        totals['gross']-=qty*mult*price
        totals['mid']-=qty*mult*(a+b)/2
        totals['spread']+=mult*(a-b)/2
    assert global_tags=={'E','X'} and not any(inventory.values()) and len(entry)==len(exit)==1
    assert len(orders)==(4 if kind in ('DEB','CRE') else 2)
    assert len(set(ids))==len(ids)
    assert len(set(dates))<=1
    if kind in ('CRE','DEB'):
        assert abs(strikes[0][1]-strikes[1][1])==2
        width=abs(strikes[1][0]-strikes[0][0])*100
        assert 0<(totals['debit'] if kind=='DEB' else -totals['debit'])<width
    risk=width+totals['debit'] if kind=='CRE' else abs(totals['debit'])
    q1=orig.dia<'2022-04-01'
    limit=(271 if q1 else 435) if kind in ('ATM','ITM') else (697 if q1 else 942)
    if kind=='SUB':limit=orig.max_previo
    assert 0<risk<=limit+1.e-6,(idx,kind,risk,limit)
    mins=(next(iter(exit))-next(iter(entry))).total_seconds()/60
    assert mins>0
    net=round(totals['gross']-fees,6)
    assert abs(totals['mid']-totals['spread']-fees-net)<1.e-5
    return dict(i=idx,dia=orig.dia,anio=orig.anio,mes=orig.mes,ticker=orig.ticker,lado=side,inst=kind,contract=';'.join(sorted(names)),minutos=mins,riesgo=risk,limite=limit,medio=totals['mid'],cruce=totals['spread'],fee=fees,neto=net,tension=round(net-fees-totals['spread'],6))
def verify(tag,logs=True):
    q=read(tag+'.qc.json');r=read(tag+'.id.json');stat=q['statistics'];rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and q['backtestId']==r['backtestId'] and q['projectId']==r['projectId']
    assert r['sha256']==sha(tag+'.py') and r['protocol']==sha('PROTOCOLO.md')
    assert int(rt['sessions'])==501 and int(rt['signals'])==63 and int(rt['passedE'])==54
    assert rt['Remaining']==rt['invalid']=='0' and usd(rt['Holdings'])==0.
    orders=read(tag+'.orders.json')
    assert len({o['id'] for o in orders})==len(orders)==int(stat['Total Orders'])
    fills=defaultdict(list)
    for o in orders:
        typ,idx,k=o['tag'].split('|')
        assert k in ARMS[2:] and (tag in ARMS[:2] or k==tag)
        fills[int(idx),k].append(o)
    rows=[]
    for (i,k),group in sorted(fills.items()):
        row=trade(i,k,group)
        assert refs.loc[i,'E']
        rows.append(row)
    t=pd.DataFrame(rows,columns='i dia anio mes ticker lado inst contract minutos riesgo limite medio cruce fee neto tension'.split()).set_index('i')
    for name in ['neto','medio','cruce','fee','tension','riesgo','minutos']:t[name]=t[name].astype(float)
    assert t.index.is_unique and len(t)==int(rt['open'])==int(rt['close'])
    assert abs(float(rt['net'])-t.neto.sum())<1.e-4
    assert abs(usd(stat['End Equity'])-10000-t.neto.sum())<.01
    assert abs(usd(rt['Fees'])+t.fee.sum())<.01
    assert (t.riesgo+t.fee/2<=10000+t.tension.cumsum().shift(1,fill_value=0)).all()
    print(tag,len(t),'net',round(t.neto.sum(),3),'worst',t.neto.min(),'stress',round(t.tension.sum(),2),'orders',len(orders),'updates',rt['updateChosen'],rt['updateOther'])
    if not logs:return t
    d=decisions(tag)
    assert list(d.index[d.actual!='CASH'])==list(t.index)
    for i,row in t.iterrows():
        assert row.inst==d.loc[i,'actual'] and abs(row.neto-d.loc[i,row.inst])<1.e-5
    return t,d,rt
if __name__=='__main__':
    for k in sys.argv[1:] or ARMS:
        if Path(k+'.orders.json').exists():verify(k,Path(k+'.dec.json').exists())

