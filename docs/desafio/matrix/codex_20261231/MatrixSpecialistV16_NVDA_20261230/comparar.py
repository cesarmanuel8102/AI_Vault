from prep import *
import pandas as pd,numpy as np
R=Path('resultado')
tags=['V16','ANT','HIST3']
def readcsv(tag,name):
    return pd.read_csv(R/tag/(name+'.csv'))
rows=[];a=[];b=[];sumchecks=[];control=[]
for tag in tags:
    z=readcsv(tag,'comparacion').set_index('modelo')
    w=readcsv(tag,'descartadas').set_index('modelo')
    p=readcsv(tag,'prediccion')
    s=p[(p.cohorte=='V13')&(p.pregunta=='TOTAL')].set_index('modelo')
    x=p[(p.cohorte=='Resto')&(p.pregunta=='TOTAL')].set_index('modelo')
    cases=readcsv(tag,'embudo').iloc[0].to_dict()
    cases.update(periodo=tag,n_ref=z.loc['V13-A','n'],n_v16=z.loc['ABCD','n'],preguntas=s.loc['ABCD','n'],preguntas_res=x.loc['ABCD','n'])
    sumchecks.append(cases)
    for code in list(z.index)[18:]:
        a.append(dict(periodo=tag,prueba=code,cambio=z.loc[code,'neto']-z.loc['AB','neto'],delta_equilibrado=s.loc[code,'equilibrado']-s.loc['AB','equilibrado'],delta_brier=s.loc[code,'brier']-s.loc['AB','brier'],resto=w.loc[code,'neto']-w.loc['AB','neto']))
    for j,f in enumerate('ABCD'):
        for k in range(16):
            if k&(1<<j):continue
            t=k+(1<<j)
            b.append(dict(periodo=tag,factor=f,sin=z.index[k],con=z.index[t],neto=z.neto.iloc[t]-z.neto.iloc[k],estres=z.estres.iloc[t]-z.estres.iloc[k],resto=w.neto.iloc[t]-w.neto.iloc[k],acierto=s.equilibrado.iloc[t]-s.equilibrado.iloc[k],brier=s.brier.iloc[t]-s.brier.iloc[k]))
    for code in ('V13-A','Espera5','Comun','ABCD','AB','ABC','Contexto','AB_Contexto'):
        rows.append(dict(periodo=tag,modelo=code,n=z.loc[code,'n'],neto=z.loc[code,'neto'],acierto=z.loc[code,'acierto'],dd=z.loc[code,'dd'],peor=z.loc[code,'peor'],estres=z.loc[code,'estres'],timing=s.loc[code,'equilibrado'],resto_timing=x.loc[code,'equilibrado'],neto_resto=w.loc[code,'neto']))
    o=readcsv(tag,'operaciones')
    if not o.empty:
        for code in ('ABCD','V13-A','Espera5'):
            q=o[o.modelo==code].copy()
            control.append(dict(periodo=tag,modelo=code,fechas=q.fecha.nunique(),dias_positivos=(q.groupby('fecha').neto.sum()>0).sum(),positivo=q.neto.clip(lower=0).sum(),negativo=q.neto.clip(upper=0).sum(),concentracion=q.groupby('fecha').neto.sum().max(),saldo_sin_mejor=q.neto.sum()-q.groupby('fecha').neto.sum().max()))
for name,y in [('muestra',sumchecks),('diagnostico',rows),('ablacion',a),('marginales',b),('concentracion',control)]:
    pd.DataFrame(y).to_csv(R/(name+'.csv'),index=False,float_format='%.10g')
print(pd.DataFrame(sumchecks)[['periodo','origin','priced','admitidas','resto','n_ref','n_v16','preguntas','preguntas_res']].to_string(index=False))
print(pd.DataFrame(a).pivot(index='prueba',columns='periodo',values='cambio'))
print(pd.DataFrame(b).groupby(['periodo','factor']).neto.agg(['mean','min','max']))
print(pd.DataFrame(rows).loc[lambda d:d.periodo=='HIST3'].round(3).to_string(index=False))

