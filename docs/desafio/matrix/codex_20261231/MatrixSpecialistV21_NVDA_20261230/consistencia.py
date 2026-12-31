import pandas as pd,numpy as np
from pathlib import Path
R=Path('resultado')
D={}
for k in ['DYN','ANT','HIST']:
    p=R/k
    if not (p/'variables.csv').exists():continue
    f=pd.read_csv(p/'variables.csv').set_index('indicador')
    a=pd.read_csv(p/'anual.csv').dropna().groupby('indicador').mejora_pct.agg(['size','min'])
    assert np.all(f.anos==a['size'].reindex(f.index,fill_value=0))
    if D:assert f.tipo.sort_index().equals(D['DYN'].tipo.sort_index())
    D[k]=f
    print(k,len(f),int((f.mejora_ancla>0).sum()),int((f.mejora_retroceso>0).sum()),int((f.residuo_delta>0).sum()),int((f.residuo_delta_x2>0).sum()))
if len(D)!=3:quit()
def take(col):return pd.DataFrame({k:f[col] for k,f in D.items()})
def pos(col):return (take(col)>0).all(axis=1)
g=D['DYN'][['tipo']].copy()
g['anos']=take('anos').sum(axis=1)
g['anos_mejora']=take('anos_mejora').sum(axis=1)
g['tres_medibles']=take('mejora_ancla').notna().all(axis=1)
g['tres_ancla']=pos('mejora_ancla')
g['once_anos']=g.anos.eq(11)&g.anos_mejora.eq(11)
g['tres_retroceso']=pos('mejora_retroceso')
g['ambas']=g.tres_ancla & g.tres_retroceso
for col in ['nivel','residuo']:
    g[col+'_activo']=pos(col+'_ventas')
    g[col+'_positivo']=g[col+'_activo'] & pos(col+'_delta') & pos(col+'_delta_x2')
g['conjunto']=g.ambas & g.residuo_positivo
print(g.iloc[:,3:].sum())
print('interseccion',g[g.conjunto].index.tolist())
print('aportan',g[g.residuo_positivo].index.tolist())
for col in ['n_ancla','mejora_ancla','contemporanea_ancla','n_retroceso','mejora_retroceso','residuo_n','residuo_ventas','residuo_delta','residuo_delta_x2','nivel_delta','nivel_delta_x2']:
    g=g.join(take(col).add_prefix(col+'_'))
g.to_csv(R/'consistencia.csv',encoding='utf-8-sig',float_format='%.8g')
