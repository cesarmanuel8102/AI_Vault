from prep import *
import pandas as pd,numpy as np
p=Path('resultado');tags=['HIST','ANT','DYN']
def save(x,k):
    x.to_csv(p/(k+'.csv'),index=False,float_format='%.10g',encoding='utf-8-sig')
def readall(k):
    a=pd.concat([pd.read_csv(p/t/(k+'.csv')) for t in tags],ignore_index=True)
    save(a,k)
    return a
v=readall('carteras');t=readall('tiempo');f=readall('seleccion');s=readall('prediccion')
b=readall('pesos')
a=v.groupby(['g','i','modelo'],as_index=False).agg(ops=('n','sum'),wins=('wins','sum'),neto=('net','sum'),peor=('worst','min'),DD=('dd','max'),stress=('stress','sum'),comun=('common','sum'),lost=('lost','sum'),added=('added','sum'),late=('late','sum'),cost=('cost','sum'))
a['acierto']=100*a.wins/a.ops.replace(0,np.nan)
save(a,'resumen')
print(a[a.g==1].to_string(index=False))
s['loss']=s.brier*s.n;s['hits']=s.hit*s.n;s['forecast']=s['mean']*s.n
w=s.groupby(['g','m','i','modelo'],as_index=False)['n events loss tp fp hits forecast missing ticks'.split()].sum()
w['brier']=w.loss/w.n;w['tasa']=w.events/w.n;w['prob']=w.forecast/w.n;w['acierto']=w.hits/w.n;w['sens']=w.tp/w.events.replace(0,np.nan)
save(w,'detector')
print(w[(w.m==-1)&(w.g==1)].to_string(index=False))
h=f[f.nivel==1].groupby('g',as_index=False).sum(numeric_only=True)
h['latencia']=h.demora/h.cruces
for k in 'pico prima spread duracion cruces'.split():h[k]/=h.n
save(h,'selector')
print(h.to_string(index=False))
out=[]
for (tag,key),x in f[f.nivel==4].groupby(['tag','grupo']):
    if len(x)<2:continue
    x=x.set_index('g')
    z=x.loc[1,'n'];u=x.loc[0,'n']
    out.append([tag,key,z,u,*[x.loc[1,k]/z-x.loc[0,k]/u for k in ['cruces','pico','duracion','usd1','usd6']]])
pairs=pd.DataFrame(out,columns='tag grupo nA nR cruces pico duracion usd1 usd6'.split());save(pairs,'pareados')
if len(pairs):print('A-R',pairs.nA.sum(),np.average(pairs.iloc[:,4:],weights=pairs.nA,axis=0))
save(t.groupby(['g','minuto'],as_index=False).sum(numeric_only=True),'minutos')
cal=pd.concat([pd.DataFrame(js(p/tag/'Cal25.json'),columns='g i bin n forecast events'.split()).assign(tag=tag) for tag in tags])
save(cal,'calibracion')
assert v.late.sum()>=0
def table(a):
    return '|Modelo|Operaciones|Acierto %|Neto USD|Peor USD|DD %|Estrés USD|\n|---|---:|---:|---:|---:|---:|---:|\n'+''.join(f'|{r.modelo}|{r.ops:.0f}|{r.acierto:.2f}|{r.neto:.2f}|{r.peor:.2f}|{r.DD:.2f}|{r.stress:.2f}|\n' for r in a.itertuples()).replace('nan','—')
doc=table(a[a.g==1])
for tag in tags:
    z=js(tag+'.id.json')
    doc+=f"\n## {tag} · [QC {z['projectId']} / {z['backtestId']}](https://www.quantconnect.com/project/{z['projectId']}/{z['backtestId']})\n\n"+table(v[(v.g==1)&(v.tag==tag)].rename(columns=dict(n='ops',net='neto',worst='peor',dd='DD')))
    doc+='\n|Detector|Brier|AP|Límite inferior simultáneo de la ventaja de V25 en Brier|\n|---|---:|---:|---:|\n'
    for r in s[(s.g==1)&(s.tag==tag)&(s.m==-1)].itertuples():
        doc+=f'|{r.modelo}|{r.brier:.5f}|{r.ap:.5f}|{r.lower:.5f}|\n'
(p/'tablas.md').write_text(doc,encoding='utf8')

