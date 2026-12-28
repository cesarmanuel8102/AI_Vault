from cuentas import *
def profile(t):
    v=t.neto.dropna()
    return dict(n=len(v),positivas=int((v>0).sum()),negativas=int((v<0).sum()),neto=v.sum(),media=v.mean(),peor=v.min(),mejor=v.max(),sin_mejor=v.sum()-max(0,v.max()),estres=t.estres.sum(),medio=t.medio.sum(),cruce=t.cruce.sum(),fees=len(v)*2)
def cut(t,cols):
    return pd.DataFrame([{**dict(zip(cols,idx if isinstance(idx,tuple) else (idx,))),**profile(v)} for idx,v in t.groupby(cols)])
def agreement(t):
    allcases=[]
    for i,v in t.groupby('i'):
        rows=[]
        for a,b in combinations(v.itertuples(),2):
            if a.neto==b.neto:continue
            scores={k:float(.5+.5*np.sign((getattr(a,k)-getattr(b,k))*(a.neto-b.neto))) for k in ['pred','impulso','ajustada']}
            rows.append(scores)
        if rows:allcases.append(dict(i=i,dia=v.dia.iloc[0],pares=len(rows),**pd.DataFrame(rows).mean().to_dict()))
    days=pd.DataFrame(allcases)
    save(days,'concordancia')
    if not days.empty:print('sesiones con competencia',len(days),days[['pred','impulso','ajustada']].mean().to_dict())
def analyze(book,df):
    atm=df[df.tipo=='ATM']
    valid=df[df.admisible & df.neto.notna()].copy()
    save(valid,'revalidaciones')
    save(cut(atm,['motivo']),'atm_motivo')
    save(cut(valid,['motivo']),'admisibles_motivo')
    save(cut(valid,['grupo','anio']),'admisibles_grupo')
    save(cut(valid,['ticker']),'admisibles_activo')
    agreement(valid)
    z=[]
    for field in ['total','anio','grupo','tipo','historial']:
        valid['total']='panel'
        valid['historial']=np.where(valid.n>0,'con','sin')
        for k,u in valid.groupby(field):
            a=u.neto
            z.append(dict(eje=field,segmento=k,n=len(u),sesiones=u.i.nunique(),media=a.mean(),pred=u.pred.mean(),ajuste=u.ajustada.mean(),mae=(a-u.pred).abs().mean(),mae_apr=(a-u.ajustada).abs().mean(),mae_cero=a.abs().mean(),signo=((a*u.pred)>0).mean(),signo_apr=((a*u.ajustada)>0).mean(),neutras=int((a==0).sum())))
    save(pd.DataFrame(z),'calibracion')
    stats=[]
    for label,r in [('ATM sin filtros',atm),('Representantes 10:31',df[df.representante]),('Representantes 10:32',df[df.admisible])]:
        stats.append(dict(grupo=label,casos=len(r),sesiones=r.i.nunique(),faltantes=int(r.neto.isna().sum()),**profile(r.dropna(subset=['neto']))))
    save(pd.DataFrame(stats),'diagnostico')
    print(pd.DataFrame(stats).to_string(index=False))
def simulate(tag,book):
    ds=decision(tag,book)
    return pd.DataFrame([s for k,a,s in ds.values() if s],columns=['i','dia','mes','anio','ticker','grupo','tipo','neto','medio','cruce','estres'])
def rankcompare(book):
    z=[]
    for i,v in book.items():
        ords=[]
        for tag in ['MEC','APR','ORD','SIN']:
            row=decision(tag,{i:v})[i]
            ords.append(row)
        m,a,o,c=ords
        rec=dict(i=i,dia=panel.loc[i].dia,distinto=m[0]!=o[0],ambos=bool(m[1] and o[1]),cambio_apr=a[:2]!=c[:2])
        for key,(k,kind,r) in zip(['MEC','APR','ORD','SIN'],ords):
            rec[key+'_candidato']=k;rec[key+'_tipo']=kind
            rec[key]=r['neto'] if r else 0.
        rec['ventaja_orden']=rec['ORD']-rec['MEC']
        rec['ventaja_aprendizaje']=rec['APR']-rec['SIN']
        z.append(rec)
    z=pd.DataFrame(z)
    save(z,'elecciones')
    save(z.groupby(['distinto','ambos']).agg(n=('i','size'),mec=('MEC','sum'),ord=('ORD','sum'),delta=('ventaja_orden','sum')).reset_index(),'desacuerdos')
