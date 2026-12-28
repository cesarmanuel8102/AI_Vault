from auditar import *
def profile(tag,t):
    v=t.neto.astype(float)
    vals=dict(metodo=tag,n=len(t),gana=sum(v>0),neto=v.sum(),peor=v.min(),mejor=v.max(),tension=t.tension.sum(),sin_mejor=v.sum()-max(0,v.max()),vsV3=v.sum()+12,vsV3B=v.sum()-71)
    for y in [2022,2023]:
        sub=t[t.anio==y]
        vals[str(y)]=sub.neto.sum();vals['x'+str(y)]=sub.tension.sum()
    vals['peor_dia']=t.loc[v.idxmin(),'dia'] if len(t) else ''
    vals['peor_ticker']=t.loc[v.idxmin(),'ticker'] if len(t) else ''
    vals['medio']=t.medio.sum()
    vals['cruce']=t.cruce.sum()
    vals['fee']=t.fee.sum()
    return vals
def paired(mon):
    out=[]
    ind=np.random.default_rng(20261227).integers(0,24,(10000,24))
    for a in ['BASE','MEM']:
        for b in ['BASE','V3','V3B','CASH','E']:
            if a==b:continue
            diff=mon[a]-mon[b]
            lo,hi=np.quantile(diff.to_numpy()[ind].sum(1),[.025,.975])
            out.append(dict(metodo=a,contra=b,delta=diff.sum(),li=lo,ls=hi))
    return pd.DataFrame(out)
def cash_or_equal(t,z):
    assert t.index.is_unique
    for i,r in t.iterrows():
        assert i in z.index and np.isclose(r.neto,z.loc[i,'neto']) and r.contract==z.loc[i,'contract']
        assert np.isclose(r.tension,z.loc[i,'tension']) and r.minutos==z.loc[i,'minutos']
