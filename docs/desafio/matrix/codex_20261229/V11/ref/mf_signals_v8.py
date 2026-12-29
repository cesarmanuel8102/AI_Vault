import numpy as np
fields='i ticker year side status move cut trigger first nbar nbad worst best'.split()+[p+c for p in ('H','F','HL','FL','T') for c in ('hm','net','cross')]
fields=fields+['u5','q5','retain']
def recovery(d,prev,now,ask,bid):
    if any(x is None for x in (prev,now,ask,bid)):return None,None,0
    u=round(100*d*(now-prev),7)
    v=round(100*(bid-ask),7)
    return u,v,int(u>0 and v>0)
def choose(done,pending,ref,mid,d):
    if done:return 'closed',None,0
    if pending:return 'pending',None,0
    if not ref or not mid:return 'missing',None,0
    change=round(d*(mid-ref)*100,7)
    return 'eligible',change,int(change<=0)
def draws(rows):
    rng=np.random.RandomState(81229)
    mask=np.zeros((10000,len(rows)),bool)
    groups={}
    for j,a in enumerate(rows):
        if a['cut']:groups.setdefault((a['year'],a['ticker']=='NVDA'),[]).append(j)
    for key,g in sorted(groups.items()):
        count=sum(rows[j]['retain'] for j in g)
        ranks=rng.random_sample((10000,len(g))).argsort(axis=1)
        mask[:,g]=ranks<count
    return mask
def fmt(v):
    if v is None:return '-'
    if isinstance(v,str):return v
    return str(round(float(v),7)).removesuffix('.0')
class Study:
    def __init__(self):
        self.cur=None
        self.rows=[]
    def start(self,q,data,b):
        assert self.cur is None
        if not b or not b['actual']:return
        v=b['pool'][b['actual']]
        s=next(iter(v['legs']))
        a=q.shot(data,s)
        assert a and b['ref']
        row=dict(i=q.signal[0],ticker=b['k'],year=q.year,side=b['d'],nbar=0,nbad=0)
        self.prev=self.ask=None
        self.cur=(b,v,s,a,row)
    def step(self,q,data,hm):
        if self.cur is None:return
        b,v,s,entry,r=self.cur
        if hm==1032:return
        if hm==1042:
            a=q.quote(data,b['s'])
            c=q.quote(data,s)
            self.prev=sum(a)/2 if a else None
            self.ask=c[1] if c else None
        if hm==1047:
            a=q.quote(data,b['s'])
            status,move,cut=choose(b['closed'],b['trigger'] is not None,b['ref'],sum(a)/2 if a else None,b['d'])
            c=q.quote(data,s)
            u,w,keep=recovery(b['d'],self.prev,sum(a)/2 if a else None,self.ask,c[0] if c else None) if cut else (None,None,0)
            r.update(status=status,move=move,cut=cut,u5=u,q5=w,retain=keep)
        opt=q.shot(data,s)
        if opt:
            pnl=opt[0]-entry[1]-2
            cross=(entry[1]-entry[0]+opt[1]-opt[0])/2
            if hm<=1132:
                r['nbar']+=1
                r['nbad']+=int(pnl<=0)
                r['worst']=min(pnl,r.get('worst',pnl))
                r['best']=max(pnl,r.get('best',pnl))
            def record(name):
                r[name+'hm']=hm
                r[name+'net']=pnl
                r[name+'cross']=cross
            if hm>=1132 and 'Thm' not in r:record('T')
            if 'Hhm' in r:
                if 'HLhm' not in r:record('HL')
            elif b['closed']:
                assert b['baseEnd']==hm
                record('H')
            if 'Fhm' in r:
                if 'FLhm' not in r:record('FL')
            elif b['closed'] or (hm>=1048 and r['status'] in ('eligible','missing')):record('F')
            if 'first' not in r and (b['closed'] or (hm>=1048 and r['cut'] and not r['retain'])):
                if q.transactions.get_open_orders(s) or int(q.portfolio[s].quantity)!=1:raise RuntimeError('entry incomplete')
                q.send(v,-1)
                r['first']=hm
        if hm==1259:
            r['trigger']=b['trigger']
            assert r['first']==r['Fhm' if r['cut'] and not r['retain'] else 'Hhm']
            assert all(p+'hm' in r for p in ('F','H','HL','FL','T'))
            self.rows.append(r)
            q.trace.append(','.join(fmt(r.get(k)) for k in fields))
            self.cur=None
    def finish(self,q):
        assert self.cur is None
        rows=self.rows
        if not rows:return
        mask=draws(rows)
        take=np.array([a['cut'] for a in rows],bool)
        nv=np.array([a['ticker']=='NVDA' for a in rows])
        x=np.array([a['Hnet'] for a in rows])
        y=np.array([a['Fnet'] for a in rows])
        for name,keep in [('all',nv|~nv),('ex',~nv)]:
            h=x[keep]
            f=y[keep]
            v=np.where(take[keep],f,h)
            keep8=np.array([bool(r['retain']) for r in rows])[keep]
            m=np.where(keep8,h,v)
            z=np.where(mask[:,keep],h,v)
            values=[len(h),h.sum(),h.min(),v.sum(),v.min(),m.sum(),m.min(),keep8.sum(),(keep8&(h>0)).sum(),((m<=0)&(h>0)).sum(),int(z.sum()),int(z.min(axis=1).sum()),int((z.sum(axis=1)>=m.sum()).sum())]
            q.set_runtime_statistic('P8'+name,','.join(str(int(j)) for j in values))
