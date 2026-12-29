from auditar import *
a=decode()
for k in ['V4','V7']:run(a,k)
rt=js('V7.qc.json')['runtimeStatistics']
mask=draws(a.to_dict('records'))
elig=(a.status=='eligible')
assert not mask[:,~elig.to_numpy()].any()
p=np.zeros(len(a))
for year in sorted(set(a.year)):
    for nv in (False,True):
        g=(a.year==year)&((a.ticker=='NVDA')==nv)&elig
        count=int(a.cut[g].sum())
        assert (mask[:,g.to_numpy()].sum(axis=1)==count).all()
        if g.any():p[g]=count/g.sum()
print('status',a.status.value_counts().to_dict(), 'salidas fijas',a.Fhm[elig].value_counts().to_dict(), 'faltan barras',sum(60-a.nbar))
print('importe por accion',a.groupby(a.ticker=='NVDA')[['Hnet','Vnet','Fnet','cut','cambio']].sum().to_string())
summary=[];boots=[];losses=[];groups=[];details=[];risks=[]
rng=np.random.default_rng(71230)
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
idx=rng.integers(0,36,(10000,36))
for label,included in [('todos',np.ones(len(a),dtype=bool)),('sin_NVDA',(a.ticker!='NVDA').to_numpy())]:
    sub=a.loc[included]
    m=mask[:,included]
    prop=p[included]
    v7=sub.cut.to_numpy(dtype=bool)
    def values(code,stress):
        return sub[code+'net'].to_numpy(dtype=float)-(sub[code+'cross'].to_numpy()+2 if stress else 0)
    def tests(lag=False,stress=False):
        h=values('HL' if lag else 'H',stress)
        f=values('FL' if lag else 'F',stress)
        return {'V4':h[None,:],'V7':np.where(v7,f,h)[None,:],'FIJA':f[None,:],'AZAR':np.where(m,f,h)}
    base=tests()
    b=base['V4'][0]
    w=b>0;loss=b<0
    assert (w|loss).all()
    z=base['AZAR']
    check=[len(b),b.sum(),b.min(),base['V7'].sum(),base['V7'].min(),base['FIJA'].sum(),base['FIJA'].min(),z.sum(),z.min(1).sum(),(z[:,loss]-b[loss]).sum(),(z[:,w]<=0).sum()]
    assert ','.join(str(int(i)) for i in check)==rt['P7'+('all' if label=='todos' else 'ex')]
    for scen,lag,cost in [('base',False,False),('x2',False,True),('retraso',True,False),('x2_retraso',True,True)]:
        data=tests(lag,cost)
        e7=data['V7'][0]
        mean_random=data['V4'][0]+prop*(data['FIJA'][0]-data['V4'][0])
        for k,rr in data.items():
            totals=rr.sum(1)
            risks.append(dict(universo=label,escenario=scen,modo=k,neto=totals.mean(),peor=rr.min(1).mean(),vs_V4=totals.mean()-data['V4'].sum(),vs_V7=totals.mean()-e7.sum(),azar_iguala_V7=(totals>=e7.sum()).mean() if k=='AZAR' else None))
            if k=='V7':continue
            control=mean_random if k=='AZAR' else rr[0]
            per=pd.Series(e7-control,index=sub.mes).groupby(level=0).sum().reindex(months,fill_value=0)
            sample=per.to_numpy()[idx].sum(axis=1)
            boots.append(dict(universo=label,escenario=scen,contra=k,delta=per.sum(),inf=np.percentile(sample,2.5),sup=np.percentile(sample,97.5),positivo=(sample>0).mean(),meses_gana=sum(per>0),meses_pierde=sum(per<0),meses_sin_cambio=sum(per==0)))
    for k,rr in base.items():
        diff=rr-b
        def tot(v):return v.sum(1).mean()
        change_l=diff[:,loss]
        change_w=diff[:,w]
        summary.append(dict(universo=label,modo=k,n=len(b),gana=tot(rr>0),pierde=tot(rr<0),neutras=tot(rr==0),neto=tot(rr),peor=rr.min(1).mean(),delta=tot(diff),perdedoras=loss.sum(),ahorro=tot(change_l),recuperadas=tot(rr[:,loss]>0),ganadoras=w.sum(),sacrificadas=tot(rr[:,w]<=0),a_cero=tot(rr[:,w]==0),cambio_ganadoras=tot(change_w),recortadas_positivas=tot((rr[:,w]>0)&(change_w<0)),mejoradas=tot(change_w>0)))
        losses.append(dict(universo=label,modo=k,ganancia_bruta_perdedoras=tot(np.maximum(change_l,0)),dano_perdedoras=tot(np.minimum(change_l,0)),ahorro_neto_perdedoras=tot(change_l),n_mejoradas=tot(change_l>0),n_empeoradas=tot(change_l<0),dano_ganadoras=tot(np.minimum(change_w,0)),beneficio_ganadoras=tot(np.maximum(change_w,0)),cambio_neto_ganadoras=tot(change_w),impacto_sacrificadas=tot(np.where(rr[:,w]<=0,change_w,0)),impacto_recortadas=tot(np.where(rr[:,w]>0,np.minimum(change_w,0),0))))
        for grup in ['A65','F27','G71']:
            g=(sub.grupo==grup).to_numpy()
            groups.append(dict(universo=label,modo=k,grupo=grup,n=g.sum(),neto=tot(rr[:,g]),vs_V4=tot(diff[:,g]),ganan=tot(rr[:,g]>0),pierden=tot(rr[:,g]<0),cero=tot(rr[:,g]==0),peor=rr[:,g].min(1).mean()))
    for metric,dist in [('neto',z.sum(1)),('peor',z.min(1)),('sacrificadas',(z[:,w]<=0).sum(1)),('ahorro',(z[:,loss]-b[loss]).sum(1))]:
        details.append(dict(universo=label,metrica=metric,media=dist.mean(),minimo=dist.min(),p025=np.percentile(dist,2.5),mediana=np.median(dist),p975=np.percentile(dist,97.5),maximo=dist.max()))
    print(label,'cortes',v7.sum(),'pendientes',sum(sub.status=='pending'),'cerradas',sum(sub.status=='closed'),'elegibles',sum(sub.status=='eligible'))
    print('peor',sub.nsmallest(1,'Vnet')[['dia','ticker','Vnet','Hnet','Vhm']].to_dict('records'))
    print('mas ahorra',sub.nlargest(1,'cambio')[['dia','ticker','Vnet','Hnet','Vhm']].to_dict('records'))
    print('mas cuesta',sub.nsmallest(1,'cambio')[['dia','ticker','Vnet','Hnet','Vhm']].to_dict('records'))