def finish():
    book,df=report()
    analyze(book,df);rankcompare(book)
    methods=['AMP','AUD','REG','MEC','APR','ORD']
    runs=[];tapes={};extras={};metrics=[];years=[];by=[];diff=[]
    months=pd.DataFrame(index=pd.period_range('2024-01','2026-12',freq='M').astype(str))
    for tag in methods:
        t,run=verify(tag,book)
        runs.append(run)
        if tag=='AMP':base_t=t
        else:compare(base_t,t)
        if tag in ('AUD','REG'):continue
        tapes[tag]=t
        extras[tag]=x=t[t.nueva]
        months[tag]=t.groupby('mes').neto.sum().reindex(months.index,fill_value=0.)
        best=x.groupby('ticker').neto.sum().sort_values(ascending=False)
        metrics.append(dict(brazo=tag,**profile(t),altas=len(x),delta=x.neto.sum(),peor_extra=x.neto.min(),estres_extra=x.estres.sum(),sin_mejor_alta=profile(x)['sin_mejor'],lider=best.index[0] if len(best) else '-',sin_lider=x.neto.sum()-max(0,best.max()),dia_peor=t.loc[t.neto.idxmin(),'dia'],peor_contrato=t.loc[t.neto.idxmin(),'contrato']))
        for y in ['2024','2025','2026']:
            b=x[x.anio==y]
            years.append(dict(brazo=tag,anio=y,**profile(t[t.anio==y]),altas=len(b),delta=b.neto.sum(),estres_extra=b.estres.sum()))
        for field in ['ticker','grupo','tipo']:
            for q,u in x.groupby(field):by.append(dict(brazo=tag,eje=field,clase=q,**profile(u)))
    for tag in ['MEC','APR','ORD','SIN']:
        r=simulate(tag,book)
        if tag!='SIN':assert r.set_index('i').neto.to_dict()==extras[tag].set_index('i').neto.to_dict()
        else:months['SIN']=months.AMP+r.groupby('mes').neto.sum().reindex(months.index,fill_value=0.).astype(float)
        save(r,'altas_'+tag)
        diff.append(dict(brazo=tag,**profile(r)))
    months['CASH']=0.
    save(months.rename_axis('mes').reset_index(),'meses')
    save(pd.DataFrame(diff),'adicionales')
    ix=np.random.default_rng(20261228).integers(0,36,(10000,36))
    ci=[]
    for k in ['AMP','MEC','APR','ORD']:
        for h in (['CASH'] if k=='AMP' else ['CASH','AMP']+(['MEC'] if k=='ORD' else ['SIN'] if k=='APR' else [])):
            d=(months[k]-months[h]).to_numpy()
            l,u=np.quantile(d[ix].sum(1),[.025,.975])
            ci.append(dict(brazo=k,referencia=h,delta=d.sum(),inf=l,sup=u))
    for m in metrics:
        tag=m['brazo']
        m['pasa']=bool(m['altas']>=12 and min(m['sin_mejor_alta'],m['estres_extra'])>0 and all(rr['delta']>0 for rr in years if rr['brazo']==tag) and all(r['inf']>0 for r in ci if r['brazo']==tag and r['referencia'] in ['CASH','AMP']))
    save(pd.DataFrame(ci),'intervalos');save(pd.DataFrame(runs),'corridas');save(pd.DataFrame(years),'anual');save(pd.DataFrame(by),'segmentos')
    save(pd.concat(tapes.values()),'operaciones');save(pd.DataFrame(metrics),'cuentas')
    print(pd.DataFrame(metrics).to_string(index=False))
if __name__=='__main__':finish()

