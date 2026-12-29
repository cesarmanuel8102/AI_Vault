from evaluar import *
a=pd.read_csv(D/'pred_TRES.csv')
e=pd.read_csv(D/'economia.csv').set_index('tag')
a1=a[a.opera==1]
a2=a[(a.orden==2)&(a.sombra==1)]
assert set(a2.i)<=set(a1.i)
b=pd.concat([a1,a2])
t=pd.read_csv(D/'ordenes_TRES.csv')
assert not set(a1.i)&set(t[~t.nueva].i)
assert b.groupby(['i','ticker']).size().max()==1
for key,s in [('primera',a1),('segunda',a2),('ambas',b)]:
 print(key,len(s),s.neto.sum(),s.neto.min(),(s.neto>0).sum(),s[s.comun].neto.gt(0).sum(),s[s.comun].neto.lt(0).sum(),s.estres.sum(),s.groupby('anio').neto.sum().to_dict(),s.groupby('ticker').neto.sum().nlargest(2).to_dict(),s[s.ticker!='NVDA'].neto.sum(),s.groupby('i').neto.sum().min(),band(s))
print('first avg',a1.groupby(a1.neto>0).neto.agg(['size','mean','sum']))
print('combined',b.groupby(b.neto>0).neto.agg(['size','mean','sum']))
m=pd.concat([t[['i','dia','neto','estres','mes']],a2[['i','dia','neto','estres','mes']]]).groupby(['i','dia','mes'],as_index=False).sum()
print(m.neto.sum(),m.estres.sum(),m.neto.min(),band(m))
save(m,'sombra_dos_diaria')
save(b,'sombra_dos_altas')
for tag in tags:
 d=pd.read_csv(D/('ordenes_'+tag+'.csv'))
 x=e.loc[tag]
 assert len(d)==x.n and d.neto.sum()==x.neto and d.neto.min()==x.peor and d.estres.sum()==x.estres
 assert np.allclose(d.neto.cumsum()+10000,d.saldo)
 assert x.anual24+x.anual25+x.anual26==x.altas
 print(tag,'TOTAL wins',sum(d.neto>0),sum(d.neto<0),'worst', d.loc[d.neto.idxmin(),'contrato'])
print('orders',pd.read_csv(D/'corridas.csv').ordenes.sum())
