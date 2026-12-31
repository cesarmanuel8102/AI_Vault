import numpy as np,json
from mf_signals_joint import POL,MODE,TASK,D,F
def rnd(x):
    if isinstance(x,dict):return {k:rnd(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)):return [rnd(i) for i in x]
    return round(float(x),7) if x is not None else None
def finish(qc,r,months):
    r.endday(qc.bars_)
    refs=qc.trial_.records16
    assert len(refs)==len(r.id)==len(r.led)==r.count['admitted']
    for (d,t,ty,buy,sale),ref in zip(r.id,refs):
        assert [d,t,ty]==list(ref[:3]) and buy==ref[5]
        if sale:assert sale==ref[6][2]
    def emit(term,row):
        s=json.dumps(rnd(row),separators=(',',':'),allow_nan=False)
        if len(s)>920:raise ValueError(term+' too long '+str(len(s)))
        qc.log(term+' '+s)
        cnt[term]=cnt.get(term,0)+1
    cnt={}
    dates=np.array([z[0] for z in r.led]);reg=np.array([z[1] for z in r.led])
    assert set(dates//100)<=set(months)
    a=np.array([z[2] for z in r.led])
    net,stress,cost,lag,swap,imm,early,delta,gamma,known,liq=a.transpose(2,0,1)
    assert (cost<=1000).all() and ((cost>0)==(lag>0)).all()
    def monthly(v,d=dates):
        return np.array([v[d//100==m].sum(0) for m in months])
    rng=np.random.default_rng(20261230)
    boot=rng.multinomial(len(months),np.full(len(months),1/len(months)),30000)-1
    pairs=[(j,u) for j,(k,b) in enumerate(POL) if k>=0 for u in set([0,1,POL.index((1,b)),POL.index((2,b))]) if u!=j]
    contrasts=np.array([stress[:,j]-stress[:,u] for j,u in pairs]).T
    width=np.quantile(abs(boot@monthly(contrasts)).max(1),.95)
    for j,(k,b) in enumerate(POL):
        v=net[:,j];s=stress[:,j];use=cost[:,j]>0
        eq=10000+np.r_[0,v].cumsum()
        diff=v-net[:,0];paired=use&(cost[:,0]>0)
        def drop(v):return v.sum()-max(v[dates==d].sum() for d in set(dates))
        n=int(use.sum());num=known[:,j].sum()
        z=dict(k=k,b=b,n=n,wins=(v>0).sum(),net=v.sum(),stress=s.sum(),worst=v.min(),dd=100*max(1-eq/np.maximum.accumulate(eq)),
            cost=cost[:,j].sum(),maxcost=cost[:,j].max(),nDelta=num,delta=delta[:,j].sum()/max(1,num),gamma=gamma[:,j].sum()/max(1,num),
            switch=swap[:,j].sum(),one=imm[:,j].sum(),early=early[:,j].sum(),late=(lag[:,j]>60).sum(),
            common=paired.sum(),matched=diff[paired].sum(),coverage=diff[~paired].sum(),matchedStress=(s-stress[:,0])[paired].sum(),
            sacrificed=((net[:,0]>0)&(v<=0)).sum(),saved=diff[net[:,0]<=0].sum(),lost=diff[net[:,0]>0].sum(),high=v[reg==1].sum(),highN=(use&(reg==1)).sum(),
            avail=np.bincount(liq[:,j].astype(int),minlength=4),drop=drop(s),tail=np.sort(diff)[:int(np.ceil(len(diff)*.05))].mean())
        if k>=0:
            comp=[0,1,POL.index((1,b)),POL.index((2,b))]
            z['nobest']=[drop(s-stress[:,u]) for u in comp]
        emit('Books22',z)
        qc.set_runtime_statistic('P'+str(j),str(round(v.sum(),3)))
    dates2,tasks,adm,rgs,w,y,p=map(np.array,zip(*r.Eval))
    gaps=[];pts=[]
    for k in range(len(TASK)):
        for label,sel in enumerate([np.ones(len(adm),bool),adm,adm&(rgs==0),adm&(rgs==1)]):
            h=(tasks==k)&sel
            if not h.any():continue
            d=dates2[h];v=w[h];target=y[h,None];est=p[h]
            loss=(est-target)**2
            right=(est>0)==(target>0)
            mse=v@loss/v.sum()
            emit('Pred22',[k,label,len(d),v.sum(),mse,100*(v@right)/v.sum(),100*(v@(target[:,0]>0))/v.sum(),(v@abs(est-target))/v.sum()])
            if label==1 and mse[1]>1e-10:
                a1=monthly(v*(loss[:,1]-loss[:,3]),d)/(mse[1]*v.sum())
                pts.append([k,a1.sum()]);gaps.append(a1)
    if gaps:
        dx=np.quantile(abs(boot@np.array(gaps).T).max(1),.95)
        for k,g in pts:emit('CI22',[k,100*g,100*dx])
    for k in range(len(TASK)):
        fits=[i for i in r.fits if i[0]==k]
        if not fits:continue
        for idx,widths in [(3,2),(4,len(F))]:
            vals=np.array([i[idx] for i in fits])
            for f in range(widths):
                x=vals[:,f,:]
                emit('Weights22',[k,idx,f,len(x),np.median(x,axis=0),np.mean(x>0,axis=0),x[-1]])
    qc.set_runtime_statistic('Width22',str(round(float(width),6)))
    qc.set_runtime_statistic('Counts22',json.dumps(cnt))
    qc.set_runtime_statistic('Windows22',json.dumps(dict(r.count)))
    qc.set_runtime_statistic('BlockedSlots',str(len(getattr(qc,'blocked16',[]))))
    qc.set_runtime_statistic('nObs',str(len(refs)))
