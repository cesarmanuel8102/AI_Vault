import numpy as np,json
from mf_signals_eval import rnd
from mf_signals_minute import ap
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
    rng=np.random.default_rng(2501)
    boot=rng.multinomial(len(months),np.ones(len(months))/len(months),30000)
    def sums(d,x):
        return np.array([x[d//100==a].sum(0) for a in months])
    def width(d,x,w):
        a=boot@sums(d,w);u=a>0
        t=(boot[u]@sums(d,x))/a[u,None]
        return np.quantile(abs(t-x.sum(0)/w.sum()).max(1),.95)
    assert len(r.records)+r.count.get('unresolvedBroad',0)==r.count['broad']
    emit('Windows25',dict(r.count,labels=len(r.audit),bad=r.bad,missing=r.missing))
    A=np.asarray(r.audit)
    for idx in [(4,),(0,4),(1,2,3,4)]:
        for key in np.unique(A[:,idx],axis=0):
            h=A[(A[:,idx]==key).all(1)]
            emit('Sel25',[list(key),len(h),h[:,5:].sum(0)])
    day,adm,trade,dec=map(np.array,zip(*r.records))
    assert set(day//100)<=set(months)
    assert np.allclose(trade[adm==1,:2],[v[[0,9]] for _,v,_ in r.accounts])
    for g in [1,0,2]:
        h=adm==g if g<2 else adm>=0
        if not h.any():continue
        d=day[h];y,s,c,l=trade[h].transpose(2,0,1)
        assert c.max()<=1000 and ((c>0)==(l>0)).all()
        delta=s[:,5,None]-s
        band=np.quantile(abs((boot-1)@sums(d,delta)).max(1),.95)
        for i in range(8):
            a=y[:,i];u=c[:,i]>0
            eq=10000+np.r_[0,a].cumsum()
            v=delta[:,i];z=y[:,5]-a
            emit('Money25',dict(g=g,i=i,n=u.sum(),wins=(a>0).sum(),net=a.sum(),stress=s[:,i].sum(),worst=min(0,a.min()),dd=100*max(1-eq/np.maximum.accumulate(eq)),
                lower=v.sum()-band,drop=v.sum()-max(v[d==k].sum() for k in set(d)),
                late=(l[:,i]>60).sum(),cost=c[:,i].sum(),orders=(dec[h,i-2]>=0).sum() if i>=2 else None,
                noBest=a.sum()-max(a[d==k].sum() for k in set(d)),common=z[u&(c[:,5]>0)].sum(),lost=((a>0)&(y[:,5]<=0)).sum(),added=((a<=0)&(y[:,5]>0)).sum()))
            if g==1:qc.set_runtime_statistic('P'+str(i),str(round(a.sum(),3)))
        for j in range(-1,6):
            k=dec[h,3]==j
            emit('Time25',[g,j,k.sum(),(c[k,5]>0).sum(),y[k,5].sum(),y[k,0].sum(),y[k,4].sum(),y[k,7].sum()])
    if r.weights:
        j,x=map(np.array,zip(*r.weights))
        for i in np.unique(j):emit('Coef25',[i,(j==i).sum(),x[j==i].mean(0),abs(x[j==i]).mean(0)])
    if r.scores:
        d,a,j,w,y,p,known=map(np.array,zip(*r.scores))
        for g in [1,0,2]:
            for m in range(-1,6):
                h=((a==g) if g<2 else a>=0)&((j==m) if m>=0 else j>=0)
                if not h.any():continue
                v=w[h] if m<0 else np.ones(h.sum())
                target=y[h]>0;pred=p[h];L=(pred-target[:,None])**2
                if m<0:
                    assert np.isclose(v.sum(),(h&(j==0)).sum())
                    band=width(d[h],(L-L[:,3,None])*v[:,None],v)
                for i in range(4):
                    s=pred[:,i];b=s>=.5
                    if m<0:
                        for k in range(5):
                            mask=np.minimum((s*5).astype(int),4)==k
                            if mask.any():emit('Cal25',[g,i,k,v[mask].sum(),v[mask]@s[mask],v[mask]@target[mask]])
                    emit('Skill25',dict(g=g,m=m,i=i,n=v.sum(),ticks=h.sum(),missing=(1-known[h]).sum(),events=v@target,mean=v@s/v.sum(),brier=v@L[:,i]/v.sum(),
                        lower=v@(L[:,i]-L[:,3])/v.sum()-band if m<0 else None,ap=ap(target,s,v),hit=v@(b==target)/v.sum(),tp=v@(b&target),fp=v@(b&~target)))
    qc.set_runtime_statistic('Counts25',json.dumps(cnt,separators=(',',':')))
    qc.set_runtime_statistic('nObs',str(len(r.records)))

