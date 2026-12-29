from auditar15 import *
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
def dd(x):
    a=np.r_[0,np.cumsum(x)]
    return min(a-np.maximum.accumulate(a))
def summarize(t):
    z=t[t.trade==1];v=z.neto
    return dict(op=len(z),gana=(v>0).sum(),pierde=(v<0).sum(),acierto=(v>0).mean(),neto=v.sum(),peor=v.min(),mejor=v.max(),dd=dd(t.neto),estres=t.estres.sum(),prima=z.prima.sum(),comision=2*len(z),espera=(z.demora>0).sum(),base=z[z.S==1].neto.sum(),rescate=z[z.S==0].neto.sum(),nbase=z.S.sum(),nextra=len(z)-z.S.sum())
def matrix(t,field):
    return t.groupby(['mes','metodo'])[field].sum().unstack().reindex(index=months,columns=names,fill_value=0).fillna(0).values
def compare(t,weights):
    rows=[]
    x=t[t.metodo=='V14-E'].set_index('i')
    net=matrix(t,'neto');stress=matrix(t,'estres')
    nx=weights@(net-net[:,0:1]);sx=weights@(stress-stress[:,0:1])
    for i,k in enumerate(names):
        v=t[t.metodo==k].set_index('i')
        diff=v.neto-x.neto
        s=v.estres-x.estres
        add=(x.trade==0)&(v.trade==1)
        drop=(x.trade==1)&(v.trade==0)
        time=(x.trade==1)&(v.trade==1)&(v.entrada!=x.entrada)
        lo,hi,lim=np.quantile(nx[:,i],[.025,.975,.05/60])
        limit=np.quantile(sx[:,i],.05/60)
        d=dd(v.neto)-dd(x.neto)
        rows.append(dict(metodo=k,delta=diff.sum(),estres_delta=s.sum(),sin_mejor=diff.sum()-diff.max(),inf=lo,sup=hi,sim=lim,sim_estres=limit,dd_delta=d,supera=int(i in range(1,16) and lim>0 and limit>0 and d>=0 and diff.sum()>diff.max()),anade=add.sum(),quita=drop.sum(),nuevas_gan=(v.neto[add]>0).sum(),nuevas_perd=(v.neto[add]<0).sum(),sacrifica=(x.neto[drop]>0).sum(),evita=(x.neto[drop]<0).sum(),por_anadir=v.neto[add].sum(),por_quitar=-x.neto[drop].sum(),cambia_hora=time.sum(),por_hora=diff[time].sum()))
    return rows
def predict(t,field,weights):
    u=t[t[field].notna()].copy()
    def aggregate(value):
        return matrix(u.assign(z=value),'z')
    pos=aggregate(u[field]);neg=aggregate(1-u[field])
    tp=aggregate(u[field]*u.trade);fp=aggregate((1-u[field])*u.trade)
    assert np.all(pos==pos[:,[0]]) and np.all(neg==neg[:,[0]])
    def rat(a,b):return np.divide(a,b,out=np.full(a.shape,np.nan),where=b>0)
    def perf(f):
        return (rat(f(tp),f(pos[:,0:1]))+1-rat(f(fp),f(neg[:,0:1])))/2
    ba=perf(lambda a:a.sum(axis=0))
    y=perf(lambda a:weights@a)
    d=y-y[:,0:1]
    rows=[]
    for j,k in enumerate(names):
        np0=pos[:,j].sum();nn0=neg[:,j].sum()
        a=tp[:,j].sum();b=fp[:,j].sum()
        lo,hi=np.nanquantile(d[:,j],[.025,.975])
        rows.append(dict(metodo=k,objetivo=field,evaluables=int(np0+nn0),positivos=int(np0),activa=int(a+b),verdaderos=int(a),falsos=int(b),precision=a/(a+b) if a+b else np.nan,sensibilidad=a/np0,especificidad=1-b/nn0,equilibrada=ba[j],delta_pp=100*(ba[j]-ba[0]),inf_pp=100*lo,sup_pp=100*hi))
    return rows
def analyze():
    weights=np.random.default_rng(152912).multinomial(36,[1/36]*36,size=50000).astype(float)
    out={k:[] for k in ['resumen','direccion','anual','mensual','contrastes','prediccion','atribucion','control','regimen']}
    for lab in labels:
        x=pd.read_csv(D/('detalle_'+lab+'.csv'))
        g=pd.read_csv(D/('senales_'+lab+'.csv'))
        assert x.i.nunique()==len(g) and g.i.is_unique
        for name,v in x.groupby('metodo',sort=False):
            key=dict(muestra=lab,metodo=name)
            out['resumen'].append(dict(**key,**summarize(v)))
            for side,u in v.groupby('tipo'):out['direccion'].append(dict(**key,tipo=side,**summarize(u)))
            for year,u in v.groupby('year'):out['anual'].append(dict(**key,year=year,**summarize(u)))
            for sym,u in v[v.trade==1].groupby('ticker'):out['atribucion'].append(dict(**key,ticker=sym,**summarize(u)))
            for m,r in v.groupby('mes')[['neto','estres','trade']].sum().reindex(months,fill_value=0).iterrows():
                out['mensual'].append(dict(**key,mes=m,**r.to_dict()))
        out['contrastes'].extend(dict(muestra=lab,**r) for r in compare(x,weights))
        for side,u in x.groupby('tipo'):
            for field in ['sentido','positivo']:
                out['prediccion'].extend(dict(muestra=lab,tipo=side,**r) for r in predict(u,field,weights))
        def t(name):return x[x.metodo==name].set_index('i')
        for key,cn in [('R','D'),('R','DV'),('Q','V14-E'),('QA','A'),('A','A38'),('A38','V14-E'),('A','W36'),('V14-E','W38'),('A','A37'),('P','E39'),('P','E40'),('AP','A37'),('AP','A38alt'),('P','V14-E'),('AP','A'),('QA','QA38'),('RQAP','RQA')]:
            a=t(key);b=t(cn)
            both=(a.trade*b.trade==1)
            out['control'].append(dict(muestra=lab,prueba=key,control=cn,delta=(a.neto-b.neto).sum(),delta_estres=(a.estres-b.estres).sum(),ahorro=(b.prima-a.prima)[both].sum(),salida=(a.sale-b.sale)[both].sum(),omitidas=(b.trade[~both]).sum(),neto_omitidas=b.neto[~both].sum(),extra=a.neto[~both].sum()))
        for (s,side),u in g.groupby(['S','tipo']):
            a=t('R').loc[u.i];b=t('V14-E').loc[u.i]
            out['regimen'].append(dict(muestra=lab,S=s,tipo=side,elegibles=len(u),con_modelo=u.R.notna().sum(),original=b.trade.sum(),op=a.trade.sum(),base=b.neto.sum(),nuevo=a.neto.sum(),delta=a.neto.sum()-b.neto.sum()))
        print(lab,'E3 anticipa sin confirmar',len(g[(g.S==0)&(g.A==1)&(g.E!=1)]),'E3 pierde',len(g[(g.S==0)&(g.A!=1)&(g.E==1)]))
    for k,rows in out.items():save(pd.DataFrame(rows),k)
    print(pd.DataFrame(out['resumen'])[['muestra','metodo','op','gana','neto','peor','dd','estres']].to_string(index=False))
if __name__=='__main__':analyze()
