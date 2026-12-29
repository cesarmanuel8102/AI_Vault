# Descriptive diagnostics only, hindsight excluded from model
from auditar import *
a=pd.read_csv('resultado/atribucion.csv').set_index('i')
p=pd.read_csv('resultado/carteras.csv').set_index(['modo','i'])
n=pd.concat([p.loc[m].net.where(p.loc[m].opera).rename(m) for m in KIN],axis=1)
dy=p.loc['DYN']
v=p.loc['V4']
assert (n.max(axis=1)>=v.net).all()
assert (n.max(axis=1)[dy.opera]>=dy.net[dy.opera]).all()
r=n.copy()
r['grupo']=a.grupo
r['v4']=v.net
r['dyn']=dy.net
r['techo']=n.max(axis=1)
r['potencial']=r.techo-r.v4
r['contratos']=n.notna().sum(axis=1)
r['multi']=r.contratos>1
r['positivo']=r.techo>0
r['captado']=r.positivo&(dy.net>0)
r['unica']=r.contratos==1
r['mejorable']=r.techo>v.net
save(r.reset_index(),'techo_descriptivo')
print(r.groupby('grupo')[['unica','multi','positivo','captado','mejorable','techo','potencial']].sum())
print('casos con 3',int((r.contratos==3).sum()))
print('decisiones',dy.groupby(['grupo','motivo']).cambio.agg(['sum','size']))
print('riesgo',a.groupby('grupo')[['move','V4','medio']].median())
print('años',pd.read_csv('resultado/resumen.csv').query('modo in ("V4","DYN")')[['periodo','modo','n','neto','stress','peor']])
print('by type',dy.groupby(['tipo']).net.agg(['size','sum','min']))
print('triples disponibles a 31',sum(a.menu.str.count('[+]')==2))
print('movimiento adverso entre acciones y ETF',pd.crosstab(a.grupo,bench.grupo))
print('clases por mes',r.groupby('grupo').size())
print('Mismo día de salida',[(k,(p.loc[k].opera & p.loc[k]['at'].ne(v['at'])).sum()) for k in ['DYN',*KIN]])
