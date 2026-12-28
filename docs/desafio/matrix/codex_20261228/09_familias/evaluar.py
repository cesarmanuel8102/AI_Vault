from auditar import *
def summary(t):
    v=t.neto
    assert t.dia.is_unique
    row=dict(n=len(t),gana=int((v>0).sum()),neto=v.sum(),peor=v.min(),mejor=v.max(),sin_mejor=v.sum()-max(0.,v.max()),tension=t.tension.sum(),medio=t.medio.sum(),cruce=t.cruce.sum(),comisiones=t.fee.sum())
    assert same(row['neto'],row['medio']-row['cruce']-row['comisiones'])
    if len(t):
        w=t.loc[v.idxmin()]
        row.update(dia_peor=w.dia,contrato_peor=w.contrato)
    return row
def contrasts(A,B,d):
    x=d[A].set_index('dia');y=d[B].set_index('dia')
    rows=[]
    for j in sorted(set(x.index)|set(y.index)):
        added=j not in y.index
        deleted=j not in x.index
        status='nueva' if added else 'omitida' if deleted else 'igual' if x.loc[j,'contrato']==y.loc[j,'contrato'] else 'sustitucion'
        a=x.loc[j,'neto'] if not deleted else 0.
        b=y.loc[j,'neto'] if not added else 0.
        if status=='igual':assert same(a,b)
        rows.append(dict(arm=A,contra=B,dia=j,tipo=status,nuevo=a,anterior=b,delta=a-b))
    res=pd.DataFrame(rows,columns='arm contra dia tipo nuevo anterior delta'.split())
    assert same(res.delta.sum(),x.neto.sum()-y.neto.sum())
    return res
def paired(x,y):
    a=(x-y).to_numpy()
    assert a.shape==(36,)
    ix=np.random.default_rng(20261227).integers(0,36,(10000,36))
    return np.quantile(a[ix].sum(axis=1),[.025,.975])
def main():
    from comprobar_panel import validate
    validate()
    panel=pd.read_csv('panel.csv')
    assert panel.dia.is_unique and panel.dia.is_monotonic_increasing
    rec=[];d={};tr={};r={};errors=[]
    for k in ARMS:
        d[k],tr[k],metadata=audit(k,panel)
        rec.append(metadata)
        r[k]=js(k+'.qc.json')['runtimeStatistics']
        for g in ['P','S']:
            for y in (2024,2025,2026):
                code='brier'+g+str(y)
                if code not in r[k]:continue
                n,h,a,b,rr=map(float,r[k][code].split())
                errors.append(dict(arm=k,grupo=g,anio=y,n=int(n),h3=int(h),brier=a/n,frecuencia_previa=b/n,mejora_pct=100*(1-a/b) if b else np.nan,mse=rr/n))
    assert len({a['sesiones'] for a in rec})==1
    assert len(set(a['backtestId'] for a in rec))==4
    cols=['dia','ticker','estado','n','mov','sombra']
    for k in ['ZERO','SCAN']:
        t=tr[k];primary=t[t.grupo=='P']
        pd.testing.assert_frame_equal(primary[cols],tr['FAM'][cols])
        assert all(r[k][key]==r['FAM'][key] for key in set(r[k])&set(r['FAM']) if key.startswith('train'))
        assert all(r[k][c]==r['FAM'][c] for c in ('countRows','countLabels'))
        assert all(r[k]['brierP'+str(y)]==r['FAM']['brierP'+str(y)] for y in (2024,2025,2026) if 'brierP'+str(y) in r['FAM'] and 'brierP'+str(y) in r[k])
    pd.testing.assert_frame_equal(tr['ZERO'].drop(columns='arm'),tr['SCAN'].query('grupo=="P"').drop(columns='arm'))
    pd.testing.assert_frame_equal(d['ZERO'].drop(columns=['arm','ids']).reset_index(drop=True),d['SCAN'].query('grupo=="P"').drop(columns=['arm','ids']).reset_index(drop=True))
    save(pd.DataFrame(rec),'corridas')
    save(pd.DataFrame(errors),'prediccion')
    save(pd.concat([tr[k].reset_index() for k in ARMS[1:]]),'decisiones')
    save(pd.concat(list(d.values())),'operaciones')
    history=pd.read_csv('ref/anteriores.csv')
    z=panel[panel.dia>='2024'].copy()
    z['misma_fecha']=z.dia.isin(history.dia)
    z['mismo_activo']=[(day,k) in set(zip(history.dia,history.ticker.replace({'META':'FB'}))) for day,k in zip(z.dia,z.ticker)]
    z['posterior']=z.dia>'2026-12-18'
    z['estado']=tr['SCAN'].estado
    for k in ARMS:z[k]=z.dia.isin(d[k].dia)
    save(z,'solapamiento')
    d['CASH']=d['VB'].iloc[:0].copy()
    m=pd.DataFrame(index=pd.period_range('2024-01','2026-12',freq='M').astype(str))
    sums=[];an=[];detail=[];end=[]
    for k,t in d.items():
        m[k]=t.groupby('mes').neto.sum().reindex(m.index,fill_value=0.)
        assert same(m[k].sum(),t.neto.sum())
        s=summary(t)
        s['vsVB']=s['neto']-d['VB'].neto.sum()
        s['delta_n']=s['n']-len(d['VB'])
        sums.append(dict(arm=k,**s))
        for year in ('2024','2025','2026'):an.append(dict(arm=k,anio=year,**summary(t[t.anio==year])))
        for (g,inst),tt in t.groupby(['grupo','inst']):detail.append(dict(arm=k,grupo=g,inst=inst,**summary(tt)))
        end.append(dict(arm=k,**summary(t[t.dia>'2026-12-18'])))
    save(m.rename_axis('mes').reset_index(),'mensual')
    s=pd.DataFrame(sums)
    ann=pd.DataFrame(an)
    save(s,'economia');save(ann,'anual');save(pd.DataFrame(detail),'instrumentos');save(pd.DataFrame(end),'posterior')
    pairs=[];items=[]
    for i,k in enumerate(ARMS[1:]):
        for b in list(dict.fromkeys(['VB',ARMS[i],'CASH','FAM'])):
            if k==b:continue
            diff=contrasts(k,b,d)
            items.append(diff)
            lo,hi=paired(m[k],m[b])
            row=dict(arm=k,contra=b,delta_n=len(d[k])-len(d[b]),delta=diff.delta.sum(),inf=lo,sup=hi)
            for cat in ['nueva','omitida','igual','sustitucion']:
                a=diff[diff.tipo==cat]
                row[cat]=len(a);row['delta_'+cat]=a.delta.sum()
            pairs.append(row)
    p=pd.DataFrame(pairs)
    save(p,'comparacion');save(pd.concat(items),'cambios')
    v={}
    for k in ARMS[1:]:
        row=s[s.arm==k].iloc[0]
        c=['neto','tension']
        v[k]=bool(row.n>=12 and row.sin_mejor>0 and (ann[ann.arm==k].set_index('anio')[c]>ann[ann.arm.isin(['VB','CASH'])].groupby('anio')[c].max()).all().all() and (p[(p.arm==k)&p.contra.isin(['VB','CASH'])]['inf']>0).all())
    (dst/'veredicto.json').write_text(json.dumps(v,indent=2))
    print(s.to_string(index=False));print(p.to_string(index=False));print(v)
if __name__=='__main__':main()



