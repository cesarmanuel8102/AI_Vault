import numpy as np,json
from mf_signals_discover import LABELS
from mf_signals_eval import rnd
def finish(qc,r,months):
    r.endday(qc.bars_)
    refs=qc.trial_.records16
    assert len(refs)==len(r.id)==len(r.v23)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,refs):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    count={}
    def emit(k,row):
        z=json.dumps(rnd(row),allow_nan=False,separators=(',',':'))
        assert len(z)<950
        qc.log(k+' '+z);count[k]=count.get(k,0)+1
    dates,values,intent=map(np.array,zip(*r.v23))
    year=months[-1]//100
    rng=np.random.default_rng(20261230)
    for mode in (0,1):
        mask=dates//10000==year if mode else dates>0
        d=dates[mask];n,s,paid,lag=values[mask].transpose(2,0,1)
        ix=np.flatnonzero(mask)
        if not len(d):continue
        days=np.unique(d)
        mm=[m for m in months if not mode or m//100==year]
        flips=rng.integers(0,2,(10000,len(days)))
        gain=np.array([n[d==day,8].sum() for day in days])
        inv=np.array([np.array(r.null)[mask][d==day].sum() for day in days])
        sim=gain.sum()+flips@(inv-gain)
        emit('Null23',[mode,len(days),gain.sum(),np.mean(sim),*np.quantile(sim,[.025,.975]),(1+(sim>=gain.sum()-1e-6).sum())/10001])
        contrasts=s[:,6,None]-s[:,[0,1,2,3,4,5,7]]
        agg=np.array([contrasts[d//100==m].sum(0) for m in mm])
        boot=rng.multinomial(len(mm),np.ones(len(mm))/len(mm),30000)-1
        width=np.quantile(np.abs(boot@agg).max(1),.95)
        for j in range(10):
            y=n[:,j];stress=s[:,j];used=paid[:,j]>0
            eq=10000+np.r_[0,y].cumsum()
            dd=100*max(1-eq/np.maximum.accumulate(eq))
            diff=y-n[:,0];common=used&(paid[:,0]>0)
            both=stress-s[:,0];delta=s[:,6]-stress
            emit('Book23',dict(mode=mode,j=j,total=len(d),n=used.sum(),wins=(y>0).sum(),net=y.sum(),stress=stress.sum(),worst=min(y),dd=dd,
               regret=(n[:,8]-y).sum(),matched=diff[common].sum(),coverage=diff[~common].sum(),common=common.sum(),
               avoid=n[~used,0].sum(),maxcost=paid[:,j].max(),cost=paid[:,j].sum(),late=(lag[:,j]>60).sum(),
               orders=intent[mask,j-4].sum() if 4<=j<=7 else None,
               lower=delta.sum()-width,drop=delta.sum()-max(delta[d==k].sum() for k in days),
               tail=np.sort(diff)[:int(np.ceil(len(diff)*.05))].mean()))
            if not mode:qc.set_runtime_statistic('P'+str(j),str(round(y.sum(),3)))
        obs=[a for a in r.metrics if not mode or a[0]//10000==year]
        if obs:
            emit('Score23',[mode,len(obs),sum(a[2] for a in obs),sum(a[3] for a in obs),np.mean([a[1] for a in obs],axis=0)])
    qc.set_runtime_statistic('Counts23',json.dumps(count))
    qc.set_runtime_statistic('Windows23',json.dumps(dict(r.count)))
    qc.set_runtime_statistic('nObs',str(len(refs)))