def main():
    assert len({Path(k+'.py').read_text().replace("ARM='"+k+"'","ARM=''") for k in ARMS})==1
    data={};dec={};runtime={};receipts=[]
    for tag in ARMS:
        t,d,rt=verify(tag)
        data[tag]=t;dec[tag]=d;runtime[tag]=rt
        m=read(tag+'.id.json')
        receipts.append(dict(brazo=tag,**m,ordenes=len(read(tag+'.orders.json')),estado=read(tag+'.qc.json')['status'],residuo=rt['Remaining']))
    save(pd.DataFrame(receipts),'corridas')
    alts=ARMS[2:]
    p=dec['BASE'];q=dec['MEM']
    pd.testing.assert_frame_equal(p[alts],q[alts])
    assert runtime['MEM']['train0']==runtime['BASE']['train0']
    matches=[];changes=[];training=[];stats=[]
    for k in ['BASE','MEM']:
        rt=runtime[k]
        for yr in (2022,2023):
            nd,nn,mse,br,multiple=map(float,rt['error'+str(yr)].split())
            freq=dec[k][alts][refs.anio==yr].notna().sum(axis=1)
            assert nd==sum(freq>0) and nn==freq.sum() and multiple==sum(freq>1)
            stats.append(dict(metodo=k,anio=yr,dias=int(nd),n=int(nn),varias=int(multiple),mse=mse/nd,brier=br/nd))
        assert int(rt['updateChosen'])==len(data[k])
        assert int(rt['updateOther'])==(int(q[alts].notna().sum().sum())-len(data[k]) if k=='MEM' else 0)
        for i,period in enumerate(pd.period_range('2022Q1','2023Q4',freq='Q')):
            sel=(pd.to_datetime(refs.dia).dt.to_period('Q')<period)
            extra=dec[k].loc[sel,alts].notna().sum().sum() if k=='MEM' else (dec[k].loc[sel].actual!='CASH').sum()
            assert int(rt['train'+str(i)])==int(rt['train0'])+extra
            training.append(dict(metodo=k,trimestre=str(period),semilla=int(rt['train0']),nuevas=int(extra),total=int(rt['train'+str(i)])))
        for g in alts:
            sub=data[k][data[k].inst==g]
            cash_or_equal(sub,data[g])
            valid=dec[k][g].dropna()
            assert set(valid.index)<=set(data[g].index)
            duplicates=data[g].loc[~data[g].index.isin(valid.index)]
            if len(duplicates):
                assert g=='ITM' and len(duplicates)==int(rt['duplicate'])
                cash_or_equal(duplicates,data['ATM'])
            assert np.allclose(valid,data[g].loc[valid.index,'neto'])
            matches.append(dict(metodo=k,alternativa=g,nativos=len(data[g]),verificados=len(valid),elegidas=len(sub),rechazadas=len(valid)-len(sub),diferencia=round(valid.sum()-data[g].loc[valid.index,'neto'].sum(),6)))
    for i in p.index:
        assert (p.loc[i,'actual']==q.loc[i,'actual']) or refs.loc[i,'dia']>='2022-04-01'
        a=data['BASE'].loc[i,'neto'] if i in data['BASE'].index else 0.
        b=data['MEM'].loc[i,'neto'] if i in data['MEM'].index else 0.
        changes.append(dict(i=i,dia=refs.loc[i,'dia'],ticker=refs.loc[i,'ticker'],E=refs.loc[i,'E'],v3=refs.loc[i,'V3'],v3b=refs.loc[i,'V3B'],base=p.loc[i,'actual'],mem=q.loc[i,'actual'],previsto_base=p.loc[i,'pick'],previsto_mem=q.loc[i,'pick'],neto_base=a,neto_mem=b,delta=b-a,alternativas=int(q.loc[i,alts].notna().sum())))
    changes=pd.DataFrame(changes)
    save(changes,'sesiones')
    save(pd.DataFrame(matches),'conciliacion')
    save(pd.DataFrame(training),'entrenamiento')
    st=pd.DataFrame(stats)
    save(st,'errores')
    save(pd.concat([data[k].assign(arm=k).reset_index() for k in ARMS]),'operaciones')
    for flag,mask in [('V3',refs.V3),('V3B',refs.V3B),('E',refs.E),('CASH',~refs.E&refs.E)]:
        r=refs.loc[mask].copy()
        r['fee']=r.comision
        data[flag]=r
        if flag!='CASH':
            for i,z in r.iterrows():
                key='ATM' if z.instrumento=='D' else 'SEM'
                f=data[key].loc[i]
                assert f.contract=='+'+z.symbol and np.isclose(f.neto,z.neto) and np.isclose(f.tension,z.tension) and f.minutos==z.minutos,(key,i)
    for k in ['BASE','MEM']:
        for flag in ['V3','V3B']:
            data[k+'_'+flag]=data[k][data[k].index.isin(data[flag].index)]
        data[k+'_sin_corto']=data[k][(data[k].inst!='SUB')|(data[k].lado>0)]
    mon=pd.DataFrame(index=pd.period_range('2022-01','2023-12',freq='M').astype(str))
    sums=[]
    for k,v in data.items():
        sums.append(profile(k,v))
        mon[k]=v.groupby('mes').neto.sum().reindex(mon.index,fill_value=0.)
    s=pd.DataFrame(sums).set_index('metodo')
    save(s.reset_index(),'economia')
    save(mon.rename_axis('mes').reset_index(),'mensual')
    interval=paired(mon);save(interval,'intervalos')
    breakdown=[]
    for k in ['BASE','MEM']:
        for typ,x in data[k].groupby('inst'):breakdown.append(dict(instrumento=typ,**profile(k,x)))
    save(pd.DataFrame(breakdown,columns=['instrumento']+list(sums[0])),'por_instrumento')
    cols=['2022','2023','x2022','x2023']
    verdict={}
    for k in ['BASE','MEM']:
        verdict[k]=bool(s.loc[k,'n']>=12 and s.loc[k,'sin_mejor']>0 and (s.loc[k,cols].astype(float)>s.loc[['V3','V3B','CASH'],cols].max()).all())
    pred=st.set_index(['metodo','anio'])[['mse','brier']]
    verdict['mejora_errores']=bool((pred.loc['MEM']<pred.loc['BASE']).all().all())
    verdict['aprendizaje']=bool(verdict['mejora_errores'] and interval.query('contra=="BASE"').iloc[0].li>0)
    verdict['cambios']=int((changes.base!=changes.mem).sum())
    verdict['alternativas_verificadas']=int(q[alts].notna().sum().sum())
    (root/'veredicto.json').write_text(json.dumps(verdict,indent=2))
    print(s[['n','gana','neto','peor','tension','vsV3','vsV3B','medio','cruce','fee']].round(3).to_string())
    print(st.to_string(index=False));print(interval.to_string(index=False));print(verdict)
if __name__=='__main__':main()


