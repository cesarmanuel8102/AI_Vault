from auditar import *
a=decode()
for tag in ['V4','V7','V8']:run(a,tag)
rt=js('V8.qc.json')['runtimeStatistics']
rng=np.random.default_rng(81230)
ix=rng.integers(0,36,(10000,36))
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
mask=draws(a.to_dict('records'))
assert not mask[:,a.cut.to_numpy()==0].any()
prop=np.zeros(len(a))
for year in sorted(set(a.year)):
    for nv in (False,True):
        hits=((a.year==year)&((a.ticker=='NVDA')==nv)&(a.cut==1)).to_numpy()
        n=int(a.retain[hits].sum())
        assert (mask[:,hits].sum(axis=1)==n).all()
        if hits.any():prop[hits]=n/hits.sum()
assert (a[a.cut==1].Vnet[a[a.cut==1].Hnet>0]<=0).all()
print('sin evidencia',a[a.cut==1].u5.isna().sum(),'datos',a.status.value_counts().to_dict())
summary=[];matrix=[];ci=[];detail=[];obs=[];placebo=[];byyear=[]
for label,select in [('todos',np.ones(len(a),bool)),('sin_NVDA',(a.ticker!='NVDA').to_numpy())]:
    b=a[select]
    v=b.cut.to_numpy(bool)
    keep=b.retain.to_numpy(bool)
    ran=mask[:,select]
    pr=prop[select]
    def nets(lag,stress):
        def get(k):
            return b[k+'net'].to_numpy(float)-((2+b[k+'cross']).to_numpy() if stress else 0)
        h=get('HL' if lag else 'H')
        f=get('FL' if lag else 'F')
        s=np.where(v,f,h)
        t=np.where(keep,h,s)
        return dict(V4=h,V7=s,V8=t,azar=s+pr*(h-s)),np.where(ran,h,s)
    x,r=nets(False,False)
    h,s,t=x['V4'],x['V7'],x['V8']
    wins=h>0
    losers=h<0
    assert (wins|losers).all()
    assert (t==b.Wnet).all() and (s==b.Vnet).all()
    check=[len(h),h.sum(),h.min(),s.sum(),s.min(),t.sum(),t.min(),keep.sum(),(keep&wins).sum(),((t<=0)&wins).sum(),r.sum(),r.min(axis=1).sum(),(r.sum(axis=1)>=t.sum()).sum()]
    assert ','.join(str(int(k)) for k in check)==rt['P8'+('all' if label=='todos' else 'ex')]
    for k in ['V4','V7','V8']:
        u=x[k]
        summary.append(dict(universo=label,metodo=k,n=len(u),gana=sum(u>0),pierde=sum(u<0),cero=sum(u==0),neto=u.sum(),saldo=10000+u.sum(),peor=u.min(),fecha=b.dia.iloc[u.argmin()],ticker=b.ticker.iloc[u.argmin()],vs_V4=(u-h).sum(),vs_V7=(u-s).sum(),ganadoras_V4=wins.sum(),sacrificadas=sum(wins&(u<=0)),ahorro=(u-h)[losers].sum(),coste_ganadoras=(u-h)[wins].sum(),perdedoras_rescatadas=(losers&(u>0)).sum()))
        for year in (2024,2025,2026):
            q=(b.year==year).to_numpy()
            byyear.append(dict(universo=label,metodo=k,periodo=year,n=q.sum(),neto=u[q].sum(),peor=u[q].min(),sacrificadas=(q&wins&(u<=0)).sum(),vs_V4=(u-h)[q].sum(),vs_V7=(u-s)[q].sum()))
    for action,g in [('mantener',keep),('vender',v&~keep),('total',v)]:
        diff=h-s
        matrix.append(dict(universo=label,accion=action,n=g.sum(),recuperan_V4=sum(wins&g),pierden_V4=sum(losers&g),tasa_ganar=wins[g].mean() if g.any() else None,mejor_esperar=sum(g&(diff>0)),peor_esperar=sum(g&(diff<0)),empate=sum(g&(diff==0)),H3=h[g].sum(),salida_V7=s[g].sum(),diferencia=diff[g].sum(),vs7_ganadoras=diff[g&wins].sum(),vs7_perdedoras=diff[g&losers].sum(),perdedoras_mejoran=sum(g&losers&(diff>0)),perdedoras_empeoran=sum(g&losers&(diff<0))))
    for grp in ['G71','F27','A65']:
        g=(b.grupo==grp).to_numpy()
        detail.append(dict(universo=label,grupo=grp,n=sum(g),V4=h[g].sum(),V7=s[g].sum(),V8=t[g].sum(),cortes=(v&g).sum(),mantener=(g&keep).sum(),vs_V7=(t-s)[g].sum(),vs_V4=(t-h)[g].sum()))
    for scen,lag,cost in [('base',False,False),('x2',False,True),('retraso',True,False),('x2_retraso',True,True)]:
        y,z=nets(lag,cost)
        e=y['V8']
        for k,u in y.items():
            obs.append(dict(universo=label,escenario=scen,modo=k,neto=u.sum(),peor=u.min() if k!='azar' else z.min(axis=1).mean(),vs_V8=(u-e).sum()))
            if k=='V8':continue
            diff=e-u
            per=pd.Series(diff,index=b.mes).groupby(level=0).sum().reindex(months,fill_value=0)
            sim=per.to_numpy()[ix].sum(axis=1)
            ci.append(dict(universo=label,escenario=scen,contra=k,delta=diff.sum(),inf=np.quantile(sim,.025),sup=np.quantile(sim,.975),positivo=(sim>0).mean(),mejor_dia=b.dia.iloc[diff.argmax()],sin_mejor=diff.sum()-diff.max(),meses_gana=sum(per>0),meses_pierde=sum(per<0)))
        for name,distribution,compare,exact in [('neto',z.sum(axis=1),e.sum(),y['azar'].sum()),('rescatadas_V4',(ran[:,wins]).sum(axis=1),sum(keep&wins),pr[wins].sum())]:
            if name!='neto' and scen!='base':continue
            placebo.append(dict(universo=label,escenario=scen,metrica=name,obs=compare,media=distribution.mean(),exacta=exact,inf=np.percentile(distribution,2.5),sup=np.percentile(distribution,97.5),azar_igual_o_mejor=(distribution>=compare).mean()))
    print(label,'Efecto frente a V7 por recuperación esperada de V4 y NVDA:')
    print(b[keep].groupby([b.ticker=='NVDA',b.Hnet>0]).V8_vs_V7.agg(['size','sum','min','max']))
for data,file in [(summary,'resumen'),(matrix,'discriminacion'),(ci,'intervalos'),(detail,'grupos'),(obs,'estres'),(placebo,'placebo'),(byyear,'anual')]:
    df=pd.DataFrame(data)
    save(df,file)
    if file=='estres':print(df.pivot(index=['universo','escenario'],columns='modo',values='neto').round(2))
    elif file in ['placebo','intervalos']:print(df[df.escenario=='base'].round(4).to_string(index=False))
    elif file=='anual':print(df[df.metodo=='V8'].to_string(index=False))
    else:print(df.round(4).to_string(index=False))
print('extremos')
print(a.loc[[a.V8_vs_V7.idxmin(),a.V8_vs_V7.idxmax(),a.V8_vs_V4.idxmin(),a.V8_vs_V4.idxmax()],['dia','ticker','Hnet','Vnet','Wnet','Whm']])
