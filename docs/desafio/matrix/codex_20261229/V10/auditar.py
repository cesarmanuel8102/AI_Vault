from prep import *
from mf_signals_v10 import fields,scores
import numpy as np,pandas as pd
from collections import defaultdict
D=Path('resultado')
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
def money(v):return float(str(v).replace('$','').replace(',',''))
bench=pd.read_csv('ref/ordenes_TRES.csv').set_index('i').sort_index()
tape=pd.read_csv('ref/atribucion.csv').set_index('i').sort_index()
assert len(bench)==163 and bench.neto.sum()==1070
def decode():
    text=read('V10.datos')
    rt=js('V10.qc.json')['runtimeStatistics']
    assert len(text)==int(rt['chars']) and sha('V10.datos').startswith(rt['mtHash'])
    a=pd.DataFrame([line.split(',') for line in text.split('#')[0].split('|')],columns=fields)
    for col in fields:
        if col not in ['ticker','status']:a[col]=pd.to_numeric(a[col].replace('-',np.nan))
    a=a.set_index('i')
    assert a.index.equals(bench.index) and len(a)==163 and bench.dia.is_monotonic_increasing
    assert (a.ticker==tape.key).all() and (a.side==tape.side).all()
    assert (a.Hnet==bench.neto).all() and (a.Hhm==bench.salida).all() and (a.Hcross==bench.cruce).all()
    assert (a.cut==((a.status=='eligible') & (a.move<=0))).all()
    assert ((a.status=='closed')==(a.Hhm<=1047)).all()
    assert ((a.status=='pending')==((a.Hhm>1047)&(a.trigger<=1047))).all()
    assert (a.Fhm<=a.Hhm).all() and (a.HLhm>a.Hhm).all() and (a.FLhm>a.Fhm).all()
    assert (a.loc[a.status.isin(['pending','closed']),'Fnet']==a.loc[a.status.isin(['pending','closed']),'Hnet']).all()
    assert (a.Fhm[a.status=='eligible']>=1048).all()
    assert (a.Thm>=1132).all()
    a['dia']=bench.dia
    a['mes']=bench.mes
    a['grupo']=tape.grupo
    for c in ('net','cross','hm'):
        a['V'+c]=a['F'+c].where(a.cut==1,a['H'+c])
    assert (a.retain==((a.cut==1)&(a.u5>0)&(a.q5>0))).all()
    prior=pd.read_csv('ref/contrafactual.csv').set_index('i')
    for c in set(prior.columns)&set(a.columns)-{'first'}:
        pd.testing.assert_series_equal(prior[c],a[c],check_dtype=False)
    for c in ('net','cross','hm'):
        a['W'+c]=a['H'+c].where(a.retain==1,a['V'+c])
    assert (a.keep9==((a.cut==1)&((a.ridge>0)|a.ridge.isna()))).all()
    for c in ('net','cross','hm'):
        a['N'+c]=a['H'+c].where(a.keep9==1,a['V'+c])
        a['X'+c]=a['H'+c].where((a['ex']>0)|a['ex'].isna(),a['V'+c])
        a['J'+c]=a['H'+c].where(a.keep10==1,a['V'+c])
    assert (a.keep10==((a.cut==1)&((a.joint>0)|a.joint.isna()))).all()
    assert (a.Jhm==a['first']).all()
    a['V9_vs_V8']=a.Nnet-a.Wnet
    a['V9_vs_V4']=a.Nnet-a.Hnet
    assert a.cut.sum()==75 and ((a.Hnet>0)&(a.cut==1)).sum()==16
    assert (a.Hnet[a.cut==1]<0).sum()==59
    a['V8_vs_V7']=a.Wnet-a.Vnet
    a['V8_vs_V4']=a.Wnet-a.Hnet
    a['beneficio_esperar']=a.Hnet-a.Vnet
    a['rescatada_V9']=(a.Hnet>0)&(a.Vnet<=0)&(a.Nnet>0)
    a['sacrificada_V9']=(a.Hnet>0)&(a.Nnet<=0)
    save(a[a.cut==1].reset_index(),'casos75')
    a['cambio']=a.Vnet-a.Hnet
    a['efecto_fijo']=a.Fnet-a.Hnet
    save(a.reset_index(),'contrafactual')
    return a
