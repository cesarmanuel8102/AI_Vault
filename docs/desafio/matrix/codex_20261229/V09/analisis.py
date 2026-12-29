from validar_modelo import *
a=decode()
for k in ('V4','V7','V8','V9'):run(a,k)
t=check_training(a)
rt=js('V9.qc.json')['runtimeStatistics']
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
boot=np.random.default_rng(91230).integers(0,36,(10000,36))
rng=np.random.RandomState(91229)
res=[];stress=[];ci=[];pred=[];byyear=[];out=[];dist=[];classify=[]
for label,ex in [('todos',False),('sin_NVDA',True)]:
    b=a[a.ticker!='NVDA'].copy() if ex else a.copy()
    cut=b.cut.to_numpy(bool)
    k1,k2,k3=scores[3:] if ex else scores[:3]
    def decision(k):return b[k].fillna(1).to_numpy()>0
    keep9=cut&decision(k1)
    side=b.retain.to_numpy(bool)
    chosen={'V4':cut,'V7':cut&False,'V8':side,'V9':keep9,'Media':cut&decision(k2),'Solo':cut&decision(k3)}
    y=b.Hnet.to_numpy(float)
    wins=y>0
    losers=y<0
    n=len(b)
    prop=np.zeros(n)
    rmask=np.zeros((10000,n),bool)
    for year in sorted(set(b.year)):
        for nv in (False,True):
            g=cut&(b.year==year).to_numpy()&((b.ticker=='NVDA').to_numpy()==nv)
            m=int(g.sum());r=int(keep9[g].sum())
            if m:
                prop[g]=r/m
                rmask[:,g]=rng.random_sample((10000,m)).argsort(axis=1)<r
    assert (rmask.sum(axis=1)==keep9.sum()).all()
    def nets(lag=False,cost=False):
        def get(k):
            k=k+('L' if lag else '')
            return b[k+'net'].to_numpy(float)-(b[k+'cross'].to_numpy()+2 if cost else 0.)
        h,f=get('H'),get('F')
        v=np.where(cut,f,h)
        x={k:np.where(j,h,v) for k,j in chosen.items()}
        x['Azar']=v+prop*(h-v)
        return x,np.where(rmask,h,v)
    x,z=nets()
    v=x['V9']
    assert (v==b['Xnet' if ex else 'Nnet']).all()
    check=[n,y.sum(),x['V7'].sum(),x['V8'].sum(),v.sum(),v.min(),sum((v<=0)&wins),x['Media'].sum(),x['Solo'].sum()]
    assert ','.join(str(int(i)) for i in check)==rt['P9'+('ex' if ex else 'all')]
    for k,sel in chosen.items():
        r=x[k]
        res.append(dict(universo=label,modo=k,n=n,ganan=sum(r>0),pierden=sum(r<0),neto=r.sum(),peor=r.min(),fecha=b.dia.iloc[r.argmin()],ticker=b.ticker.iloc[r.argmin()],vs4=(r-y).sum(),vs8=(r-x['V8']).sum(),vs7=(r-x['V7']).sum(),sacrificadas=sum(wins&(r<=0)),recuperadas=sum(cut&wins&(r>0)),ahorro=(r-y)[losers].sum(),impacto_ganadoras=(r-y)[wins].sum()))
        classify.append(dict(universo=label,modo=k,cortes=cut.sum(),retenidas=sel.sum(),recuperadas=sum(wins&sel),perdedoras=sum(losers&sel),precision=wins[sel].mean() if sel.any() else None,recall=sum(wins&sel)/sum(wins&cut),esperar_mejora=sum(sel&(y>x['V7'])),esperar_empeora=sum(sel&(y<x['V7'])),esperar_iguala=sum(sel&(y==x['V7'])),ganancia_rescatadas=(r-x['V7'])[wins].sum(),impacto_perdedoras=(r-x['V7'])[losers].sum(),nuevas_vs8=sum(sel&wins&~side),cede_vs8=sum(side&wins&~sel),coinciden=sum(side&wins&sel)))
        for yr in sorted(set(b.year)):
            sel=(b.year==yr).to_numpy()
            byyear.append(dict(universo=label,modo=k,year=yr,n=sum(sel),neto=r[sel].sum(),peor=r[sel].min(),vs4=(r-y)[sel].sum(),vs8=(r-x['V8'])[sel].sum(),sacrificadas=sum(sel&wins&(r<=0))))
    for scen,lag,cost in [('base',False,False),('x2',False,True),('retraso',True,False),('x2_retraso',True,True)]:
        arms,z=nets(lag,cost)
        e=arms['V9']
        for k,r in arms.items():
            d=e-r
            stress.append(dict(universo=label,escenario=scen,modo=k,neto=r.sum(),peor=r.min() if k!='Azar' else z.min(1).mean(),V9_menos_control=d.sum()))
            if k=='V9':continue
            per=pd.Series(d,index=b.mes).groupby(level=0).sum().reindex(months,fill_value=0)
            samples=per.to_numpy()[boot].sum(axis=1)
            ci.append(dict(universo=label,escenario=scen,contra=k,cambio=d.sum(),inf=np.quantile(samples,.025),sup=np.quantile(samples,.975),positivo=(samples>0).mean(),mejor=b.dia.iloc[d.argmax()],sin_mejor=d.sum()-max(d),meses_gana=sum(per>0),meses_pierde=sum(per<0)))
        for metric,ds,obs,expected in [('neto',z.sum(1),e.sum(),arms['Azar'].sum()),('rescates',rmask[:,wins].sum(1),sum(keep9&wins),prop[wins].sum())]:
            if metric!='neto' and scen!='base':continue
            dist.append(dict(universo=label,escenario=scen,tipo=metric,V9=obs,media=ds.mean(),esperanza=expected,igual_o_mejor=(ds>=obs).mean(),inf=np.quantile(ds,.025),sup=np.quantile(ds,.975)))
    q=b[cut].copy()
    q['objetivo']=q.Hnet-q.Vnet
    for name,g in [('disponible',q),('comun',q.dropna(subset=[k1,k2,k3]))]:
        for method,col in [('V9',k1),('Media',k2),('Solo',k3)]:
            w=g[g[col].notna()]
            err=w[col]-w.objetivo
            pred.append(dict(universo=label,corte=name,modo=method,n=len(w),mae=err.abs().mean(),rmse=np.sqrt((err**2).mean()),sesgo=err.mean(),signo=((w[col]>0)==(w.objetivo>0)).mean(),acierto_positivo=sum((w[col]>0)&(w.objetivo>0)),base_positivo=(w.objetivo>0).mean()))
    d=b[['dia','ticker','Hnet','Vnet','Wnet','cut']].copy()
    d['universo']=label;d['pred']=b[k1];d['mantener']=keep9;d['V9']=v
    d['V9_vs_V8']=v-x['V8'];d['V9_vs_V4']=v-y;d['V9_vs_V7']=v-x['V7']
    d['sacrificada']=wins&(v<=0);d['recuperada']=cut&wins&(v>0)
    out.append(d.reset_index())
    print(label,'mejor y peor vs V8',d.loc[[d.V9_vs_V8.idxmax(),d.V9_vs_V8.idxmin()],['dia','ticker','Hnet','Wnet','V9','V9_vs_V8']].to_string())
    print('faltantes',q[k1].isna().sum(),'diferencias de decision vs full',sum(q.keep9!=(q[k1].fillna(1)>0)))
save(pd.concat(out),'detalle')
for ds,k in [(res,'resumen'),(ci,'intervalos'),(stress,'estres'),(pred,'pronostico'),(byyear,'anual'),(dist,'placebo'),(classify,'clasificacion')]:
    df=pd.DataFrame(ds)
    save(df,k)
    if k in ('intervalos','placebo'):print(df[df.escenario=='base'].round(3).to_string(index=False))
    elif k=='estres':print(df.pivot(index=['universo','escenario'],columns='modo',values='neto').round(2))
    elif k in ('anual','clasificacion'):print(df[df.modo=='V9'].round(3).to_string(index=False))
    else:print(df.round(3).to_string(index=False))
aux=t[t.fuente.isin(['A','B'])&t.pronostico.notna()].copy()
aux['mantiene']=aux.pronostico>0
aux['beneficio']=aux.delta>0
aux['correcto']=aux.mantiene==aux.beneficio
aux['error']=(aux.pronostico-aux.delta).abs()
print('Sombra descriptiva',aux.groupby('mantiene').agg(n=('day','size'),dias=('day','nunique'),p=('beneficio','mean'),incremento_medio=('delta','mean'),mae=('error','mean')).to_string())
