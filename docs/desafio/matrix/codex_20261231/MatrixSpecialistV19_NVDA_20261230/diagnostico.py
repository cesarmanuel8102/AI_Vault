from prep import *
import pandas as pd,numpy as np,sys
tag=sys.argv[1];R=Path('resultado')/tag
def get(k):return pd.read_csv(R/(k+'.csv'))
def output(k,p):pd.DataFrame(p).to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
o=get('operaciones')
dyn='mediana' in get('comparacion').columns
details=[];summary=[]
for mode in ['Compra1','Compra6']:
    a=o[(o.compra==mode)&(o.modelo=='H1+H3')].set_index('id')
    b=o[(o.compra==mode)&(o.modelo=='Fija60')].set_index('id')
    a=a.copy()
    if dyn:
        q=get('estado13')
        q=q[q.compra==mode].set_index('id')
        a=a.join(q[['diferencial_predicho','beneficio_rel','pendiente15','retroceso','edad_pico','aceleracion']])
    a['base']=b.neto;a['efecto']=a.neto-b.neto;a['estres_delta']=a.estres-b.estres
    a['decision']=a.objetivo-1
    a['grupo']=np.select([a.ausente>0,a.bloqueada>0,a.objetivo<60,a.objetivo==60,a.objetivo>60],['sin entrada','bloqueada','antes','igual','despues'],default='?')
    a['hora_ET']=a.t.apply(lambda n:'%02d:%02d'%(n//60,n%60))
    details.append(a.reset_index())
    for k,g in a[a.operada==1].groupby('grupo'):
        y=g.efecto
        summary.append(dict(compra=mode,grupo=k,n=len(g),neto=g.neto.sum(),control=g.base.sum(),efecto=y.sum(),mejora=(y>0).sum(),dana=(y<0).sum(),gana=y[y>0].sum(),cede=y[y<0].sum(),sin_dos_peores=y.sum()-y[y<0].nsmallest(2).sum()))
output('efecto',pd.concat(details))
output('desglose',summary)
print(pd.DataFrame(summary).to_string(index=False))
if dyn:
    print(a[a.operada==1].objetivo.value_counts().head(7))
    print(get('picos').query('compra=="Compra6" and modelo in ["Fija60","H1+H3","H1+H2+H3+H4"]').to_string(index=False))

