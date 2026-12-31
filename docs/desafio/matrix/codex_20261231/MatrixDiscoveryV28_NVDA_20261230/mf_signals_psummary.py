import numpy as np,json
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    assert len(qc.trial_.records16)==len(r.id)==len(r.rows28)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,qc.trial_.records16):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    cnt={}
    def emit(k,v):
        z=json.dumps(rnd(v),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z)
        cnt[k]=cnt.get(k,0)+1
    d,tr=map(np.array,zip(*r.rows28))
    assert set(d//100)<=set(months)
    y,s,c,l=tr.transpose(2,0,1)
    assert c.max()<=1000 and ((c>0)==(l>0)).all()
    emit('Count28',dict(r.count,bad=r.bad))
    assert np.all(c[:,:16]==c[:,16,None]) and np.all(c[:,19:]==c[:,16,None])
    for g in (0,1):
        data=[v for v in r.scores28 if v[0]==g]
        for i in range(16):
            emit('Err28',dict(g=g,i=i,windows=len(data),states=sum(v[1] for v in data),available=sum(v[3][i] for v in data),local=sum(v[4][i] for v in data),
                n=sum(int(v[2]>0) for v in data),common=sum(v[2] for v in data),error=sum(v[5][i] for v in data)))
    for i,row in enumerate(r.paired28):emit('Matched28',[i,*row])
    pairs=[(i,i-bit) for bit in (1,8,2,4) for i in range(16) if i&bit]+[(15,k) for k in (0,16,17)]+[(i,16) for i in (0,1,2,4,8)]+[(i,19+i) for i in range(16)]
    deltas=np.array([s[:,i]-s[:,k] for i,k in pairs]).T
    agg=np.array([deltas[d//100==a].sum(0) for a in months])
    boot=np.random.default_rng(2801).multinomial(len(months),np.ones(len(months))/len(months),30000)
    band=np.quantile(abs((boot-1)@agg).max(1),.95)
    for i,k in pairs:
        g=s[:,i]-s[:,k];dif=y[:,i]-y[:,k]
        h=(c[:,i]>0)&(c[:,k]>0)
        lost=(y[:,k]>0)&(y[:,i]<=0);saved=(y[:,k]<0)&(y[:,i]>=0)
        emit('Pair28',dict(i=i,k=k,base=dif.sum(),stress=g.sum(),lower=g.sum()-band,drop=g.sum()-max(g[d==z].sum() for z in set(d)),
            shared=h.sum(),common=dif[h].sum(),coverage=dif[~h].sum(),lost=lost.sum(),saved=saved.sum(),newWins=((y[:,k]<=0)&(y[:,i]>0)).sum(),
            gainsLost=y[lost,k].sum(),lossSaved=-y[saved,k].sum(),changed=(abs(dif)>.001).sum(),better=(dif>0).sum(),worse=(dif<0).sum(),
            protected=dif[dif>0].sum(),sacrificed=-dif[dif<0].sum(),earlier=(h&(l[:,i]<l[:,k])).sum()))
    for i in range(35):
        a=y[:,i];u=c[:,i]>0
        eq=10000+np.r_[0,a].cumsum()
        emit('Money28',dict(i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=min(0,a.min()),dd=100*max(1-eq/np.maximum.accumulate(eq)),
            late=(l[:,i]>60).sum(),cost=c[:,i].sum(),exits=((l[:,i]<60)&u).sum(),noBest=a.sum()-max(a[d==k].sum() for k in set(d))))
        if i<=17:qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
    qc.set_runtime_statistic('Counts28',json.dumps(cnt,separators=(',',':')))
    qc.set_runtime_statistic('nObs',str(len(d)))
