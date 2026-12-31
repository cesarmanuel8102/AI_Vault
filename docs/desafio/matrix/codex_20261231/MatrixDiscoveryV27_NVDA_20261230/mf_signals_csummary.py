import numpy as np,json
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    refs=qc.trial_.records16
    assert len(refs)==len(r.id)==len(r.rows26)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,refs):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    cnt={}
    def emit(k,v):
        z=json.dumps(rnd(v),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z)
        cnt[k]=cnt.get(k,0)+1
    emit('Count26',dict(r.count,bad=r.bad))
    d,tr,meta=map(np.array,zip(*r.rows26))
    assert set(d//100)<=set(months)
    y,s,c,l=tr.transpose(2,0,1)
    assert c.max()<=1000 and ((c>0)==(l>0)).all()
    assert np.array_equal(c[:,:8],c[:,8:16])
    assert np.all(c[:,0]==c[:,18])
    assert not ((meta[:,:16,1]<6)&(meta[:,:16,2]>0)).any()
    pairs=[(i,i-bit) for bit in (1,2,4,8) for i in range(16) if i&bit]+[(15,k) for k in (0,16,17)]+[(8,18)]
    deltas=np.array([s[:,i]-s[:,k] for i,k in pairs]).T
    agg=np.array([deltas[d//100==a].sum(0) for a in months])
    boot=np.random.default_rng(2601).multinomial(len(months),np.ones(len(months))/len(months),30000)
    band=np.quantile(abs((boot-1)@agg).max(1),.95)
    for i,k in pairs:
        g=s[:,i]-s[:,k];dif=y[:,i]-y[:,k]
        h=(c[:,i]>0)&(c[:,k]>0)
        lost=(y[:,k]>0)&(y[:,i]<=0);saved=(y[:,k]<0)&(y[:,i]>=0)
        emit('Pair26',dict(i=i,k=k,base=dif.sum(),stress=g.sum(),lower=g.sum()-band,drop=g.sum()-max(g[d==z].sum() for z in set(d)),
            shared=h.sum(),common=dif[h].sum(),coverage=dif[~h].sum(),lost=lost.sum(),saved=saved.sum(),
            gainsLost=y[lost,k].sum(),lossSaved=-y[saved,k].sum(),changed=(abs(dif)>.001).sum(),premium=(c[h,k]-c[h,i]).sum()))
    for i in range(20):
        a=y[:,i];u=c[:,i]>0;z=meta[:,i]
        eq=10000+np.r_[0,a].cumsum()
        emit('Money26',dict(i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=min(0,a.min()),dd=100*max(1-eq/np.maximum.accumulate(eq)),
            late=(l[:,i]>60).sum(),cost=c[:,i].sum(),alt=z[:,0].sum(),early=((z[:,1]<6)&u).sum() if i<16 else None,veto=z[:,2].sum(),stop=z[:,3].sum(),
            exits=((l[:,i]<60)&u).sum(),delta=z[:,4].sum(),gamma=z[:,5].sum(),unpriced=z[:,6].sum(),
            noBest=a.sum()-max(a[d==k].sum() for k in set(d))))
        qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
    qc.set_runtime_statistic('Counts26',json.dumps(cnt,separators=(',',':')))
    qc.set_runtime_statistic('nObs',str(len(d)))

