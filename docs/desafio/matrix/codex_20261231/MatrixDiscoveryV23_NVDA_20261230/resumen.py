from prep import *
import pandas as pd
r=Path("resultado")
f=pd.read_csv(r/'libros.csv').query('mode==0')
g=f.groupby('politica',sort=False).agg(ops=('n','sum'),ganan=('wins','sum'),neto=('net','sum'),estres=('stress','sum'),peor=('worst','min'),DDmaxTramo=('dd','max'),comunes=('matched','sum'),cobertura=('coverage','sum'))
g['acierto']=100*g.ganan/g.ops
g.to_csv(r/'resumen.csv',encoding='utf-8-sig')
print(g.round(2).to_string())
for k in ['DYN','ANT','HIST']:
    a=js(k+'.id.json')
    for src,h in js('../MatrixSpecialistV22_NVDA_20261230/'+k+'.id.json')['modules'].items():assert sha(src)==h and sha('../MatrixSpecialistV22_NVDA_20261230/'+src)==h
    assert a['protocol']==sha('PROTOCOLO.md')
print('V22 intacta')
