from prep import *
import pandas as pd,numpy as np,sys
R=Path('resultado')/sys.argv[1]
ops=pd.read_csv(R/'operaciones.csv')
def op(k):return ops[ops.modelo==k].set_index('id')
abc=op('ABCD')
out=[]
for model in ['V13-A','Espera5']:
    a=op(model)
    for j in a.index:
        y=abc.loc[j];x=a.loc[j];m=y.neto-x.neto
        buy=0;sell=0;missing=0
        if y.operada and x.operada:
            buy=x.ask-y.ask;sell=y.bid-x.bid
        else:missing=m
        assert abs(m-buy-sell-missing)<.0001
        out.append(dict(id=j,tipo=x.tipo,fecha=x.fecha,ref=model,antes=x.neto,ahora=y.neto,compra=buy,venta=sell,ejecucion=missing,total=m,objetivo=y.objetivo))
if len(out):
    df=pd.DataFrame(out)
    df.to_csv(R/'atribucion.csv',index=False)
    w=df[df.ref=='V13-A']
    print(w.groupby('objetivo')[['compra','venta','ejecucion','total']].agg(['count','sum']).to_string())
    print(w.sort_values('venta').head(4).to_string(index=False))
    print(w.groupby(w.antes>0).total.sum())
    print('ventas',sum(w.venta>0),sum(w.venta<0),w.venta[w.venta>0].sum(),w.venta[w.venta<0].sum())
    print('por tipo',w.groupby('tipo').total.sum())
    print('incl. x2',pd.read_csv(R/'descartadas.csv').loc[lambda d:d.modelo.isin(['V13-A','Espera5','ABCD','Comun']),['modelo','n','neto','estres']].to_string(index=False))

