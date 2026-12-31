import numpy as np
def first(path):
    for j in range(16,59):
        if j in path and j-5 in path:
            b,a=path[j][:2];u,v=path[j-5][:2]
            if b<u and b+a<u+v-1e-7:return j

def fit(train,q):
    h=[r for r in train if q-8<=r[0]<q]
    if len(h)<100:return
    x,y,c,move=[np.array(t,dtype=float) for t in list(zip(*h))[1:]]
    out=[]
    for context in (c,np.column_stack((c,move))):
        p=len(context[0])+1
        M=np.full((x.shape[1],3*p+2),np.nan)
        for k in range(x.shape[1]):
            z=np.column_stack((x[:,k],context))
            ok=np.isfinite(z).all(1)&np.isfinite(y[:,k])
            if ok.sum()<100:continue
            z=z[ok];v=y[ok,k]-x[ok,k]
            mu=z.mean(0);sd=z.std(0);sd[sd<1e-9]=1.
            z=(z-mu)/sd
            beta=np.linalg.solve(z.T@z/len(z)+.1*np.eye(p),z.T@(v-v.mean())/len(z))
            rmse=np.sqrt(np.mean((v-v.mean()-z@beta)**2))
            M[k]=np.r_[mu,sd,beta,v.mean(),rmse]
        out.append(M)
    return out
def apply(model,x,y,c,move):
    if model is None:return [np.full_like(x,np.nan,dtype=float)]*3
    errors=[]
    for M,context in zip(model,(c,np.r_[c,move])):
        inp=np.column_stack((x,np.tile(context,(len(x),1))))
        p=inp.shape[1]
        e=(y-x)-M[:,-2]-np.sum(((inp-M[:,:p])/M[:,p:p*2])*M[:,p*2:p*3],axis=1)
        errors.append(e)
    scale=model[0][:,-1]
    return [*errors,np.divide(errors[0],scale,out=np.full(len(x),np.nan),where=scale>1e-9)]
def near(dist,y):
    ok=np.flatnonzero(np.isfinite(dist))
    if len(ok)<30:return np.nan
    ii=ok[np.argsort(dist[ok],kind='stable')[:30]]
    return float(np.mean(y[ii]))
def exitgoal(trigger,score):
    return trigger+1 if trigger is not None and score<0 else 60
def standard(a):
    ok=np.isfinite(a)
    n=np.maximum(1,ok.sum(0))
    mu=np.where(ok,a,0.).sum(0)/n
    sd=np.sqrt(np.where(ok,(a-mu)**2,0.).sum(0)/n)
    return np.where(sd>1e-9,sd,np.nan)
def mean_dist(d):
    good=np.isfinite(d);n=good.sum(1)
    return np.where(n>=.8*d.shape[1],np.where(good,d,0.).sum(1)/np.maximum(1,n),np.nan)
GROUPS=[['vol_slot','rec_bid','eficiencia'],['rel_QQQ','rel_SMH','rel_AMD','rel_AVGO','dispersion','lider_previo'],['iv_vega','spread','presion'],['presion','vol_firmado5','rel_SMH','curva_prima']]
# Order 8=H4, 0=H4 raw, 16=wait, 17=immediate, 18/19=all raw/residual
ORDER=[8,0,1,2,4,3,5,6,7,9,10,11,12,13,14,15]
def analog(pool,q,ty,raw,res,names,n_dyn):
    scores=np.full(20,np.nan)
    uni=np.full((2,len(raw)),np.nan)
    prev=[r for r in pool if q-8<=r[0]<q]
    h=[r for r in prev if r[1]==ty]
    if len(prev)<100 or len(h)<30:return scores,uni
    y=np.array([r[4] for r in h])
    ds=[]
    for n,x in enumerate((raw,res)):
        a=np.array([r[n+2] for r in h])
        d=((a-x)/standard(a))**2
        ds.append(d)
        for j in np.flatnonzero(np.isfinite(x)):
            uni[n,j]=near(d[:,j],y)
    g=[]
    for j,group in enumerate(GROUPS):
        ids=[names.index(k) for k in group]
        g.append(ds[int(j==3)][:,ids].mean(axis=1))
    base=ds[0][:,ids].mean(axis=1)
    valid=np.isfinite(base)&np.isfinite(g[3])
    g[3]=np.where(valid,g[3],np.nan)
    for k in ORDER:
        dist=np.where(valid,base,np.nan) if k==0 else np.mean([g[j] for j in range(4) if k&(1<<j)],axis=0)
        scores[k]=near(dist,y)
    for j in (0,1):scores[18+j]=near(mean_dist(ds[j][:,:n_dyn]),y)
    return scores,uni

