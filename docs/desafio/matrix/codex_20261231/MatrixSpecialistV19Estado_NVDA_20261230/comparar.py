from prep import *
import numpy as np,pandas as pd
root=Path('resultado')
fixed=Path(r'D:\MatrixSpecialistV19_NVDA_20261230')
out=[]
for tag,label in [('DYN','2022-2026'),('ANT','2019-2021'),('HIST','2016-2018')]:
    R=root/tag
    F=fixed/'resultado'/('V19' if tag=='DYN' else tag)
    ops=pd.read_csv(R/'operaciones.csv')
    fixedops=pd.read_csv(F/'operaciones.csv')
    for sale,df,d,origin,Ftag in [('variable',ops,R,Path('.'),tag),('fija',fixedops,F,fixed,F.name)]:
        q=js(origin/(Ftag+'.id.json'))
        z=pd.read_csv(d/'comparacion.csv')
        for _,rec in z.iterrows():
            key=rec.modelo;mode=rec.compra
            vals=df[(df.modelo==key)&(df.compra==mode)].set_index('id').sort_index()
            base=ops[(ops.modelo=='Fija60')&(ops.compra==mode)].set_index('id').sort_index()
            assert vals.index.equals(base.index)
            assert vals.ask.fillna(-1).equals(base.ask.fillna(-1))
            assert rec.n==base.operada.sum() and rec.neto==vals.neto.sum()
            assert rec.vs_Fija60==(vals.neto-base.neto).sum()
            if key=='Fija60':assert vals.neto.equals(base.neto)
            out.append(dict(periodo=label,prueba=sale,**{k:rec[k] for k in ['compra','modelo','n','ganadoras','acierto','neto','peor','dd','estres','vs_Fija60','fallos','bloqueos','retraso']},link=f"https://www.quantconnect.com/project/{q['projectId']}/{q['backtestId']}"))
a=pd.DataFrame(out)
assert len(a)==234 and not a.duplicated(['periodo','prueba','compra','modelo']).any()
a.to_csv(root/'resumen_conjunto.csv',index=False,float_format='%.7g',encoding='utf-8-sig')
print(len(a),'libros comparados',len(a.link.unique()),'backtests')
print(a.query('prueba=="variable" & compra=="Compra6" & modelo in ["Fija60","H1+H3","H1+H2+H3+H4"]').iloc[:,:14].round(2).to_string(index=False))
