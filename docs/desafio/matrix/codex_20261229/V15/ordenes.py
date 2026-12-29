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
        assert (minute in ((632,637,638) if tag=='V15' else (632,638)) if d==1 else minute>632)
        contract=o['symbol']['value']
        assert contract[-15:-9]==t.strftime('%y%m%d')
        pos[contract]+=d
        assert 0<=pos[contract]<=1 and len([v for v in pos.values() if v])<=1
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
