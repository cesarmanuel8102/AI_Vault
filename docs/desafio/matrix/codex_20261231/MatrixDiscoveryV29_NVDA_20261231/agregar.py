from prep import *
import pandas as pd,numpy as np
p=Path('resultado');tags=['HIST','ANT','DYN']
def save(x,k):x.to_csv(p/(k+'.csv'),index=False,float_format='%.10g',encoding='utf-8-sig')
def combine(k):
    f=pd.concat([pd.read_csv(p/t/(k+'.csv')) for t in tags],ignore_index=True)
    save(f,k);return f
v=combine('carteras');z=combine('pares');h=combine('cobertura');e=combine('error')
a=v.groupby(['i','modelo'],as_index=False).agg({**{k:'sum' for k in 'n wins net stress cost exits late'.split()},'worst':'min','dd':'max'})
a['acierto']=100*a.wins/a.n.replace(0,np.nan)
for i in [0,16,17]:
    a['vs'+str(i)]=a.net-a.loc[a.i==i,'net'].iloc[0]
save(a,'resumen')
print(a.iloc[:22][['i','modelo','n','wins','acierto','net','stress','worst','dd','exits']].round(2).to_string(index=False))
b=z.groupby(['i','k'],as_index=False).agg({**{k:'sum' for k in 'both fullbase fullstress errA errB base stress shared common coverage lost saved newWins gainsLost lossSaved changed better worse protected sacrificed earlier'.split()},'lower':'min','drop':'min'})
b['tramosPos']=z.groupby(['i','k']).stress.apply(lambda x:(x>0).sum()).values
b['hipotesis']=(b.i-b.k).map({1:'H1',2:'H2',4:'H3',8:'H4'}).fillna('controles')
b['deltaN']=b.i.map(a.set_index('i').n)-b.k.map(a.set_index('i').n)
b.loc[b.i>=16,'hipotesis']='controles'
save(b,'contrastes')
u=b[b.hipotesis!='controles'].groupby('hipotesis').agg(efectos=('base','size'),pos=('base',lambda x:(x>0).sum()),promedio=('base','mean'),mediana=('base','median'),estres=('stress','mean'),infPos=('lower',lambda x:(x>0).sum())).reset_index()
assert (u.efectos==8).all()
save(u,'marginales');print(u)
er=e.groupby('i').sum(numeric_only=True).reset_index()
er['mae']=er.error/er.common.replace(0,np.nan)
er.loc[er.i>=16,'mae']=np.nan
save(er,'predictivo')
print(er.iloc[[0,1,8,9,2,4,15]].round(3).to_string(index=False))
def table(a):
    return '|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|\n|---|---:|---:|---:|---:|---:|---:|\n'+''.join(f'|{r.modelo}|{r.n:.0f}|{r.acierto:.2f}|{r.net:.2f}|{r.worst:.2f}|{r.dd:.2f}|{r.stress:.2f}|\n' for r in a.itertuples()).replace('nan','—')
doc=table(a)
for tag,years in zip(tags,['2016–18','2019–21','2022–28 dic 2026']):
    rid=js(tag+'.id.json')
    doc+=f"\n## {years} · [QC {rid['projectId']} / {rid['backtestId']}](https://www.quantconnect.com/project/{rid['projectId']}/{rid['backtestId']})\n\n"+table(v[v.tag==tag])
(p/'tablas.md').write_text(doc,encoding='utf8')

