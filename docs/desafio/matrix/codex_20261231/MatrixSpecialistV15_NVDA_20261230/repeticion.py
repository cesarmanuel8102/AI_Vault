from prep import *
import pandas as pd,sys
R=Path('resultado')/sys.argv[1]
z=pd.read_csv(R/'episodios.csv').sort_values('id')
k=['argumento','tipo','decision','t','dte']
pred=[]
for _,r in z.iterrows():
    hist=z[(z.argumento==r.argumento)&(z.fecha<r.fecha)]
    h=hist[(hist[k]==r[k]).all(axis=1)]
    if h.empty:continue
    pred.append(dict(id=r.id,regla=r.argumento,previos=len(h),positivo=(h.efecto>0).sum(),mejora=int(r.efecto>0),efecto=r.efecto,
                     patron=int((h.efecto>0).mean()>.5),regla_simple=int((hist.efecto>0).mean()>.5),siempre=1,mantener=0))
q=pd.DataFrame(pred,columns=['id','regla','previos','positivo','mejora','efecto','patron','regla_simple','siempre','mantener'])
q.to_csv(R/'repeticiones.csv',index=False)
print(len(z),len(z.id.unique()),len(q),len(q.id.unique()),q.previos.median() if len(q) else None)
for code in ['B','C','D','total']:
    a=q if code=='total' else q[q.regla==code]
    print(code,len(a),[(u,int((a[u]==a.mejora).sum())) for u in ['patron','regla_simple','siempre','mantener']])

