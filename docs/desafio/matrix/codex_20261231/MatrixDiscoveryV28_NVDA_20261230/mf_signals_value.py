import numpy as np
import mf_signals_motion as M
C=M.C
J=M.J
P=M.P
E=M.E
ORDER=[0,1,8,9,2,3,10,11,4,5,12,13,6,7,14,15]
def residual(old,spot,k,sign,mid,last,mins):
    if mins<=0:return
    v=E.varfit(old,k,sign,mid)
    if v is None:return
    fv=E.mark(spot,k,sign,np.array([v*np.sqrt(mins/(mins+5))]))[0]
    return 100*(last-fv)
def surprise(w,s,j):
    m=w['t']+j;a=[0.,0.]
    for k in w['c'][0]['keys']:
        i=int(k!='c' and k!='C')
        old=w['legs27'][j-5][k];now=w['legs27'][j][k]
        r=residual(s[m-5][0],s[m][0],w['K'][k],1-2*i,E.mid(old),E.mid(now),w['mins']-j)
        if r is None:return
        a[i]+=r
    return a
def retrace(p,e,j):
    top,i=max((p[h][0],h) for h in range(e,j+1) if h in p)
    low=min(p[h][0] for h in range(i,j+1) if h in p)
    return [(top-p[j][0])/p[e][1],j-i,(p[j][0]-low)/p[e][1]]
def labels(p,js,base):
    later=p[min(h for h in p if h>=60)][0];out=[]
    for j,b in reversed(list(zip(js,base))):
        now=p[min(h for h in p if h>j)][0]
        out.append(later-now)
        if b:later=now
    return out[::-1]
def policy(js,base,alt):
    repeat=once=60;changed=False
    for j,b,v in zip(js,base,alt):
        if repeat==60 and v:repeat=j+1
        act=b if changed else v
        if once==60 and act:once=j+1
        if v!=b:changed=True
        if repeat<60 and once<60:break
    return repeat,once
def soft(x):
    z=np.exp(x-x.max(axis=1,keepdims=True))
    return z/z.sum(axis=1,keepdims=True)
def ridge(z,y,w,pen):
    w=w/w.sum()
    return np.linalg.solve((z.T*w)@z+pen,z.T@(w*y))
def multi(z,y,w,pen):
    a=np.unique(np.sign(y))
    target=(np.sign(y)[:,None]==a).astype(float)
    k=len(a);d=z.shape[1]
    b=np.zeros((d,k));b[0]=np.log(w@target)
    def loss(t):
        logits=z@t
        return w@(np.logaddexp.reduce(logits,axis=1)-(logits*target).sum(1))+.05*(t[1:]**2).sum()
    for _ in range(60):
        p=soft(z@b)
        g=z.T@(w[:,None]*(p-target))+pen@b
        if abs(g).max()<1e-7:return b,a
        h=np.zeros((k*d,k*d))
        for i in range(k):
            for j in range(i+1):
                block=(z.T*(w*p[:,i]*((i==j)-p[:,j])))@z
                if i==j:block+=pen
                h[i*d:(i+1)*d,j*d:(j+1)*d]=block
                if i!=j:h[j*d:(j+1)*d,i*d:(i+1)*d]=block.T
        h[0,0]+=1
        v=np.linalg.solve(h,g.T.ravel()).reshape(k,d).T
        old=loss(b)
        for _ in range(25):
            if loss(b-v)<=old+1e-13:break
            v*=.5
        b-=v
    raise ArithmeticError('multinomial did not converge')
def fit(x,y,w,ids):
    if len(np.unique(ids))<100:return
    w=w/w.sum();mu=w@x;sd=np.sqrt(w@((x-mu)**2));sd[sd<1e-9]=1
    z=np.c_[np.ones(len(x)),C.design((x-mu)/sd)]
    pen=np.eye(z.shape[1])*.1;pen[0,0]=0
    beta=ridge(z,y,w,pen);extra=None
    if min(len(np.unique(ids[y>0])),len(np.unique(ids[y<0])))>=20:
        b,a=multi(z,y,w,pen)
        magnitude=[]
        for sign in a:
            u=np.sign(y)==sign
            magnitude.append(ridge(z[u],abs(y[u]),w[u],pen) if sign else np.zeros(len(beta)))
        extra=(b,a,np.array(magnitude).T)
    return mu,sd,beta,extra
