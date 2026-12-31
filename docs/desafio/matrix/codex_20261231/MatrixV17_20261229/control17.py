from prep import *
import pandas as pd, numpy as np
def usd(x):return float(x.replace('$','').replace(',',''))
def fills(df,rt,q):
    z=df[(df.metodo=='Invertir')&(df.trade==1)].set_index('i')
    orders=js('V17.orders.json')
    assert len(orders)==len({o['id'] for o in orders})==int(q['statistics']['Total Orders'])==len(z)*2
    assert len(orders)==-usd(rt['Fees'])
    pos=None;cash=10000;seen=set()
    for o in orders:
        e=o['events'][-1]
        assert e['status']=='filled' and sum(t['fillQuantity']!=0 for t in o['events'])==1
        side,i,k=o['tag'].split('|');i=int(i);assert k in ('ATM','ITM','PUT')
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


