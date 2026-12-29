from prep import *
from mf_signals_v6 import KIN,fields
import numpy as np,pandas as pd
from collections import defaultdict
D=Path('resultado')
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
def money(v):return float(str(v).replace('$','').replace(',',''))
bench=pd.read_csv('ref/ordenes_TRES.csv').set_index('i').sort_index()
tape=pd.read_csv('ref/medicion_CTRL.csv').set_index('i').sort_index()
assert len(bench)==163 and bench.neto.sum()==1070
def decode():
    text=read('DYN.datos')
    rt=js('DYN.qc.json')['runtimeStatistics']
    assert len(text)==int(rt['chars']) and sha('DYN.datos').startswith(rt['mtHash'])
    a=pd.DataFrame([line.split(',') for line in text.split('|')],columns=fields)
    for col in fields:
        if col not in ['key','base','chosen']:a[col]=pd.to_numeric(a[col].replace('-',np.nan))
    a=a.set_index('i').sort_index()
    assert a.index.equals(tape.index) and len(a)==203
    assert (a[['key','side','mins']]==tape[['key','side','mins']]).all().all()
    assert (a.index.isin(bench.index)==a.move.notna()).all()
    assert np.allclose(a.move.loc[bench.index],tape.dirH.loc[bench.index])
    assert (a.past==a.move.notna().cumsum()-a.move.notna().astype(int)).all()
    assert (a.loc[bench.index,'base']==bench.tipo).all()
    for i,t in a.iterrows():
        k=t.base
        if i in bench.index:
            b=bench.loc[i]
            assert t[k+'_net']==b.neto and t[k+'_cross']==b.cruce and t[k+'_at']==b.salida and abs(t[k+'_ask']-100*b.compra)<1e-6
            assert abs(t.spot+t.time+t.edge-b.medio)<1e-4
        if t.past<20:assert t.chosen==t.base
        elif pd.notna(t[k+'_ev']):assert t[t.chosen+'_ev']==max(t[j+'_ev'] for j in KIN if pd.notna(t[j+'_ev']))
    a['dia']=tape.dia
    a['mes']=tape.mes
    save(a.reset_index(),'decisiones')
    return a
def run(a,tag):
    prefix='ref/TRES' if tag=='V4' else 'DYN'
    q=js(prefix+'.qc.json')
    meta=js(prefix+'.id.json')
    orders=js(prefix+'.orders.json')
    rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and rt['LastDay']=='2026-12-24'
    assert all(q[k]==meta[k] for k in ['projectId','backtestId'])
    assert meta['sha256']==sha(prefix+'.py') and meta['protocol']==sha('ref/PROTOCOLO.md' if tag=='V4' else 'PROTOCOLO.md')
    assert all(sha(f)==v for f,v in meta['modules'].items())
    assert rt['countRows']=='4322' and rt['countLabels']=='881' and rt['learned']=='582'
    assert rt['Remaining']==rt['invalid']==rt['missing']==rt['no_universe']==rt['stale_universe']=='0' and money(rt['Holdings'])==0
    assert rt['considered']=='2217' and rt['vacant']=='686'
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    group=defaultdict(list)
    for o in sorted(orders,key=lambda z:z['id']):
        side,i,kind=o['tag'].split('|')
        group[int(i)].append(o)
    pick='base' if tag=='V4' else 'chosen'
    assert set(group)=={i for i,t in a.iterrows() if pd.notna(t[t[pick]+'_net'])}
    rec=[];balance=10000
    for i,os in sorted(group.items()):
        t=bench.loc[i]
        row=a.loc[i]
        kind=row[pick]
        ask=row[kind+'_ask']
        pout=row[kind+'_net']
        out=row[kind+'_at']
        ent,exit=os
        contract=ent['symbol']['value']
        assert ent['symbol']['id']==exit['symbol']['id']
        assert ('C' if row.side==1 else 'P')==contract[-9] and contract[-15:-9]==t.dia[2:].replace('-','')
        assert contract[:-15].strip()==t.contrato[:-15].strip()
        if tag=='V4':assert contract==t.contrato
        cross=0.
        for o,d,s,hm,px in [(ent,1,'E',1032,ask/100),(exit,-1,'X',out,(ask+pout+2)/100)]:
            assert o['type']==0 and o['quantity']==d and o['tag']==f'{s}|{i}|{kind}'
            e=o['events'][-1]
            assert e['orderId']==o['id'] and e['status']=='filled' and e['fillQuantity']==d and e['orderFeeAmount']==1
            assert sum(int(x['fillQuantity']!=0) for x in o['events'])==1
            ts=pd.Timestamp(e['time'],tz='UTC',unit='s').tz_convert('America/New_York')
            assert str(ts.date())==t.dia and ts==pd.Timestamp(o['time']) and 100*ts.hour+ts.minute==hm
            k=o['orderSubmissionData']
            bid=k['bidPrice'];ask0=k['askPrice']
            assert 0<bid<=ask0 and abs(e['fillPrice']-(ask0 if d==1 else bid))<1e-7 and abs(e['fillPrice']-px)<1e-7
            cross+=50*(ask0-bid)
        assert ask+1<=balance and abs(row[kind+'_cross']-cross)<1e-6
        balance+=pout
        rec.append(dict(i=i,tag=tag,dia=t.dia,ticker=t.ticker,contrato=contract,tipo=kind,compra=ask/100,venta=(ask+pout+2)/100,salida=out,neto=pout,estres=pout-cross-2,cruce=cross,saldo=balance))
    assert balance==money(rt['Equity'])==money(q['statistics']['End Equity']) and -money(rt['Fees'])==len(orders)
    if tag=='DYN':assert int(rt['DYNnet'])==balance-10000
    save(pd.DataFrame(rec),'ordenes_'+tag)
    print(tag,len(group),balance-10000,min(r['neto'] for r in rec),meta['projectId'],meta['backtestId'])
if __name__=='__main__':
    a=decode()
    for tag in ['V4','DYN']:run(a,tag)
