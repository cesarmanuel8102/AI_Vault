from prep import *
import numpy as np,pandas as pd,sys
R=Path("resultado")/sys.argv[1]
df=pd.read_csv(R/'operaciones.csv')
base=df[df.modelo=='V13-A'].set_index('id')
patterns=[]
for code in 'BCD':
    g=df[(df.modelo==code)&(df.regla==code)].set_index('id').copy()
    g['base60']=base.neto.reindex(g.index)
    g['efecto']=g.neto-g.base60
    g['decision']=g.objetivo-1 if code!='D' else 59
    g['argumento']=code
    patterns.append(g)
z=pd.concat(patterns).reset_index()
z[['id','fecha','t','tipo','dte','decision','argumento','neto','base60','efecto']].to_csv(R/'episodios.csv',index=False)
g=z.groupby(['argumento','tipo','decision']).efecto.agg(casos='size',favor=lambda a:sum(a>0),contra=lambda a:sum(a<0),efecto='sum',menor='min',mayor='max')
g.to_csv(R/'patrones.csv')
print('ALL')
print(z.groupby(['argumento','tipo']).efecto.agg(['count','sum','median']))
print('MIXED')
print(g[(g.favor>0)&(g.contra>0)].to_string())
for cols in [['argumento','tipo','decision'],['argumento','tipo','decision','t'],['argumento','tipo','decision','t','dte']]:
    y=z.groupby(cols).efecto.agg(['size','min','max'])
    dup=y[y['size']>=2];mix=dup[(dup['min']<0)&(dup['max']>0)]
    print(cols,len(dup),len(mix),mix['size'].sum(),dup['size'].sum())
    if len(mix):
        i=(mix['max']-mix['min']).idxmax()
        print(z.set_index(cols).sort_index().loc[[i],['id','neto','base60','efecto']].to_string())

