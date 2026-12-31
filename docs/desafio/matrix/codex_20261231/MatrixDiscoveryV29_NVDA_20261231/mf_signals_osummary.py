import numpy as np,json
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    assert len(qc.trial_.records16)==len(r.id)==len(r.rows27)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,qc.trial_.records16):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    cnt={}
    def emit(k,v):
        z=json.dumps(rnd(v),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z)
        cnt[k]=cnt.get(k,0)+1
    d,tr,meta=map(np.array,zip(*r.rows27))
    assert set(d//100)<=set(months)
    y,s,c,l=tr.transpose(2,0,1)
    assert c.max()<=1000 and ((c>0)==(l>0)).all()
    emit('Count27',dict(r.count,bad=r.bad,meta=meta.sum(0)))
    for g in (0,1):
        rows=[u for u in r.errors27 if u[0]==g]
        emit('Err27',[g,len(rows),*np.sum(rows,0)[1:]] if rows else [g,0,0,0,0])
    for key,v in sorted(r.support27.items()):emit('Support27',list(key)+list(v))
    emit('Open27',[len(r.open27),*np.sum(r.open27,0)] if r.open27 else [0]*4)
    pairs=[(i,i-bit) for bit in (4,8,1,2) for i in range(16) if i&bit]+[(15,k) for k in (0,16,17)]+[(2,18),(1,19)]
    deltas=np.array([s[:,i]-s[:,k] for i,k in pairs]).T
    agg=np.array([deltas[d//100==a].sum(0) for a in months])
    boot=np.random.default_rng(2701).multinomial(len(months),np.ones(len(months))/len(months),30000)
    band=np.quantile(abs((boot-1)@agg).max(1),.95)
    for i,k in pairs:
        g=s[:,i]-s[:,k];dif=y[:,i]-y[:,k]
        h=(c[:,i]>0)&(c[:,k]>0)
        if i-k in [4,8]:assert (c[:,i]==c[:,k]).all()
        if i-k==8:assert (l[:,i]<=l[:,k]).all()
        if i-k==2:assert (c[:,i]>=c[:,k]).all()
        if i-k==1:assert (c[:,i]<=c[:,k]).all()
        lost=(y[:,k]>0)&(y[:,i]<=0);saved=(y[:,k]<0)&(y[:,i]>=0)
        emit('Pair27',dict(i=i,k=k,base=dif.sum(),stress=g.sum(),lower=g.sum()-band,drop=g.sum()-max(g[d==z].sum() for z in set(d)),
            shared=h.sum(),common=dif[h].sum(),coverage=dif[~h].sum(),lost=lost.sum(),saved=saved.sum(),newWins=((y[:,k]<=0)&(y[:,i]>0)).sum(),
            gainsLost=y[lost,k].sum(),lossSaved=-y[saved,k].sum(),changed=(abs(dif)>.001).sum(),better=(dif>0).sum(),worse=(dif<0).sum(),
            protected=dif[dif>0].sum(),sacrificed=-dif[dif<0].sum(),earlier=(h&(l[:,i]<l[:,k])).sum()))
    for i in range(21):
        a=y[:,i];u=c[:,i]>0
        eq=10000+np.r_[0,a].cumsum()
        emit('Money27',dict(i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=min(0,a.min()),dd=100*max(1-eq/np.maximum.accumulate(eq)),
            late=(l[:,i]>60).sum(),cost=c[:,i].sum(),exits=((l[:,i]<60)&u).sum(),noBest=a.sum()-max(a[d==k].sum() for k in set(d))))
        qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
    qc.set_runtime_statistic('Counts27',json.dumps(cnt,separators=(',',':')))
    qc.set_runtime_statistic('nObs',str(len(d)))