def forecast(model,x,split=True):
    m,s,b,extra=model
    z=np.c_[np.ones(len(x)),C.design((x-m)/s)]
    if not split:return z@b
    coef,sign,mag=extra
    return (soft(z@coef)*np.maximum(z@mag,0))@sign
def columns(mask):
    return [0,1,2,3]+([4,5] if mask&1 else [])+([6,7,8] if mask&2 else [])
class Research(M.Research):
    def __init__(self):
        super().__init__();self.data28=[];self.rows28=[];self.scores28=[];self.paired28=np.zeros((16,5))
    def refresh(self,q):
        super().refresh(q)
        self.data28=[r for r in self.data28 if q-8<=r[0]<q];self.models28={}
        if len(self.data28)<100:return
        x=np.concatenate([a for _,_,a,_ in self.data28])
        y=np.concatenate([v for _,_,_,v in self.data28])
        ids=np.repeat(np.arange(len(self.data28)),[len(v) for _,_,_,v in self.data28])
        reg=np.array([g for _,g,_,_ in self.data28])[ids]
        for k in range(4):
            a=x[:,columns(k)]
            valid=np.isfinite(a).all(1)
            for g in (-1,0,1):
                u=valid if g<0 else valid&(reg==g)
                ix=ids[u]
                self.models28[g,k]=fit(a[u],y[u],1/np.bincount(ix)[ix],ix)
    def finish(self,w,b):
        _,e,_=C.plan(w,self.pay26)[6]
        super().finish(w,b)
        c=w['c'][0];p=c['p'];s=b['NVDA'];f=len(c['keys'])
        js=[];base=[];rows=[];reg=w['reg']
        if e in p and p[e][2]:
            for j in range(11,59):
                x=C.state(p,s,w['t'],j,w['ty'],w['spot'])
                if x is None:continue
                rows.append(x+(surprise(w,s,j) or [np.nan,np.nan])+retrace(p,e,j))
                js.append(j);base.append(C.adverse(self.ridge,x))
        if js:
            x=np.array(rows);y=np.array(labels(p,js,base))
            self.data28.append((self.q,reg,x,y))
        if not w['ok']:return
        prev=self.rows27[-1][1];ref=prev[1];out=np.zeros((35,4))
        out[16]=ref;out[17]=prev[3]
        if ref[2]:
            assert np.allclose(J.trade(p,e,next((j+1 for j,a in zip(js,base) if a),60),f),ref)
            out[:16]=out[19:]=ref
            if js:
                pred=np.full((len(js),16),np.nan);local=np.zeros(16)
                for mask in ORDER:
                    k=mask&3;split=bool(mask&8)
                    model=self.models28.get((reg,k)) if mask&4 else None
                    if model is None or (split and model[3] is None):model=self.models28.get((-1,k))
                    elif mask&4:local[mask]=1
                    if model is None or (split and model[3] is None):continue
                    a=x[:,columns(k)];u=np.isfinite(a).all(1)
                    if u.any():pred[u,mask]=forecast(model,a[u],split)
                end=base.index(True)+1 if True in base else len(js)
                common=np.isfinite(pred).all(1)&(np.arange(len(js))<end)
                err=abs(pred[common]-y[common,None]).mean(0) if common.any() else np.zeros(16)
                for i in range(16):
                    k=i&(i-1)
                    if i&4:k=i-4
                    h=np.isfinite(pred[:end,i])&np.isfinite(pred[:end,k])
                    if h.any():
                        self.paired28[i]+=[1,h.sum(),local[i]*h.sum(),np.mean(abs(pred[:end,i][h]-y[:end][h])),np.mean(abs(pred[:end,k][h]-y[:end][h]))]
                    local[i]*=np.isfinite(pred[:end,i]).sum()
                self.scores28.append((reg,end,common.sum(),np.isfinite(pred[:end]).sum(0),local,err))
                for mask in ORDER:
                    v=pred[:,mask];act=np.where(np.isfinite(v),v<0,base)
                    a,h=policy(js,base,act)
                    out[mask]=J.trade(p,e,a,f);out[mask+19]=J.trade(p,e,h,f)
        self.rows28.append((w['day'],out))

