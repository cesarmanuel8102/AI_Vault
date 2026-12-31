from prep import *
import pandas as pd,numpy as np,sys
tag=sys.argv[1];R=Path('resultado')/tag
def get(k):return pd.read_csv(R/(k+'.csv'))
def output(k,p):pd.DataFrame(p).to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
o=get('operaciones')
p=get('votos')
def portfolio(code,buy):
    return o[(o.modelo==code)&(o.compra==buy)].set_index('id')
names=['Nucleo']+['+'.join('H'+str(j+1) for j in range(4) if 1<<j&i) for i in range(1,16)]
marginal=[];parts=[];detail=[]
for mode,ref in zip(['Compra1','Compra6','Compra16'],['V13-A','Espera5','Compra16_60']):
    base=portfolio(ref,'Control')
    for i in range(16):
        a=portfolio(names[i],mode)
        assert np.allclose(a.ask,base.ask,equal_nan=True)
        for j in range(4):
            if not (i&(1<<j)):continue
            b=portfolio(names[i^(1<<j)],mode)
            marginal.append(dict(compra=mode,factor='H'+str(j+1),con=names[i],sin=names[i^(1<<j)],cambios=((a.objetivo!=b.objetivo)&(a.operada==1)).sum(),neto=(a.neto-b.neto).sum(),estres=(a.estres-b.estres).sum()))
        if i not in (0,1,2,3,4,8,15):continue
        d=a.neto-base.neto
        for lab,sub in [('todas',a.operada==1),('aviso16',a.alerta16.notna()),('sin_aviso16',a.alerta16.isna()),('min30',a.objetivo==30),('min45',a.objetivo==45),('call',a.tipo=='call'),('put',a.tipo=='put'),('strangle',a.tipo=='strangle')]:
            x=d[sub&(a.operada==1)]
            parts.append(dict(compra=mode,modelo=names[i],grupo=lab,n=len(x),ventas=(a.loc[x.index].objetivo<60).sum(),ayuda=(x>0).sum(),dana=(x<0).sum(),suma=x[x>0].sum(),resta=x[x<0].sum(),efecto=x.sum(),sin_dos_peores=x.sum()-x[x<0].nsmallest(2).sum()))
        if i==3:
            for k,row in a[a.operada==1].iterrows():
                detail.append(dict(compra=mode,id=k,fecha=row.fecha,et='%02d:%02d'%(row.t//60,row.t%60),tipo=row.tipo,dte=row.dte,K=row.K,aviso16=int(pd.notna(row.alerta16)),salida=row.objetivo,base=base.at[k,'neto'],H12=row.neto,efecto=d[k]))
output('marginal',marginal);output('desglose',parts);output('operaciones12',detail)
meas=[]
k=p[p.ventaja_usd.notna()]
k=k[k.groupby(['id','j']).pred.transform('count')==8]
for (code,slot),df in k.groupby(['modelo','j']):
    y=df[df.ventaja_usd>0].pred.to_numpy()
    n=df[df.ventaja_usd<=0].pred.to_numpy()
    a=y[:,None]-n
    meas.append(dict(modelo=code,pregunta=slot,n=len(df),positivas=len(y),auc=np.mean((a>0)+.5*(a==0)) if a.size else None))
output('ordenacion',meas)
print(pd.DataFrame(parts).query('compra=="Compra6" and modelo=="H1+H2"').to_string(index=False))
print(get('marginal').query('compra=="Compra6"').groupby('factor').neto.agg(['min','mean','max']))
print(get('intervalos').query('metrica=="estres" and modelo=="H1+H2"').round(1).to_string(index=False))

