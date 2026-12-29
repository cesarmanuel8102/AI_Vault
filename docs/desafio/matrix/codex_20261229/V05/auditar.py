from prep import *
from mf_signals_probe import fields,keep
import numpy as np,pandas as pd,sys
from collections import defaultdict
D=Path('resultado')
bench=pd.read_csv('ref/ordenes_TRES.csv').set_index('i').sort_index()
assert len(bench)==163 and bench.neto.sum()==1070
panel=pd.read_csv('ref/panel.csv')
prev={int(s.split()[0]):s.split() for s in js('ref/LIQ.log.json')}
ext=pd.read_csv('ref/pred_TRES.csv').query('orden==1')
univ={i:panel.loc[i,'ticker'] for i,row in prev.items() if row[3]!='CASH'}
assert len(univ)==63 and len(ext)==140 and set(univ).isdisjoint(ext.i)
univ.update(dict(zip(ext.i,ext.ticker)))
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
def money(v):return float(str(v).replace('$','').replace(',',''))
def decode(tag):
    text=read(tag+'.datos')
    rt=js(tag+'.qc.json')['runtimeStatistics']
    assert len(text)==int(rt['chars']) and sha(tag+'.datos').startswith(rt['mtHash'])
    a=pd.DataFrame([line.split(',') for line in text.split('|')],columns=fields)
    for col in fields:
        if col!='key':a[col]=pd.to_numeric(a[col].replace('-',np.nan))
    a.i=a.i.astype(int)
    assert len(a)==203 and dict(zip(a.i,a.key))==univ
    a=a.set_index('i').sort_index()
    assert a.mins.isin([149,329]).all()
    a['dia']=panel.dia
    a['mes']=a.dia.str[:7]
    a['ticker']=a.key
    a['negociable']=a.index.isin(bench.index)
    a['V4']=bench.neto
    a['stressV4']=bench.estres
    a['activa']=True if tag=='CTRL' else a[tag]>a.cost
    a['ejecutada']=a.negociable&a.activa
    assert (a['at'].notna()==a.ejecutada).all(),a.loc[a['at'].notna()!=a.ejecutada]
    return a
def run(tag):
    q=js(tag+'.qc.json')
    meta=js(tag+'.id.json')
    orders=js(tag+'.orders.json')
    rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and rt['LastDay']=='2026-12-24'
    assert all(q[k]==meta[k] for k in ['projectId','backtestId'])
    assert meta['sha256']==sha(tag+'.py') and meta['protocol']==sha('PROTOCOLO.md')
    assert all(sha(f)==v for f,v in meta['modules'].items())
    assert rt['countRows']=='4322' and rt['countLabels']=='881' and rt['learned']=='582'
    assert rt['Remaining']==rt['invalid']==rt['missing']==rt['no_universe']==rt['stale_universe']=='0' and money(rt['Holdings'])==0
    assert rt['considered']=='2217' and rt['vacant']=='686'
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    a=decode(tag)
    if tag!='CTRL':
        ctrl=decode('CTRL')
        cols=[c for c in fields if c not in ('i','at','dirH')]
        pd.testing.assert_frame_equal(ctrl[cols],a[cols],check_dtype=False)
    group=defaultdict(list)
    for o in sorted(orders,key=lambda z:z['id']):
        side,i,kind=o['tag'].split('|')
        group[int(i)].append(o)
    assert set(group)==set(a.index[a.ejecutada])
    rec=[];balance=10000
    for i,os in sorted(group.items()):
        t=bench.loc[i]
        ent,exit=os
        assert ent['symbol']['id']==exit['symbol']['id'] and ent['symbol']['value']==t.contrato
        assert ('C' if a.loc[i,'side']==1 else 'P')==t.contrato[-9]
        cross=0.
        for o,d,s,hm,px in [(ent,1,'E',1032,t.compra),(exit,-1,'X',t.salida,t.venta)]:
            assert o['type']==0 and o['quantity']==d and o['tag']==f'{s}|{i}|{t.tipo}'
            e=o['events'][-1]
            assert e['orderId']==o['id'] and e['status']=='filled' and e['fillQuantity']==d and e['orderFeeAmount']==1
            assert sum(int(x['fillQuantity']!=0) for x in o['events'])==1
            ts=pd.Timestamp(e['time'],tz='UTC',unit='s').tz_convert('America/New_York')
            assert str(ts.date())==t.dia and ts==pd.Timestamp(o['time']) and 100*ts.hour+ts.minute==hm
            k=o['orderSubmissionData']
            bid=k['bidPrice'];ask=k['askPrice']
            assert 0<bid<=ask and abs(e['fillPrice']-(ask if d==1 else bid))<1e-7 and abs(e['fillPrice']-px)<1e-7
            cross+=50*(ask-bid)
        assert t.compra*100+1<=balance and t.salida==a.loc[i,'at']
        pnl=round((t.venta-t.compra)*100-2,6)
        assert abs(t.neto-pnl)<1e-6 and abs(t.cruce-cross)<1e-6
        balance+=pnl
        rec.append(dict(i=i,tag=tag,dia=t.dia,mes=t.mes,anio=t.anio,ticker=t.ticker,contrato=t.contrato,salida=t.salida,neto=pnl,estres=t.estres,medio=t.medio,cruce=t.cruce,saldo=balance))
    assert balance==money(rt['Equity'])==money(q['statistics']['End Equity']) and -money(rt['Fees'])==len(orders)
    save(pd.DataFrame(rec),'ordenes_'+tag)
    save(a.reset_index(),'medicion_'+tag)
    print(tag,len(group),balance-10000, min((r['neto'] for r in rec),default=None),'con observacion',a.loc[a.negociable,['cost','RV','HIST','terminal','str60']].count().to_dict())
    return a,dict(tag=tag,proyecto=q['projectId'],id=q['backtestId'],codigo=meta['sha256'],ordenes=len(orders),saldo=balance)
if __name__=='__main__':
    for tag in sys.argv[1:]:run(tag)
