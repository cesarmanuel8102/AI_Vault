from cuentas import *
from itertools import combinations
tags=['REF','PRO','PAG','DOS','TRES']
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
ix=np.random.default_rng(20261228).integers(0,36,(10000,36))
def band(a):
    s=a.groupby('mes').neto.sum().reindex(months,fill_value=0.).to_numpy()
    return np.quantile(s[ix].sum(1),[.025,.975])
def assess(tag,t):
    a=t[t.nueva]
    r=a.groupby(a.anio.astype(int)).neto.sum()
    k=a.groupby('ticker').neto.sum()
    x=a.merge(common[keys],on=keys)
    lo,hi=band(a)
    l,h=band(t)
    y=a.neto.sum()
    assert y+470==t.neto.sum() and y==sum(r.get(yr,0) for yr in (2024,2025,2026))
    return dict(tag=tag,n=len(t),nuevas=len(a),gana=(a.neto>0).sum(),pierde=(a.neto<0).sum(),neutra=(a.neto==0).sum(),recupera202=(x.neto>0).sum(),pierde334=(x.neto<0).sum(),neto536=x.neto.sum(),peor536=x.neto.min(),altas=y,neto=t.neto.sum(),peor=t.neto.min(),peor_extra=a.neto.min(),mejor_extra=a.neto.max(),saldo=t.neto.sum()+10000,estres=t.estres.sum(),estres_altas=a.estres.sum(),medio=a.medio.sum(),cruce=a.cruce.sum(),comisiones=len(a)*2,anual24=r.get(2024,0),anual25=r.get(2025,0),anual26=r.get(2026,0),lider=k.idxmax() if len(k) else '-',sin_lider=y-k.max() if len(k) else 0,inf_ref=lo,sup_ref=hi,inf_cash=l,sup_cash=h,dd_usd=(t.saldo-t.saldo.cummax().clip(lower=10000)).min())
def stats(tag,df):
    d=df[df.comun].copy()
    assert len(d)==536 and (d.neto>0).sum()==202
    pairs=[]
    for _,s in d.groupby('i'):
        m=[.5+.5*np.sign((p-q)*(u-w)) for (p,u),(q,w) in combinations(s[['z','neto']].values,2) if (u>0)!=(w>0)]
        if m:pairs.append(np.mean(m))
    use=df[df.opera==1]
    return dict(tag=tag,n=len(d),media=d.z.mean(),real=d.neto.mean(),mae=(d.z-d.neto).abs().mean(),brier=((d.r-d.hit)**2).mean(),p=d.r.mean(),frecuencia_H3=d.hit.mean(),positivas=(d.z>0).sum(),ganan_positivas=((d.z>0)&(d.neto>0)).sum(),signo=((d.z>0)==(d.neto>0)).mean(),mixtos=np.mean(pairs),dias_mixtos=len(pairs),propuestas=df.candidato.sum(),ejecutadas=len(use),rechazos_1032=df.candidato.sum()-len(use))
def sizing(tag,d,t):
    for rank,name in [(2,'segunda entrada'),(1,'segundo contrato')]:
        q=d[d.orden==rank]
        u=q[q.sombra==1]
        miss=(q.sombra==-1).sum()
        if rank==2:assert set(u.i)<=set(d[d.opera==1].i)
        by=t.set_index('i').neto.add(u.set_index('i').neto,fill_value=0.)
        gross=u.neto.sum()
        y=u.groupby('anio').neto.sum()
        k=u.groupby('ticker').neto.sum()
        s=assess(tag,t)
        pass1=(s['nuevas']>=12 and min(s[z] for z in ['anual24','anual25','anual26','estres_altas','sin_lider'])>0)
        pass2=(not miss and len(u)>=12 and len(y)==3 and y.min()>0 and u.estres.sum()>0 and gross>k.max())
        yield dict(tag=tag,prueba=name,unidades_adicionales=len(u),sin_salida_verificable=miss,altas_gana=(u.neto>0).sum(),altas_pierde=(u.neto<0).sum(),delta_medido=gross,neto_total=t.neto.sum()+gross if not miss else None,estres_delta=u.estres.sum(),peor_dia=by.min() if not miss else None,base_pasa=pass1,tamano_pasa=pass2)
def run():
    accounts=[];statslist=[];costs=[];runs=[];sensitivity=[];observed=None
    for tag in tags:
        df=decode(tag)
        t,sm=verify(tag,df)
        compare(bench,t)
        save(t,'ordenes_'+tag)
        cols=keys+['hit','p','ndias','c1','c2','netQC','amplitud']
        if observed is None:observed=df[cols]
        else:pd.testing.assert_frame_equal(observed,df[cols])
        accounts.append(t)
        runs.append(sm)
        statslist.append(stats(tag,df))
        costs.append(assess(tag,t))
        sensitivity.extend(sizing(tag,df,t))
    save(pd.DataFrame(runs),'corridas')
    a=pd.concat(accounts,ignore_index=True)
    save(a,'cartera')
    save(pd.DataFrame(statslist),'prediccion')
    save(pd.DataFrame(costs),'economia')
    save(pd.DataFrame(sensitivity),'capacidad')
    for col in ['ticker','anio','tipo','mes']:
        save(a[a.nueva].groupby(['brazo',col]).neto.agg(['size','sum','min','max']).reset_index(),'altas_'+col)
    print(pd.DataFrame(costs)[['tag','n','gana','pierde','recupera202','pierde334','neto','peor','estres']])
if __name__=='__main__':run()
