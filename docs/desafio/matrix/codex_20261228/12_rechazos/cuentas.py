from cinta import *
def money(v):return float(str(v).replace('$','').replace(',',''))
def verify(tag,book):
    root='ref/' if tag=='AMP' else ''
    q=js(root+tag+'.qc.json')
    meta=js(root+tag+'.id.json')
    orders=js(root+tag+'.orders.json')
    rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and rt['LastDay']=='2026-12-24'
    assert all(q[k]==meta[k] for k in ['projectId','backtestId'])
    assert meta['sha256']==sha(root+tag+'.py') and meta['protocol']==sha(root+'PROTOCOLO.md')
    assert all(sha(f)==v for f,v in meta['modules'].items())
    assert rt['countRows']=='4322' and rt['countLabels']=='881'
    assert rt['Remaining']==rt['invalid']==rt['missing']==rt['no_universe']==rt['stale_universe']=='0' and money(rt['Holdings'])==0
    assert rt['considered']=='2217' and rt['vacant']=='686'
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    picked={}
    tried=0
    if tag in ['MEC','APR','ORD']:
        assert read(tag+'.py').replace("MODE='"+tag+"'","MODE='AUD'")==read("AUD.py")
        d=decision(tag,book)
        rows=js(tag+'.acciones.json')
        assert len(rows)==len(set(i for i,k,a in rows))==749
        for i,k,a in rows:
            assert d[i][:2]==(k,a),(tag,i,k,a,d[i][:2])
            if k!='-':tried+=1
            if a:picked[i]=d[i][2]
    group=defaultdict(list)
    for o in sorted(orders,key=lambda z:z['id']):
        side,i,kind=o['tag'].split('|')
        assert kind in ('ATM','ITM') and side in ('E','X')
        group[int(i)].append(o)
    original={i for i in prev if prev[i][4]!='CASH'}
    assert len(original)==55 and original.isdisjoint(picked) and set(group)==original|set(picked)
    rec=[];balance=10000
    for i,os in sorted(group.items()):
        row=panel.loc[i];new=i in picked
        z=picked.get(i)
        name=z['ticker'] if new else row.ticker
        side=None if new else row.lado
        kind=z['tipo'] if new else prev[i][4]
        ent,exit=os
        assert ent['symbol']['id']==exit['symbol']['id']
        sym=ent['symbol']['value']
        match=re.search(r'(\d{6})([CP])(\d{8})$',sym)
        assert match and match[1]==row.dia.replace('-','')[2:] and (new or (1 if match[2]=='C' else -1)==side)
        assert sym.split()[0]==('META' if name=='FB' else name),(i,name,sym)
        info=[];cross=0.
        for o,d,s in [(ent,1,'E'),(exit,-1,'X')]:
            assert o['type']==0 and o['quantity']==d and o['tag']==f'{s}|{i}|{kind}'
            e=o['events'][-1]
            assert e['orderId']==o['id'] and e['status']=='filled' and equal(e['fillQuantity'],d) and equal(e['orderFeeAmount'],1)
            assert sum(int(a['fillQuantity']!=0) for a in o['events'])==1
            ts=pd.Timestamp(e['time'],tz='UTC',unit='s').tz_convert('America/New_York')
            assert str(ts.date())==row.dia and ts==pd.Timestamp(o['time'])
            t=ts.hour*100+ts.minute
            a=o['orderSubmissionData']
            bid=a['bidPrice']*100;ask=a['askPrice']*100
            assert 0<bid<=ask and equal(e['fillPrice']*100,ask if d==1 else bid)
            cross+=(ask-bid)/2
            if new:
                assert bid>0 and ask>=bid
            info.append((t,e['fillPrice']))
        (a,px),(b,py)=info
        assert a==1032 and a<b<=1259 and px*100<=row.D+1.e-6 and balance>=px*100+1
        pnl=round((py-px)*100-2,6)
        balance+=pnl
        if new:
            assert equal(z['neto'],pnl) and equal(z['cruce'],cross)
        rec.append(dict(brazo=tag,i=i,dia=row.dia,mes=row.dia[:7],anio=row.dia[:4],ticker=name,grupo=z['grupo'] if new else row.grupo,nueva=new,tipo=kind,contrato=sym,entrada=a,salida=b,compra=px,venta=py,medio=pnl+cross+2,cruce=cross,neto=pnl,estres=pnl-cross-2,saldo=balance))
    t=pd.DataFrame(rec)
    assert equal(balance,money(rt['Equity'])) and equal(balance,money(q['statistics']['End Equity'])) and equal(-money(rt['Fees']),len(orders))
    sm=dict(brazo=tag,proyecto=meta['projectId'],backtest=meta['backtestId'],sha=meta['sha256'],ordenes=len(orders),intentos_extra=tried,altas=len(picked),saldo=balance)
    print(tag,'n',len(rec),'altas',len(picked),'neto',balance-10000,'peor',t.neto.min(),'extra',t[t.nueva].neto.sum())
    return t,sm
def compare(a,b):
    fields=['i','dia','ticker','tipo','contrato','entrada','salida','compra','venta','neto','cruce']
    pd.testing.assert_frame_equal(a[fields].reset_index(drop=True),b.loc[~b.nueva,fields].reset_index(drop=True))
if __name__=='__main__':
    import sys
    book,df=report()
    x,_=verify('AMP',book)
    for tag in sys.argv[1:]:
        t,_=verify(tag,book)
        compare(x,t)

