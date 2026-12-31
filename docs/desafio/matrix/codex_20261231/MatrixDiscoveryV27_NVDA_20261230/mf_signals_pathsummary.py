import numpy as np,json
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    refs=qc.trial_.records16
    assert len(refs)==len(r.id)==len(r.accounts)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,refs):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    cnt={}
    def emit(k,v):
        z=json.dumps(rnd(v),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z)
        cnt[k]=cnt.get(k,0)+1
    rng=np.random.default_rng(2401)
    boot=rng.multinomial(len(months),np.ones(len(months))/len(months),30000)-1
    def width(d,x):
        m=np.array([x[d//100==a].sum(0) for a in months])
        return float(np.quantile(abs(boot@m).max(1),.95))
    d,row,orders=map(np.array,zip(*r.accounts))
    assert set(d//100)<=set(months)
    y,s,c,l=row.transpose(2,0,1)
    assert c.max()<=1000 and ((c>0)==(l>0)).all()
    band=width(d,s[:,9,None]-s[:,:9])
    for j in [0,1,2,4,5,6,7,8,10]:
        v=y[:,9]-y[:,j];h=(c[:,9]>0)&(c[:,j]>0)
        emit('Common24',[j,h.sum(),v[h].sum(),v[~h].sum(),v[y[:,j]>0].sum(),v[y[:,j]<=0].sum(),((y[:,j]>0)&(y[:,9]<=0)).sum(),((y[:,j]<=0)&(y[:,9]>0)).sum()])
    for i in range(11):
        a=y[:,i];u=c[:,i]>0
        eq=10000+np.r_[0,a].cumsum()
        dif=a-y[:,0];both=u&(c[:,0]>0)
        g=s[:,9]-s[:,i]
        emit('Money24',dict(i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=a.min(),dd=100*max(1-eq/np.maximum.accumulate(eq)),
             common=both.sum(),matched=dif[both].sum(),coverage=dif[~both].sum(),lower=g.sum()-band if i<9 else None,drop=g.sum()-max(g[d==k].sum() for k in set(d)),
             late=(l[:,i]>60).sum(),cost=c[:,i].sum(),orders=orders[:,i-6].sum() if i>=6 else None,
             noBest=a.sum()-max(a[d==k].sum() for k in set(d))))
        qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
    for adm in (0,1):
        dat=[a for a in r.all24 if a[1] or not adm]
        if not dat:continue
        day,ok,y,m,peak,end,loss,choice,mask,spec,known=map(np.array,zip(*dat))
        n=len(y)
        dif=loss-loss[:,17,None]
        sums=np.array([dif[day//100==m].sum(axis=0) for m in months])
        counts=np.array([(day//100==m).sum() for m in months])
        den=(boot+1)@counts
        idx=den>0
        sim=((boot[idx]+1)@sums)/den[idx,None]
        span=float(np.quantile(abs(sim-dif.mean(axis=0)).max(1),.95))
        emit('Band24',[adm,span,int(idx.sum()),n])
        for j in range(18):
            emit('Brier24',dict(adm=adm,j=j,n=n,brier=loss[:,j].mean(),accuracy=100*np.mean(choice[:,j]==y),selected=(mask==j).sum() if j<16 else None,
               improvement=(loss[:,j]-loss[:,17]).mean(),lower=(loss[:,j]-loss[:,17]).mean()-span if j<17 else None,specialists=spec.sum(),known=known.sum()))
        for k in range(5):
            h=y==k
            def med(x):return np.median(x[h]) if h.any() else None
            emit('Class24',[adm,k,h.sum(),med(m),med(peak),med(end),np.bincount(choice[h,17],minlength=5)])
    qc.set_runtime_statistic('Counts24',json.dumps(cnt))
    qc.set_runtime_statistic('Windows24',json.dumps(dict(r.count)))
    qc.set_runtime_statistic('Bad24',str([r.bad,r.missing]))
    qc.set_runtime_statistic('nObs',str(len(refs)))
