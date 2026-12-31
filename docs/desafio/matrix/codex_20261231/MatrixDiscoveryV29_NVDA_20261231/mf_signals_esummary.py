import numpy as np,json
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    assert len(qc.trial_.records16)==len(r.id)==len(r.rows29)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,qc.trial_.records16):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    cnt={}
    def emit(k,v):
        z=json.dumps(rnd(v),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z)
        cnt[k]=cnt.get(k,0)+1
    d,tr,stats,eligible=map(np.array,zip(*r.rows29))
    assert set(d//100)<=set(months)
    y,s,c,l=tr.transpose(2,0,1)
    assert c.max()<=1000 and ((c>0)==(l>0)).all()
    emit('Count29',dict(r.count,bad=r.bad))
    assert ((c[:,:16]==0)|(c[:,:16]==c[:,16,None])).all()
    assert ((c[:,24:]==0)|(c[:,24:]==c[:,17,None])).all()
    audit=np.asarray(r.audit29)
    emit('Interest29',dict(r.oi29,dummy=0))
    for ty,j,g in np.unique(audit[:,:3],axis=0):
        a=audit[(audit[:,:3]==[ty,j,g]).all(1)]
        emit('Audit29',[ty,j,g,len(a),*a[:,3:].sum(0)])
    common=(eligible>0)&(stats[:,:16,1].sum(1)==16)
    for i in list(range(16))+[18,19,20]:
        ready=(eligible>0)&(stats[:,i,0]>0);full=(eligible>0)&(stats[:,i,1]>0)
        emit('Skill29',dict(i=i,eligible=eligible.sum(),ready=ready.sum(),full=full.sum(),common=common.sum(),error=stats[common,i,3].sum() if i<16 else None,
            blocked=stats[eligible>0,i,4].sum(),rawError=stats[full,i,3].sum(),rawBase=stats[full,0,3].sum(),
            rawDelta=(y[full,i]-y[full,0]).sum(),rawStress=(s[full,i]-s[full,0]).sum()))
    pairs=[(i,i-bit) for bit in (2,8,1,4) for i in range(16) if i&bit]+[(15,k) for k in (0,16,17)]+[(i,24+i) for i in range(16)]+[(2,18),(19,4),(20,4),(20,19),(2,16),(8,16)]
    deltas=np.array([s[:,i]-s[:,k] for i,k in pairs]).T
    agg=np.array([deltas[d//100==a].sum(0) for a in months])
    boot=np.random.default_rng(2901).multinomial(len(months),np.ones(len(months))/len(months),30000)
    band=np.quantile(abs((boot-1)@agg).max(1),.95)
    for i,k in pairs:
        g=s[:,i]-s[:,k];dif=y[:,i]-y[:,k]
        h=(c[:,i]>0)&(c[:,k]>0)
        lost=(y[:,k]>0)&(y[:,i]<=0);saved=(y[:,k]<0)&(y[:,i]>=0)
        both=(eligible>0)&(stats[:,i,1]>0)&(stats[:,k,1]>0) if k in list(range(16))+[18,19,20] else np.zeros(len(d),bool)
        emit('Pair29',dict(i=i,k=k,both=both.sum(),fullbase=dif[both].sum(),fullstress=g[both].sum(),errA=stats[both,i,3].sum(),errB=stats[both,k,3].sum() if k<=20 else None,base=dif.sum(),stress=g.sum(),lower=g.sum()-band,drop=g.sum()-max(g[d==z].sum() for z in set(d)),
            shared=h.sum(),common=dif[h].sum(),coverage=dif[~h].sum(),lost=lost.sum(),saved=saved.sum(),newWins=((y[:,k]<=0)&(y[:,i]>0)).sum(),
            gainsLost=y[lost,k].sum(),lossSaved=-y[saved,k].sum(),changed=(abs(dif)>.001).sum(),better=(dif>0).sum(),worse=(dif<0).sum(),
            protected=dif[dif>0].sum(),sacrificed=-dif[dif<0].sum(),earlier=(h&(l[:,i]<l[:,k])).sum()))
    for i in list(range(22))+list(range(24,40)):
        a=y[:,i];u=c[:,i]>0
        eq=10000+np.r_[0,a].cumsum()
        emit('Money29',dict(i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=min(0,a.min()),dd=100*max(1-eq/np.maximum.accumulate(eq)),
            late=(l[:,i]>60).sum(),cost=c[:,i].sum(),exits=((l[:,i]<60)&u).sum(),noBest=a.sum()-max(a[d==k].sum() for k in set(d))))
        if i<=17:qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
    qc.set_runtime_statistic('Counts29',json.dumps(cnt,separators=(',',':')))
    qc.set_runtime_statistic('nObs',str(len(d)))
