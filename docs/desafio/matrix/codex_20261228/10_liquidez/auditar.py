from prep import *
import pandas as pd,numpy as np
from collections import Counter,defaultdict
D=Path('resultado');D.mkdir(exist_ok=True)
def save(t,name):t.to_csv(D/(name+'.csv'),index=False,float_format='%.10g')
def same(a,b):return np.isclose(float(a),float(b),rtol=0,atol=1.e-5)
def usd(x):return float(str(x).replace('$','').replace(',',''))
def audit():
    t=pd.DataFrame(prior()).set_index('i')
    a=js('AUD.orders.json');ref=js('ref/SCAN.orders.json')
    assert len(a)==len(ref)==296
    for x,y in zip(a,ref):
        assert all(x[key]==y[key] for key in ['symbol','time','price','orderSubmissionData','quantity'])
    shots=[];ctx=[]
    for line in js('AUD.log.json'):
        i,*z=line.split()
        r=t.loc[i]
        h,m=map(int,r.salida.split(':'))
        series={int(p.split(',')[0]):list(map(int,p.split(',')[1:])) for p in z}
        for label,minute,oid in zip(('E','X'),(632,h*60+m),map(int,r.ids.split())):
            u=a[oid-1];f=u['orderSubmissionData']
            assert u['tag']==label+'|'+i
            b,ask,bs,az,vol,last=series[minute]
            assert same(b/100,f['bidPrice']) and same(ask/100,f['askPrice']) and min(bs,az)>=1
            w=ask-b;hist=[]
            row=dict(i=i,dia=r.dia,anio=r.anio,grupo=r.grupo,ticker=r.ticker,inst=r.inst,contrato=r.contrato,etapa=label,bid=b/100,ask=ask/100,nb=bs,na=az,ancho=w,rel=2*w/(ask+b),volumen=vol,impacto=w/2,neto=float(r.neto))
            for j in range(-4,3):
                bb,aa,nb,na,v,last=series[minute+j]
                valid=0<bb<=aa and min(nb,na)>=1
                entry=dict(i=i,etapa=label,minuto=minute+j,relativo=j,disponible=int(valid),bid=bb/100 if bb>=0 else None,ask=aa/100 if aa>=0 else None,nb=nb,na=na,vol=v,ultimo=last/100 if last>0 else None,ancho=aa-bb if valid else np.nan)
                shots.append(entry);hist.append(entry)
            row.update(barras=sum(h['disponible'] for h in hist),vol7=sum(h['vol'] for h in hist),anchas=sum(h['ancho']>10 for h in hist),mediana=np.nanmedian([h['ancho'] for h in hist]),extrema=w>10)
            ctx.append(row)
    z=pd.DataFrame(ctx)
    assert len(z)==296 and z.groupby('i').size().eq(2).all()
    assert same(z.impacto.sum(),3682.5)
    save(pd.DataFrame(shots),'ventanas');save(z,'puntas')
    g=z.groupby(['extrema','etapa']).agg(n=('i','size'),impacto=('impacto','sum'),sin_trade=('volumen',lambda v:(v==0).sum()),sin_trade7=('vol7',lambda v:(v==0).sum()),persistente=('anchas',lambda v:(v>=4).sum())).reset_index()
    save(g,'grupos')
    print(g.to_string(index=False));print(z.groupby('anio').impacto.sum())
if __name__=='__main__':audit()
