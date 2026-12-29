from prep import *
import numpy as np,pandas as pd
from itertools import groupby
from mf_signals_v11 import *
D=Path('resultado')
def save(df,name):
    df.to_csv(D/(name+'.csv'),index=False,float_format='%.10g')
def money(x):return float(x.replace('$','').replace(',',''))
def check_native(pref,tag,protocol,subset):
    m=js(pref+'.id.json')
    qc=js(pref+'.qc.json')
    rt=qc['runtimeStatistics']
    assert qc['completed'] and qc['progress']==1 and m['sha256']==sha(pref+'.py') and sha(protocol)==m['protocol']
    for k,h in m['modules'].items():assert sha('ref/'+k if pref.startswith('ref/') and Path('ref/'+k).exists() else k)==h
    assert all(qc[k]==m[k] for k in ['projectId','backtestId'])
    assert rt['Remaining']==rt['missing']==rt['invalid']==rt['no_universe']==rt['stale_universe']=='0'
    assert rt['LastDay']=='2026-12-24' and rt['eval']=='749' and rt['considered']=='2217' and rt['learned']=='582'
    assert money(rt['Holdings'])==0
    orders=js(pref+'.orders.json')
    assert len(set(r['id'] for r in orders))==len(orders)==int(qc['statistics']['Total Orders'])==2*len(subset)
    assert -money(rt['Fees'])==len(orders)
    rows=[]
    cash=10000
    for j,(i,row) in enumerate(subset.iterrows()):
        ts=[]
        px=[]
        cross=0
        for off,sign,side,hm in [(0,1,'E',1032),(1,-1,'X',row.salida)]:
            o=orders[j*2+off]
            e=o['events'][-1]
            assert e['status']=='filled' and e['fillQuantity']==sign and e['orderFeeAmount']==1
            assert o['quantity']==sign and o['type']==0 and o['tag']==f'{side}|{i}|{row.tipo}' and o['symbol']['value']==row.contrato
            assert sum(x['fillQuantity']!=0 for x in o['events'])==1 and e['orderId']==o['id']
            t=pd.Timestamp(e['time'],unit='s',tz='UTC').tz_convert('America/New_York')
            assert t==pd.Timestamp(o['time']) and str(t.date())==row.dia and t.hour*100+t.minute==hm
            q=o['orderSubmissionData']
            assert 0<q['bidPrice']<=q['askPrice']
            cross+=50*(q['askPrice']-q['bidPrice'])
            assert abs(e['fillPrice']-q['askPrice' if sign>0 else 'bidPrice'])<1.e-6
            px.append(round(100*e['fillPrice']))
        assert px[0]+1<=cash and px[0]==round(100*row.compra)
        assert abs(cross-row.cruce)<1e-5
        net=px[1]-px[0]-2
        assert net==row.neto
        cash+=net
        rows.append(dict(i=i,dia=row.dia,ticker=row.ticker,contrato=row.contrato,compra=px[0],venta=px[1],neto=net,saldo=cash))
    assert cash==money(rt['Equity'])==money(qc['statistics']['End Equity'])
    save(pd.DataFrame(rows),'conciliacion_'+tag)
    print(tag,len(orders),cash-10000,qc['backtestId'])
def references():
    a=pd.read_csv('ref/contrafactual.csv').set_index('i')
    for name,tag,protocol,code in [('TRES','V4','PROTOCOLO4','H'),('V8','V8','PROTOCOLO8','W'),('V10','V10','PROTOCOLO','J')]:
        t=pd.read_csv('ref/ordenes_'+tag+'.csv').set_index('i')
        assert t.index.equals(a.index)
        for f,k in [('neto','net'),('salida','hm'),('cruce','cross')]:assert (t[f]==a[code+k]).all()
        if tag=='V4':
            a['contrato']=t.contrato;a['compra']=t.compra;a['tipo']=t.tipo
        assert (a.contrato==t.contrato).all() and (a.compra==t.compra).all()
        check_native('ref/'+name,tag,'ref/'+protocol+'.md',t)
    assert sha('ref/V10.datos').startswith(js('ref/V10.qc.json')['runtimeStatistics']['mtHash'])
    import sys
    sys.path.insert(0,str(Path('ref').resolve()))
    from ref.mf_signals_v10 import fields
    rows=[r.split(',') for r in read('ref/V10.datos').split('#')[0].split('|')]
    b=pd.DataFrame(rows,columns=fields).replace('-',np.nan)
    for k in ['i','Hnet','Hcross','HLnet','Fnet','Fcross','FLnet','cut','retain','rel','erel','joint','ejoint']:
        np.testing.assert_allclose(b[k].astype(float).values,a.reset_index()[k].values,equal_nan=True)
    return a
def parse():
    meta=js('control/AUD.id.json')
    qc=js('control/AUD.qc.json')
    assert meta['sha256']==sha('control/AUD.py') and meta['protocol']==sha('PROTOCOLO.md')
    assert meta['modules']['mf_signals_v11.py']==sha('mf_signals_v11.py')==sha('control/mf_signals_v11.py')
    assert qc['completed'] and qc['progress']==1 and int(qc['statistics']['Total Orders'])==0
    assert qc['backtestId']==meta['backtestId'] and qc['projectId']==meta['projectId']
    assert sha('control/AUD.datos').startswith(qc['runtimeStatistics']['mtHash'])
    assert js('V11.qc.json')['runtimeStatistics']['mtHash'] in read('control/AUD.py')
    result=js('control/AUD.datos')
    fmt=[]
    for i,row in pd.read_csv('ref/ordenes_V4.csv').set_index('i').iterrows():
        fmt.append([int(i),int(row.dia[2:].replace('-','')),row.ticker,1 if row.contrato[-9]=='C' else -1,int(row.contrato[-8:]),round(row.compra*100),round(row.venta*100),int(row.salida//100*60+row.salida%100-631)])
    digest=hashlib.sha256(json.dumps(fmt,separators=(',',':')).encode()).hexdigest()
    assert digest==result['match'],(digest,result['match'])
    ctrl=[]
    for name in ['all','ex']:
        r=result[name];t=r['control'];c=r['meta']
        ctrl.append(dict(muestra=name,nombres=c['keys'],base_sin_activo=t[0],familia_sin_activo=t[1],azar_medio=t[2],p95=t[3],igual_o_mejor=t[4]))
    save(pd.DataFrame(ctrl),'control_familias')
    return result
def validate(rows,a,ex):
    g='ex' if ex else 'all'
    if ex:a=a[a.ticker!='NVDA'].copy()
    else:a=a.copy()
    m=rows[g]['meta']
    out=pd.DataFrame(rows[g]['pred'],columns=['i','filas','escenarios','faltanIV']+arms).set_index('i')
    assert m['checked']==len(a)*7
    assert out.index.equals(a.index) and (out.filas>20).all()
    save(a[['dia','ticker']].join(out).reset_index(),'predicciones_'+g)
    df=out[arms]
    rt=js('V11.qc.json')['runtimeStatistics']
    for arm in arms:
        flag=df[arm]>0
        y=a.Hnet[flag]
        vals=[len(y),y.sum(),y.min() if len(y) else 0,(flag==(a.Hnet>0)).sum()]
        assert vals==list(map(int,rt['res'+str(int(ex))+arm].split(','))),arm
    if not ex:
        nat=pd.read_csv('ref/ordenes_V4.csv').set_index('i').loc[df.RFO>0]
        check_native('V11','V11','PROTOCOLO.md',nat)
    print(g,m)
    return a,df,m
