from prep import *
import pandas as pd,numpy as np,sys
tag=sys.argv[1]
R=Path('resultado')/tag
def get(k):return pd.read_csv(R/(k+'.csv'))
def output(k,p):p.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
p=get('votos');o=get('operaciones')
a=p[(p.primera==1)&p.mejora.notna()]
a=a[a.groupby('id').prob.transform('count')==16].copy()
assert not a.duplicated(['id','modelo']).any()
v=o[o.modelo=='V16'].set_index('id')
h=o[o.modelo=='Compra16_60'].set_index('id')
t=o[(o.modelo=='BC')&(o.compra=='Compra16')].set_index('id')
z=a.pivot(index='id',columns='modelo',values='prob')
z['salida60']=h.neto
z['salida16']=v.neto
z['salidaBC']=t.neto
z['operada']=v.operada
z['venta16']=v.objetivo
z['ventaBC']=t.objetivo
z['diferencia']=z.salida16-z.salida60
z['efecto_venta_BC']=z.salidaBC-z.salida60
z['tipo']=h.tipo
z['fecha']=v.fecha
z['hora_ET']=v.t.apply(lambda n:'%02d:%02d'%(n//60,n%60))
z['contrato']=h.K
z['dte']=h.dte
output('alertas',z.reset_index())
metrics=[]
for code,df in a.groupby('modelo'):
    yes=df[df.mejora==1];no=df[df.mejora==0]
    def val(s):
        return np.nan if not len(s) else np.mean(s)
    y=yes.prob.to_numpy();n=no.prob.to_numpy()
    auc=np.mean((y[:,None]>n).astype(float)+.5*(y[:,None]==n)) if len(y)*len(n) else None
    metrics.append(dict(modelo=code,n=len(df),ayuda=len(y),no_ayuda=len(n),media_ayuda=val(y),media_no_ayuda=val(n),minimo=df.prob.min(),maximo=df.prob.max(),auc=auc))
output('ordenacion',pd.DataFrame(metrics))
print(pd.DataFrame(metrics).query('modelo in ["Comun","B","C","BC","ABCD"]').round(4).to_string(index=False))
print(z.query('operada==1').sort_values('diferencia')[['fecha','hora_ET','tipo','contrato','dte','BC','ventaBC','salida60','salidaBC','diferencia']].head(4).to_string(index=False))
print(o[(o.compra=='Compra16')&(o.modelo=='ABCD')].set_index('id').neto.subtract(t.neto).loc[lambda x:x!=0])
print(get('anual').query('modelo in ["V13-A","Espera5","BC","ABCD"]').pivot(index='mes',columns='modelo',values='neto'))

