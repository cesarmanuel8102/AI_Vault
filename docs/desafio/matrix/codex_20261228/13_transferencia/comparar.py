from cuentas import *
from itertools import combinations
tags=['EV','ESC','COL','EXT']
alltags=['CASH','AMP']+tags
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
rng=np.random.default_rng(20261228)
draws=rng.integers(0,36,(10000,36))
def interval(v):
    return np.quantile(v,[.025,.975])
def sum_month(s):
    return s.groupby('mes').neto.sum().reindex(months,fill_value=0.).to_numpy()
def financial(tag,t):
    add=t.loc[t.nueva]
    c=add.groupby('ticker').neto.sum()
    path=np.r_[0.,t.neto.cumsum()]
    stress=t.estres.sum()
    lo,hi=interval(sum_month(add)[draws].sum(1))
    lo2,hi2=interval(sum_month(t)[draws].sum(1))
    y=add.groupby('anio').neto.sum()
    y.index=y.index.astype(int)
    inc=add.neto.sum()
    assert sum(y.get(yr,0) for yr in (2024,2025,2026))==inc
    return dict(brazo=tag,n=len(t),altas=len(add),neto=t.neto.sum(),incremento=t.neto.sum()-470,
         saldo=10000+t.neto.sum(),peor=t.neto.min(),peor_alta=add.neto.min(),mejor_alta=add.neto.max(),
         estres=stress,peor_estres=t.estres.min(),extra_estres=add.estres.sum(),aciertos_altas=(add.neto>0).sum(),
         extra_medio=add.medio.sum(),cruce_altas=add.cruce.sum(),comision_altas=2*len(add),dd_usd=(path-np.maximum.accumulate(path)).min(),
         sin_mejor=inc-add.neto.max(),mejor_ticker=c.idxmax() if len(c) else '',sin_ticker=inc-c.max(),
         extra_2024=y.get(2024,0),extra_2025=y.get(2025,0),extra_2026=y.get(2026,0),
         inf_amp=lo if tag!='CASH' else -470,sup_amp=hi if tag!='CASH' else -470,inf_cash=lo2,sup_cash=hi2)
def concord(s,score):
    out=[]
    for i,t in s.groupby('i'):
        v=t[[score,'neto']].to_numpy()
        a=[]
        for (p,u),(q,w) in combinations(v,2):
            if u!=w:a.append(0.5+np.sign((u-w)*(p-q))*0.5)
        if a:out.append((t.mes.iloc[0],np.mean(a)))
    return pd.DataFrame(out,columns=['mes','valor'])
def diagnostics(d,k,score,part):
    y=d.neto
    v=d[score]
    c=concord(d,score)
    g=dict(metodo=k,segmento=part,n=len(d),dias=d.i.nunique(),simbolos=d.ticker.nunique(),media=y.mean(),
      mae=(v-y).abs().mean(),signo=((v>0)==(y>0)).mean(),positivos=(v>0).sum(),ganadoras=(y>0).sum(),
      orden=c.valor.mean(),dias_orden=len(c))
    if k not in ('AMP','CERO'):
        p=d[k+'_p']
        t=d[k+'_pt']
        f=d[k+'_pt0']
        hit=d.cola==1
        flag=t>f
        g.update(brier=((p-(y>0).astype(float))**2).mean(),brier_previo=((d[k+'_p0']-(y>0).astype(float))**2).mean(),
            brier_cola=((t-d.cola)**2).mean(),brier_cola_previo=((f-d.cola)**2).mean(),
            alertas=flag.sum(),colas=hit.sum(),captura=flag[hit].mean(),precision=hit[flag].mean(),base_cola=hit.mean())
    return g
def band(d,m,v,meas):
    a=pd.DataFrame(dict(mes=m,valor=v))
    b=a.groupby('mes').valor.agg(['sum','count']).reindex(months,fill_value=0).to_numpy()
    total=b[draws].sum(1)
    rate=total[:,0]/np.maximum(1,total[:,1])
    lo,hi=interval(rate[total[:,1]>0])
    return dict(metodo=d,metrica=meas,ventaja=np.mean(v),inferior=lo,superior=hi)
def summary():
    ops={'AMP':bench,'CASH':bench.iloc[:0]}
    runs=[]
    table=reps[reps.admisible].copy()
    keys=['i','ticker','tipo']
    models={'AMP':'pred','CERO':'zero'}
    nms=['estimado','p','pt','p0','pt0','nfit']
    for tag in tags:
        df=decode(tag)
        ops[tag],sm=verify(tag,df)
        compare(bench,ops[tag])
        runs.append(sm)
        v=df[keys+nms].rename(columns={f:tag+'_'+f for f in nms})
        table=table.merge(v,on=keys,validate='one_to_one')
        models[tag]=tag+'_estimado'
        if tag=='ESC':
            tails=df[df.admisible][keys+['cola']]
            table=table.merge(tails,on=keys,validate='one_to_one')
        if tag in ('COL','EXT'):
            assert df[df.admisible][keys+['cola']].equals(tails)
        if tag=='EXT':
            v=df[keys+['transfer_'+f for f in nms]].rename(columns={'transfer_'+f:'CLASE_'+f for f in nms})
            table=table.merge(v,on=keys,validate='one_to_one')
            models['CLASE']='CLASE_estimado'
    assert len(table)==582 and table.cola.notna().all()
    for f in nms:assert table['ESC_'+f].equals(table['COL_'+f])
    save(pd.DataFrame(runs),'corridas')
    book=pd.concat([ops[t] for t in alltags],ignore_index=True)
    save(book,'cartera')
    save(pd.DataFrame([financial(t,ops[t]) for t in alltags]),'economia')
    a=book[book.nueva]
    for f in ['ticker','grupo','tipo','anio','mes']:
        save(a.groupby(['brazo',f]).neto.agg(['size','sum','min','max']).reset_index(),'por_'+f)
    save(table,'comparables')
    table['zero']=0.
    common=table[table[['EV_estimado','ESC_estimado','EXT_estimado']].notna().all(axis=1)]
    bands=[];perf=[]
    for label,sub in [('comun',common),('todo',table),('transferencia',table[table.CLASE_estimado.notna()])]:
        for k,s in models.items():
            if (k=='CLASE' and label!='transferencia') or (label=='transferencia' and k not in ('CLASE','AMP','CERO','EXT')):continue
            d=sub[sub[s].notna()]
            perf.append(diagnostics(d,k,s,label))
            for f in ['grupo','anio','tipo']:
                for z,g in d.groupby(f):
                    perf.append(diagnostics(g,k,s,label+'_'+str(z)))
            if label=='comun':
                y=d.neto
                bands.append(band(k,d.mes,(d.pred-y).abs()-(d[s]-y).abs(),'reduccion_mae'))
                bands.append(band(k,d.mes,((d[s]>0)==(y>0)).astype(int)-((d.pred>0)==(y>0)).astype(int),'mejora_signo'))
                c=concord(d,s)
                bands.append(band(k,c.mes,c.valor-concord(d,'pred').valor,'mejora_orden'))
    save(pd.DataFrame(bands),'intervalos')
    save(pd.DataFrame(perf),'diagnostico')
    print(pd.read_csv(D/'economia.csv')[['brazo','n','neto','peor','estres','inf_amp','sup_amp']].to_string(index=False))
    print(pd.DataFrame(perf).query("segmento=='comun'")[['metodo','n','mae','signo','orden']].to_string(index=False))
if __name__=='__main__':summary()
