import numpy as np
def aggregate(rows,months):
    cash=np.zeros((len(rows),2,18,3))
    for j,(_,books) in enumerate(rows):
        for i,book in books.items():
            cash[j,i]=book
    lag,p,z=cash.transpose(3,0,1,2)
    dates=np.array([d for d,_ in rows])
    m=np.array([z[dates//100==d].sum(0) for d in months])/100
    contrast=(m[:,:,:16,None]-m[:,:,None,16:]).reshape(len(m),-1)
    rng=np.random.default_rng(20261230)
    sample=rng.multinomial(len(m),np.ones(len(m))/len(m),30000)
    width=np.quantile(np.abs((sample-1)@contrast).max(1),0.95)
    for i in range(2):
        use=lag[:,i,16]>0
        assert np.all((lag[:,i]>0)==use[:,None])
        for k in range(18):
            a=p[:,i,k];b=p[:,i,16];g=z[:,i,k];s=g-z[:,i,16];u=lag[:,i,k]
            eq=1000000+a.cumsum()
            dd=max(1-eq/np.maximum.accumulate(np.r_[1000000,eq])[1:])
            assert eq.min()>0
            def usd(x):return round(float(x.sum())/100,2)
            d=a-b
            yield dict(entry=1+i*5,mask=k,n=int(use.sum()),wins=int((a>0).sum()),net=usd(a),worst=usd(a.min()),dd=round(float(dd)*100,6),stress=usd(g),early=int(((u<60)&use).sum()),extended=int((u>60).sum()),first=int((u==17).sum()),saved=usd(d[b<=0]),lost=usd(d[b>0]),recover=int(((b<=0)&(a>0)).sum()),sacrifice=int(((b>0)&(a<=0)).sum()),earlygain=usd(d[u<60]),lategain=usd(d[u>60]),no_best=usd(s)-max(usd(s[dates==day]) for day in set(dates)),width=round(float(width),4))

