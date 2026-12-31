import json
import numpy as np
def aggregate(rows,months):
    cash=np.zeros((len(rows),2,20,3))
    for j,(_,books) in enumerate(rows):
        for i,book in books.items():
            cash[j,i]=book
    lag,p,z=cash.transpose(3,0,1,2)
    dates=np.array([d for d,_ in rows])
    m=np.array([z[dates//100==d].sum(0) for d in months])/100
    contrast=(m[:,:,list(range(1,16))+[18,19],None]-m[:,:,[0,16,17]][:,:,None,:]).reshape(len(m),-1)
    rng=np.random.default_rng(20261230)
    sample=rng.multinomial(len(m),np.ones(len(m))/len(m),30000)
    width=np.quantile(np.abs((sample-1)@contrast).max(1),0.95)
    for i in range(2):
        use=lag[:,i,16]>0
        assert np.all((lag[:,i]>0)==use[:,None])
        for k in [8,0,1,2,4,3,5,6,7,9,10,11,12,13,14,15,16,17,18,19]:
            a=p[:,i,k];b=p[:,i,16];g=z[:,i,k];s=g-z[:,i,16];u=lag[:,i,k]
            eq=1000000+a.cumsum()
            dd=max(1-eq/np.maximum.accumulate(np.r_[1000000,eq])[1:])
            assert eq.min()>0
            def usd(x):return round(float(x.sum())/100,2)
            d=a-b
            def drop(h):
                inc=g-z[:,i,h];return round(usd(inc)-max(usd(inc[dates==day]) for day in set(dates)),2)
            yield dict(no_raw=drop(0),no_now=drop(17),entry=1+i*5,mask=k,n=int(use.sum()),wins=int((a>0).sum()),net=usd(a),worst=usd(a.min()),dd=round(float(dd)*100,6),stress=usd(g),early=int(((u<60)&use).sum()),extended=int((u>60).sum()),first=int((u==17).sum()),saved=usd(d[b<=0]),lost=usd(d[b>0]),recover=int(((b<=0)&(a>0)).sum()),sacrifice=int(((b>0)&(a<=0)).sum()),earlygain=usd(d[u<60]),lategain=usd(d[u>60]),no_best=usd(s)-max(usd(s[dates==day]) for day in set(dates)),width=round(float(width),4))

def finish(qc,r,months):
    r.endday(qc.bars_)
    assert r.rows and len(r.rows)==len(qc.trial_.records16)
    assert [x[0] for x in r.rows]==[x[0] for x in qc.trial_.records16]
    for stamp,ref in zip(r.identity,qc.trial_.records16):
        assert stamp[:6]==ref[:6]
        if stamp[6] is not None:assert stamp[6]==ref[6][2]
    qc.set_runtime_statistic('BlockedSlots',str(len(getattr(qc,'blocked16',[]))))
    def emit(term,row):
        qc.log(term+' '+json.dumps(row,allow_nan=False,separators=(',',':')))
    def tidy(a):
        return [float('%.6g'%x) for x in a]
    for row in aggregate(r.rows,months):
        i=int(row['entry']==6);k=row['mask']
        row['forecast']=tidy(r.pred[i,k])+tidy(r.baseline[i,k])
        emit('Performance',row)
        qc.set_runtime_statistic('Net '+str(i)+' '+str(k),str(row['net']))
    for j,name in enumerate(r.names):
        x=[name]
        if j<r.nd:
            x.extend([tidy(r.eq[i,j]) for i in (0,1)])
            x.append([[year]+tidy(z[j]) for year,z in sorted(r.years.items())])
        else:x.extend([[],[],[]])
        x.extend([tidy(r.ind[i,j]) for i in (0,1)])
        emit('IndicatorAudit',x)
    for q,n,pool in r.notes:emit('TrainingCount',[q,n,pool])
    qc.set_runtime_statistic('nObs',str(len(r.rows)))
    qc.set_runtime_statistic('Columns',str(len(r.names)))
    qc.set_runtime_statistic('Coverage',','.join(str(x) for x in list(r.cover)+[r.miss]))
    qc.set_runtime_statistic('Quarters',str(len(r.notes)))