def run(a,tag):
    prefix={'V4':'ref/TRES','V7':'ref/V7','V8':'ref/V8','V9':'ref/V9','V10':'V10'}[tag]
    q=js(prefix+'.qc.json')
    meta=js(prefix+'.id.json')
    orders=js(prefix+'.orders.json')
    rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and rt['LastDay']=='2026-12-24'
    assert all(q[k]==meta[k] for k in ['projectId','backtestId'])
    assert meta['sha256']==sha(prefix+'.py') and meta['protocol']==sha({'V4':'ref/PROTOCOLO.md','V7':'ref/PROTOCOLO7.md','V8':'ref/PROTOCOLO8.md','V9':'ref/PROTOCOLO9.md','V10':'PROTOCOLO.md'}[tag])
    assert all(sha('ref/'+f if tag!='V10' and Path('ref/'+f).exists() else f)==v for f,v in meta['modules'].items())
    assert rt['countRows']=='4322' and rt['countLabels']=='881' and rt['learned']=='582'
    assert rt['Remaining']==rt['invalid']==rt['missing']==rt['no_universe']=='0' and money(rt['Holdings'])==0
    if 'stale_universe' in rt:assert rt['stale_universe']=='0'
    else:
        assert tag=='V9'
        print('ADVERTENCIA: stale_universe no figura en los contadores de V9. Se contrasta el selector y la cinta de V8 sin imputar un cero.')
        prior=js('ref/V8.qc.json')['runtimeStatistics']
        assert prior['stale_universe']=='0'
        for key in ('sessions','signals','considered','scannedA','scannedF','vacant','learned','no_history','no_open','eval','no_universe','countLabels','countRows','flat','no0F'):
            assert rt[key]==prior[key],key
        def selection(f):
            z=read(f);return z[z.index('    def expand_selection'):z.index('    def startday')]
        assert selection('ref/V9.py')==selection('ref/V8.py')
        assert int(rt['n9Avalid'])+int(rt['n9Bvalid'])+int(rt['n9duplicate'])==582
    assert rt['considered']=='2217' and rt['vacant']=='686' and rt['eval']=='749'
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])==326
    group=defaultdict(list)
    for o in sorted(orders,key=lambda z:z['id']):
        side,i,kind=o['tag'].split('|')
        group[int(i)].append(o)
    assert set(group)==set(bench.index)
    rec=[];balance=10000
    for i,os in sorted(group.items()):
        t=bench.loc[i]
        row=a.loc[i]
        kind=t.tipo
        ask=round(100*t.compra)
        code={'V4':'H','V7':'V','V8':'W','V9':'N','V10':'J'}[tag]
        pout=row[code+'net']
        out=row[code+'hm']
        ent,exit=os
        contract=ent['symbol']['value']
        assert ent['symbol']['id']==exit['symbol']['id'] and contract==t.contrato
        assert ('C' if row.side==1 else 'P')==contract[-9] and contract[-15:-9]==t.dia[2:].replace('-','')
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
        assert ask+1<=balance and abs(row[code+'cross']-cross)<1e-6
        balance+=pout
        rec.append(dict(i=i,tag=tag,dia=t.dia,ticker=t.ticker,contrato=contract,tipo=kind,compra=ask/100,venta=(ask+pout+2)/100,salida=out,neto=pout,estres=pout-cross-2,cruce=cross,saldo=balance))
    assert balance==money(rt['Equity'])==money(q['statistics']['End Equity']) and -money(rt['Fees'])==len(orders)
    save(pd.DataFrame(rec),'ordenes_'+tag)
    print(tag,len(group),balance-10000,min(r['neto'] for r in rec),meta['projectId'],meta['backtestId'])
if __name__=='__main__':
    a=decode()
    for tag in ['V4','V7','V8','V9','V10']:run(a,tag)

