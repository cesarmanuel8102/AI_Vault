from reconstruir import *
import numpy as np
from collections import defaultdict,Counter
D=Path('resultado')
def save(df,name):df.to_csv(D/(name+'.csv'),index=False,float_format='%.10g')
def same(x,y):return abs(float(x)-float(y))<1.e-6
def usd(y):return float(str(y).replace('$','').replace(',',''))
def tm(e):return pd.Timestamp(e['time'],tz='UTC',unit='s').tz_convert('America/New_York')
def mins(t):return 60*t.hour+t.minute
panel=pd.read_csv('ref/panel.csv')
prior={int(x.split()[0]):x.split() for x in js('ref/LIQ.log.json')}
assert len(prior)==749 and set(prior)==set(range(63,812))
def verify(tag):
    root='ref/' if tag in ('LIQ','BOTH') else ''
    path=root+tag
    meta=js(path+'.id.json')
    q=js(path+'.qc.json');r=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and meta['sha256']==sha(path+'.py')
    assert meta['protocol']==sha(root+'PROTOCOLO.md') and all(sha(k)==v for k,v in meta['modules'].items())
    assert all(q[f]==meta[f] for f in ['projectId','backtestId'])
    assert r['LastDay']=='2026-12-24' and r['invalid']==r['Remaining']=='0' and usd(r['Holdings'])==0
    assert r['countLabels']=='881' and r['countRows']=='4322'
    orders=js(path+'.orders.json')
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    logs=js(path+'.log.json') if tag not in ['LIQ','BOTH'] else []
    traces={int(l.split()[0]):l.split() for l in logs}
    assert len(traces)==len(logs)
    if tag in ['MAG','AMP']:assert set(traces)==set(prior)
    if tag=='HIB':assert set(traces)=={i for i,a in prior.items() if a[4]!='CASH'}
    if tag=='AMP':
        assert r['eval']=='749' and int(r.get('no_universe',0))==0
        previous={int(x.split()[0]):x.split() for x in js('incidencia2/AMP.log.json')}
        assert sum(l[-1]=='-' for l in previous.values())==1
    groups=defaultdict(list)
    bydate={str(panel.loc[i,'dia']):i for i in prior}
    for o in orders:
        assert o['events'][-1]['status'] in ('canceled','filled')
        assert all(e['orderId']==o['id'] for e in o['events'])
        i=bydate[str(pd.Timestamp(o['time']).tz_convert('America/New_York').date())]
        if o['tag']=='timeout or H3':assert tag in ('BOTH','HIB') and o['events'][-1]['status']=='canceled'
        else:assert int(o['tag'].split('|')[1])==i
        groups[i].append(o)
    if tag in ('BOTH','HIB'):assert set(groups)=={i for i,z in prior.items() if z[4]!='CASH'}
    rows=[];errs=[];calls=[];uni=[];fails=0
    for i,a in prior.items():
        z=panel.loc[i]
        k=z.ticker;side=z.lado;kind=a[4];src=z.grupo
        if tag=='AMP':
            _,origin,name,d,pick,actual,ex,qt,ct,sym,stamp,effective=traces[i]
            assert stamp<=z.dia and sym!='-' and len(sym.split(','))==10
            if previous[i][-1]!='-':assert previous[i]==traces[i][:10],(previous[i],traces[i])
            if origin=='O':assert name==k and int(d)==side and actual==('-' if kind=='CASH' else kind)
            else:
                assert origin in ('F','A') and a[3]=='CASH' and kind=='CASH' and name in sym.split(',')
                k=name;side=int(d);src=origin;kind='CASH' if actual=='-' else actual
            uni.append(dict(i=i,dia=z.dia,fecha_fuente=stamp,efectiva=effective,origen=origin,universo=sym,candidatos=int(ct),ticker=k,tipo=pick,ejecutado=actual,datos=qt))
        if tag=='MAG':
            _,accepted,actual,pred,y,num=traces[i]
            assert accepted==('-' if kind=='CASH' else kind)
            if accepted!='-':
                assert actual in ('-',accepted)
                if pred!='-' and y!='-':
                    forecast,mean,dol=map(float,pred.split(','))
                    real=float(y)
                    errs.append(dict(i=i,dia=z.dia,inst=accepted,pronostico=forecast,media=mean,real=real,proyeccion=dol,admitida=actual!='-',mae=abs(real-forecast),mae_media=abs(real-mean),signo=int(real*forecast>0),signo_media=int(real*mean>0)))
                if actual=='-':kind='CASH'
        os=groups.get(i,[])
        if kind=='CASH':
            assert not os,(tag,i,os)
            continue
        assert len(os) and os[0]['quantity']==1 and mins(pd.Timestamp(os[0]['time']).tz_convert('America/New_York'))==632
        symbol=os[0]['symbol']['value']
        match=re.search(r'(\d{6})([CP])\d{8}$',symbol)
        assert match and match[1]==z.dia.replace('-','')[2:] and (1 if match[2]=='C' else -1)==side
        assert symbol.split()[0]==('META' if k=='FB' else k),(i,symbol,k)
        executions=[];cost=0
        if tag=='HIB':
            _,kk,state,trig,out,*steps=traces[i]
            assert kk==kind
            path={int(x.split(':')[0]):[int(y) for y in x.split(':')[1].split(',')] for x in steps if not x.endswith(':-')}
        for o in os:
            e=o['events'][-1]
            assert o['symbol']['id']==os[0]['symbol']['id'] and abs(o['quantity'])==1
            assert str(tm(e).date())==z.dia
            sent=mins(pd.Timestamp(o['time']).tz_convert('America/New_York'))
            u=mins(tm(e))
            if tag=='HIB' and o['quantity']==1:
                bid0,ask0,_,_=path[632]
                limit=o['limitPrice']
                assert same(limit,(bid0+ask0)//2/100) and 632<u<=634
                for j in range(633,u+int(e['status']=='canceled')):
                    if j in path:assert path[j][1]/100>=limit
                if e['status']=='filled':
                    b,h,nb,na=path[u]
                    assert min(nb,na,b)>0 and b<=h and h/100<limit and same(e['fillPrice'],limit)
                    cost+=(h-b)/2
            if e['status']=='canceled':
                assert tag in ('HIB','BOTH') and not any(q['fillQuantity'] for q in o['events'])
                if tag=='HIB':assert state=='not_filled' and len(os)==1
                continue
            assert len([v for v in o['events'] if v['fillQuantity']])==1
            assert same(e['orderFeeAmount'],1) and e['fillQuantity']==o['quantity'] and e['fillPrice']>0
            if o['type']==0:
                quote=o['orderSubmissionData']
                b,h=quote['bidPrice'],quote['askPrice']
                assert h>=b>0 and sent==u and same(e['fillPrice'],h if o['quantity']==1 else b)
                cost+=50*(h-b)
            else:assert tag=='BOTH' or (tag=='HIB' and o['quantity']==1)
            executions.append((o['quantity'],u,e['fillPrice'],o['symbol']['id']))
        if not executions:
            assert tag in ('BOTH','HIB') and len(os)==1
            fails+=1
            continue
        buy,sell=executions
        assert (buy[0],sell[0])==(1,-1) and buy[1]<sell[1] and buy[2]*100<=z.D+1.e-6
        net=round((sell[2]-buy[2])*100-2,6)
        rows.append(dict(brazo=tag,i=i,dia=z.dia,mes=z.dia[:7],anio=int(z.dia[:4]),origen=src,ticker=k,contrato=symbol,clase=kind,entrada=buy[1],salida=sell[1],compra=buy[2],venta=sell[2],neto=net,estres=net-2-cost if tag!='BOTH' else np.nan))
    t=pd.DataFrame(rows,columns='brazo i dia mes anio origen ticker contrato clase entrada salida compra venta neto estres'.split())
    assert t.dia.is_unique and same(t.neto.sum()+10000,usd(q['statistics']['End Equity'])) and same(-usd(r['Fees']),len(t)*2)
    assert (100*t.compra+1<=10000+t.neto.cumsum().shift(1,fill_value=0)).all()
    if tag=='MAG':save(pd.DataFrame(errs),'predicciones')
    if tag=='AMP':save(pd.DataFrame(uni),'universo')
    print(tag,len(groups),len(t),fails,t.neto.sum(),t.neto.min(),t.estres.sum(min_count=1))
    return t,dict(brazo=tag,proyecto=meta['projectId'],backtestId=meta['backtestId'],sha256=meta['sha256'],ordenes=len(orders),intentos=len(groups),canceladas=fails,operaciones=len(t),saldo=usd(r['Equity']))
if __name__=='__main__':
    import sys
    for k in sys.argv[1:]:verify(k)

