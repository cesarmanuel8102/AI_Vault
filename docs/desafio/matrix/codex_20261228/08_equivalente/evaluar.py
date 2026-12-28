from auditoria import *
def oldrows():
    out={}
    for k in ['V3','V3B']:
        r=refs.loc[refs.V3 & (refs.VAL if k=='V3B' else True)].copy()
        r['medio']=r.mid
        r['i']=r.index
        r['n']=1
        r['inst']=r.instrumento.map({'D':'ATM','W':'SEM'})
        r['contrato']='+'+r.symbol
        out[k]=r
    for k in ['BASE','MEM']:
        r=controls.loc[k].copy().rename(columns={'contract':'contrato','fee':'comision'})
        r['i']=r.index
        r['n']=1
        out[k]=r
    out['CASH']=out['V3'].iloc[:0].copy()
    return out
def profile(k,t):
    v=t.neto.astype(float)
    assert t.dia.is_unique
    rec=dict(metodo=k,n=len(t),unidades=t.n.sum(),gana=int((v>0).sum()),neto=v.sum(),peor=v.min(),mejor=v.max(),sin_mejor=v.sum()-max(0.,v.max()),tension=t.tension.sum(),por_contrato=t.por_contrato.sum() if 'por_contrato' in t else t.tension.sum(),medio=t.medio.sum(),cruce=t.cruce.sum(),comision=t.comision.sum())
    assert same(rec['medio']-rec['cruce']-rec['comision'],rec['neto'])
    for yr in [2022,2023]:
        y=t[t.anio==yr]
        rec[str(yr)]=y.neto.sum()
        rec['x'+str(yr)]=y.tension.sum()
    if len(t):
        worst=t.loc[v.idxmin()]
        rec.update(fecha_peor=worst.dia,contrato_peor=worst.contrato,riesgo_maximo=t.riesgo.max())
    return rec
def labels(k):
    s=load(k+'.qc.json')['runtimeStatistics']
    out=[]
    for y in [2022,2023]:
        d,n,er,brier,multi=map(float,s['error'+str(y)].split())
        assert (d,n,multi)==((26,127,26) if y==2022 else (28,136,28))
        out.append(dict(metodo=k,anio=y,dias=int(d),n=int(n),mse=er/d,brier=brier/d))
    return out
def interval(mon):
    idx=np.random.default_rng(20261227).integers(0,24,(10000,24))
    rows=[]
    for a in TAGS:
        for b in ['V3B','MEM','CASH','BASE']+(['EQ','FAM'] if a=='MIX' else []):
            delta=(mon[a]-mon[b]).to_numpy()
            lo,hi=np.quantile(delta[idx].sum(1),[.025,.975])
            rows.append(dict(metodo=a,contra=b,delta=delta.sum(),inf=lo,sup=hi))
    return pd.DataFrame(rows)
def attribute(frames,ci):
    items=[]
    for _,z in ci.iterrows():
        x=frames[z.metodo].set_index('i');y=frames[z.contra].set_index('i')
        s=0.
        for j in sorted(set(x.index)|set(y.index)):
            cat='adicion' if j not in y.index else 'omision' if j not in x.index else 'sustitucion' if x.loc[j,'contrato']!=y.loc[j,'contrato'] else 'tamano' if x.loc[j,'n']!=y.loc[j,'n'] else 'igual'
            a=x.loc[j,'neto'] if j in x.index else 0.
            b=y.loc[j,'neto'] if j in y.index else 0.
            if cat=='igual':assert same(a,b)
            items.append(dict(metodo=z.metodo,contra=z.contra,i=j,dia=refs.loc[j,'dia'],ticker=refs.loc[j,'ticker'],tipo=cat,neto_nuevo=a,neto_anterior=b,delta=a-b))
            s+=a-b
        assert same(s,z.delta)
    t=pd.DataFrame(items)
    save(t,'cambios')
    save(t.groupby(['metodo','contra','tipo']).agg(n=('i','size'),delta=('delta','sum')).reset_index(),'atribucion')
def main():
    assert len({Path(k+'.py').read_text().replace("ARM='"+k+"'","ARM=''") for k in TAGS})==1
    frames=oldrows()
    dec={};plans={};runs=[];loss=[]
    for k in TAGS:
        frames[k],dec[k],plans[k],info=check(k)
        runs.append(info)
        loss.extend(labels(k))
    for k in ['FAM','MIX']:
        pd.testing.assert_frame_equal(plans[k].drop(columns='metodo'),plans['EQ'].drop(columns='metodo'))
    save(pd.DataFrame(runs),'corridas')
    save(pd.concat([dec[k].reset_index() for k in TAGS]),'decisiones')
    save(pd.concat([frames[k] for k in TAGS]),'operaciones')
    p=plans['EQ'].drop(columns=['metodo'])
    save(p,'equivalencia')
    save(p.groupby(['inst','motivo']).size().unstack(fill_value=0).reset_index(),'disponibilidad')
    old=pd.read_csv('referencia/dyn_errores.csv').drop(columns='varias')
    er=pd.concat([old,pd.DataFrame(loss)]).set_index(['metodo','anio'])
    save(er.reset_index(),'errores')
    assert np.allclose(er.loc['MEM'],er.loc['EQ']) and np.allclose(er.loc['FAM'],er.loc['MIX'])
    s=pd.DataFrame([profile(k,t) for k,t in frames.items()]).set_index('metodo')
    for k in ['V3B','BASE','MEM','CASH']:
        s['vs_'+k]=s.neto-s.loc[k,'neto']
    prev=pd.read_csv('referencia/dyn_economia.csv').set_index('metodo')
    for k in ['V3','V3B','BASE','MEM']:
        for c in ['n','neto','tension','peor','2022','2023','x2022','x2023']:
            assert same(s.loc[k,c],prev.loc[k,c])
    save(s.reset_index(),'economia')
    m=pd.DataFrame(index=pd.period_range('2022-01','2023-12',freq='M').astype(str))
    for k,t in frames.items():
        m[k]=t.groupby('mes').neto.sum().reindex(m.index,fill_value=0.).astype(float)
        assert same(m[k].sum(),s.loc[k,'neto'])
    save(m.rename_axis('mes').reset_index(),'mensual')
    ci=interval(m)
    save(ci,'intervalos')
    attribute(frames,ci)
    pred=bool((er.loc['FAM'][['mse','brier']]<er.loc['MEM'][['mse','brier']]).all().all())
    v={'mejora_prediccion':pred}
    cols=['2022','2023','x2022','x2023']
    for k in TAGS:
        v[k]=bool(s.loc[k,'n']>=12 and s.loc[k,'sin_mejor']>0 and (s.loc[k,cols].astype(float)>s.loc[['V3','V3B','CASH'],cols].max()).all())
    for k,b in [('FAM','MEM'),('MIX','EQ')]:
        v['aprende_'+k]=bool(pred and ci[(ci.metodo==k)&(ci.contra==b)].iloc[0].inf>0)
    (D/'veredicto.json').write_text(json.dumps(v,indent=2))
    print(s[['n','gana','neto','peor','vs_V3B','vs_MEM','tension','por_contrato','sin_mejor','2022','2023']].round(3).to_string())
    print(er.to_string());print(v)
if __name__=='__main__':main()
