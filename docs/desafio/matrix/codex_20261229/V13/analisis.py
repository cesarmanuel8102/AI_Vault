from auditar import *
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
def acc(t,col):
    z=t[col].rank()
    y=t.h3>0
    n=y.sum()
    return (z[y].sum()-n*(n+1)/2)/(n*(len(t)-n)) if 0<n<len(t) else np.nan
def dd(usd):
    a=np.r_[0,np.cumsum(usd)]
    return min(a-np.maximum.accumulate(a))
def summarize(t):
    x=t[t.trade==1]
    v=x.neto
    return dict(dias=len(t),compras=len(x),fallan=int(t.seleccion.sum()-len(x)),gana=int((v>0).sum()),pierde=int((v<0).sum()),acierto=(v>0).mean(),neto=v.sum(),media=v.mean(),peor=v.min(),mejor=v.max(),dd=dd(t.neto),estres=t.estres.sum(),comision=2*len(x),sinMejor=v.sum()-v.max(),positivoMes=int((t.groupby('mes').neto.sum()>0).sum()),prima=x.prima.sum(),neto_por_prima=v.sum()/x.prima.sum() if len(x) else np.nan)
def pairperf(t):
    pair=[]
    features=['score','S','E','M','votos']
    for i,v in t[t.valid].groupby('i'):
        for a in v.itertuples():
            for b in v.itertuples():
                if a.h3<=b.h3:continue
                row=dict(i=i,dia=a.dia,gana=a.ticker,pierde=b.ticker)
                for k in features:
                    delta=getattr(a,k)-getattr(b,k)
                    if k=='score' or delta:
                        z=delta
                    else:z=a.score-b.score
                    row[k]=float(np.sign(z)+1)/2
                pair.append(row)
    p=pd.DataFrame(pair)
    return p,p.groupby('i')[features].mean()
def compare(a,b,ids):
    x=a.set_index('i');y=b.set_index('i')
    assert x.index.equals(y.index)
    diff=x.neto-y.neto
    mism=(x.ticker!=y.ticker)&((x.trade+y.trade)>0)
    mon=diff.groupby(x.mes).sum().reindex(months,fill_value=0).to_numpy()
    lo,hi=np.quantile(mon[ids].sum(axis=1),[.025,.975])
    return dict(delta=diff.sum(),dif_estres=x.estres.sum()-y.estres.sum(),variacion_op=x.trade.sum()-y.trade.sum(),cambio=mism.sum(),favorables=(diff>0).sum(),desfavorables=(diff<0).sum(),nuevas=(mism&(x.trade==1)).sum(),nuevas_ganadoras=(mism&(x.neto>0)).sum(),nuevas_perdedoras=(mism&(x.neto<0)).sum(),quitadas=(mism&(y.trade==1)).sum(),sacrificadas=(mism&(y.neto>0)).sum(),evitadas=(mism&(y.neto<0)).sum(),peor_diferencia=diff.min(),sin_mejor_dif=diff.sum()-diff.max(),inf95=lo,sup95=hi)
def analyse():
    rng=np.random.default_rng(122913)
    ids=rng.integers(0,36,size=(20000,36))
    summary=[];annual=[];split=[];deltas=[];tests=[];predict=[];extras=[];attrs=[];mensual=[]
    for lab in labels:
        t=pd.read_csv(D/('detalle_'+lab+'.csv'))
        c=pd.read_csv(D/('ofertas_'+lab+'.csv'))
        p,by=pairperf(c)
        save(p,'pares_'+lab)
        v=c[c.valid]
        for k in by:
            predict.append(dict(muestra=lab,variable=k,comparaciones=len(p),dias=len(by),pareado=by[k].mean(),auc=acc(v,k),n=len(v),tasa=(v.h3>0).mean(),faltan_orb=(c.orb<0).sum(),positivas=(v[k]>0).sum(),acierto_cond=(v.loc[v[k]>0,'h3']>0).mean()))
        for col in ['fuente','orb','S','E','M','votos','tipo']:
            for val,r in c.groupby(col):
                f=r[r.valid]
                extras.append(dict(muestra=lab,variable=col,valor=val,candidatas=len(r),validas=len(f),promedio=f.h3.mean(),acierto=(f.h3>0).mean()))
        for name,x in t.groupby('metodo',sort=False):
            assert x.i.is_unique and x.dia.is_monotonic_increasing
            x=x.copy()
            key=dict(muestra=lab,metodo=name)
            summary.append(dict(**key,**summarize(x)))
            for year,a in x.groupby('year'):
                annual.append(dict(**key,year=year,**summarize(a)))
            for side in ['call','put']:
                split.append(dict(**key,tipo=side,**summarize(x[x.tipo==side])))
            for comp in ['V4','V11R','A','SEM']:
                y=t[t.metodo==comp]
                deltas.append(dict(**key,control=comp,**compare(x,y,ids)))
            for m0 in months:
                a=x[x.mes==m0]
                mensual.append(dict(**key,mes=m0,n=a.trade.sum(),neto=a.neto.sum(),estres=a.estres.sum()))
            for sym,a in x[x.trade==1].groupby('ticker'):
                attrs.append(dict(**key,ticker=sym,n=len(a),neto=a.neto.sum(),estres=a.estres.sum(),peor=a.neto.min()))
        x=t[t.metodo=='SEM'].set_index('i')
        y=t[t.metodo=='A'].set_index('i')
        a=x[['dia','ticker','neto','trade','tipo','estres']].join(y[['ticker','neto','trade','tipo','estres']],rsuffix='_A')
        a['delta']=a.neto-a.neto_A
        save(a[a.ticker!=a.ticker_A].reset_index(),'cambios_'+lab)
    for k,rows in [('resumen',summary),('anual',annual),('sentido',split),('comparacion',deltas),('prediccion',predict),('diagnostico',extras),('atribucion',attrs),('mensual',mensual)]:
        save(pd.DataFrame(rows),k)
    print(pd.DataFrame(summary).iloc[:22][['metodo','compras','neto','peor','estres']].to_string(index=False))
if __name__=='__main__':analyse()
