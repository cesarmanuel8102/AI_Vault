from AlgorithmImports import *
from mf_signals_v11 import *
from itertools import groupby
import json
def lstsq(model,x,key):
    w,z,y,mu,sd,labels=model
    def ridge(Z,Y,W,penalty):
        return np.linalg.lstsq(np.vstack([np.sqrt(W[:,None])*Z,penalty]),np.r_[np.sqrt(W)*Y,np.zeros(len(penalty))],rcond=None)[0]
    est=[]
    for name,ix in zip(arms,design):
        a=np.column_stack((np.ones(len(z)),z[:,ix]))
        p=np.r_[1,((np.array(x)-mu)/sd)[ix]]
        pen=np.sqrt(20)*np.eye(len(p))
        b=ridge(a,y,w,pen[1:])
        ok=labels==family(key)
        val=p@b
        if name in ('F','RFO') and ok.any():
            val+=p@ridge(a[ok],(y-a@b)[ok],w[ok],pen)
        est.append(val)
    return np.array(est)

def readrows(raw):
    output=[]
    for s in raw.split('|'):
        r=[v if j in (1,16) or v=='-' else int(v) if j<18 else float(v) if v!='None' else None for j,v in enumerate(s.split(','))]
        assert len(r)==(32 if r[16]=='O' else 17)
        output.append(r)
    assert len(set((r[0],r[1]) for r in output))==len(output)==1704
    return output
def permutation(history,day,k,x,y,universe,maps):
    sub=[r for r in history if r[1]!=k]
    assert sub[-1][0]<day
    w,Z,t,mu,sd,_=inputs(sub)
    z=Z[:,:8]
    p=((np.array(x)-mu)/sd)[:8]
    avg=np.average(t,weights=w)
    beta=np.linalg.solve(z.T@(w[:,None]*z)+20*np.eye(8),z.T@(w*(t-avg)))
    base=avg+p@beta
    resid=t-avg-z@beta
    z=np.column_stack((np.ones(len(t)),z))
    ind=np.array([universe[r[1]] for r in sub])
    d=z.shape[1]
    perkey=np.zeros((len(universe),d,d+1))
    for j in np.unique(ind):
        use=ind==j
        perkey[j]=z[use].T@(w[use,None]*np.column_stack((z[use],resid[use])))
    include=maps==maps[:,universe[k],None]
    moms=(include.astype(float)@perkey.reshape(len(universe),-1)).reshape(-1,d,d+1)
    pred=base+np.linalg.solve(moms[:,:,:d]+20*np.eye(d),moms[:,:,d:])[:,:,0]@np.r_[1,p]
    return np.r_[np.round(base,4),np.round(pred,4)]*1.0
def check(rows,ex):
    book=Book()
    rows=[r for r in rows if not(ex and r[1]=='NVDA')]
    universe={k:i for i,k in enumerate(sorted(set(r[1] for r in rows)))}
    cats=np.array([family(k) for k in universe])
    rng=np.random.default_rng(11231)
    maps=np.vstack([cats]+[rng.permutation(cats) for i in range(1000)])
    summary=Counter()
    joint=np.zeros(1002)
    detail=[]
    for day,dayrows in groupby(rows,key=lambda r:r[0]):
        book.begin(day)
        batch=[]
        for r in dayrows:
            x=features(r,book.ctx) if r[3] else None
            if x:summary[r[16]]+=1
            batch.append((r,x))
            if r[16]!='O':continue
            assert x is not None and book.model is not None
            values=r[18+7*ex:25+7*ex]
            assert values==predict(book.model,x,r[1])
            diff=np.max(np.abs(lstsq(book.model,x,r[1])-values))
            assert diff<.00005001
            summary['missingEV']+=int(x[13]);summary['missingRel']+=int(x[9])
            y=r[12]-r[11]-2
            loo=permutation(book.h,day,r[1],x,y,universe,maps)
            joint+=(loo>0)*y
            detail.append([r[17],len(book.h),len(book.sc),int(sum(t[-1] for t in book.sc)),*values])
        for r,x in batch:book.finish(r,x)
    summary.update({'keys':len(universe),'records':len(book.h),'checked':len(detail)*7})
    null=joint[2:]
    ctrl=[int(joint[0]),int(joint[1]),float(null.mean()),float(np.quantile(null,.95)),float((null>=joint[1]).mean())]
    return dict(meta=dict(summary),pred=detail,control=ctrl)
class AuditMatrix(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2026,1,5)
        self.set_end_date(2026,1,6)
        self.set_cash(10000)
        self.add_equity('SPY',Resolution.DAILY)
        key='41879202/MatrixV11_f238dc5f06fc11.txt'
        assert self.object_store.contains_key(key),'Missing V11'
        raw=self.object_store.read(key)
        assert hashlib.sha256(raw.encode()).hexdigest()[:14]=='f238dc5f06fc11'
        self.records=readrows(raw)
        self.result={}
    def on_data(self,data):
        if len(self.result)<2:
            ex=len(self.result)
            self.result['ex' if ex else 'all']=check(self.records,ex)
    def on_end_of_algorithm(self):
        if 'ex' not in self.result:self.result['ex']=check(self.records,1)
        if 'all' not in self.result:self.result['all']=check(self.records,0)
        fixed=[[r[17],r[0],r[1],r[2],r[4],r[11],r[12],r[15]] for r in self.records if r[16]=='O']
        self.result['match']=hashlib.sha256(json.dumps(fixed,separators=(',',':')).encode()).hexdigest()
        text=json.dumps(self.result,separators=(',',':'))
        self.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        self.set_runtime_statistic('pieces',str((len(text)+799)//800))
        self.set_runtime_statistic('chars',str(len(text)))
        for i in range(0,len(text),800):self.log('TEST11 %04d '%(i//800)+text[i:i+800])