for d,k in [(summary,'resumen'),(boots,'intervalos'),(losses,'desglose'),(groups,'grupos'),(risks,'estres'),(details,'aleatorio')]:
    df=pd.DataFrame(d)
    save(df,k)
    if k in ['resumen','aleatorio']:print(df.round(2).to_string(index=False))
    elif k=='intervalos':print(df[df.escenario=='base'].round(3).to_string(index=False))
    elif k=='estres':print(df.pivot(index=['universo','escenario'],columns='modo',values='neto').round(2))
    else:print(df[df.modo=='V7'].round(3).to_string(index=False))
print('cortes por año')
print(a.groupby(['year',a.ticker=='NVDA'])[['Hnet','Vnet','Fnet','cut','cambio']].sum())
print('sacrificadas',a[(a.Hnet>0)&(a.Vnet<=0)][['dia','ticker','Hhm','Hnet','Vnet','move']].to_string())
print('calidad datos',a.nbar.min(),a.nbar.max(),a[elig].move.isna().sum(),a[a.status=='missing'].shape)
print('colas por señal',a.groupby(['status','cut'])[['Hnet','Vnet','Fnet','cambio']].sum())
print('cambios de número de salidas',sum(a.Hhm!=a.Vhm),sum(a.Hhm!=a.Fhm))
