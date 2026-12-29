import hashlib
import numpy as np
from mf_signals_learn import School,features,keep,snapshot
fields='i ticker year side status move cut trigger first nbar nbad worst best'.split()+[p+c for p in ('H','F','HL','FL','T') for c in ('hm','net','cross')]
fields=fields+['u5','q5','retain']
scores=['ridge','common','per','rel','amp','joint','ex','ecommon','eper','erel','eamp','ejoint']
fields+=scores+['keep9','keep10']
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
def fmt(v):
    if v is None:return '-'
    if isinstance(v,str):return v
    return str(round(float(v),7)).removesuffix('.0')
class Study:
    def __init__(self):
        self.cur=None
        self.rows=[]
        self.school=School()
    def start(self,q,data,b):
        assert self.cur is None
        if not b or not b['actual']:return
        self.school.official=b['k']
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
        if hm==1037:
            early=q.quote(data,b['s'])
            b['early10']=sum(early)/2 if early else None
        if hm==1042:
            a=q.quote(data,b['s'])
            c=q.quote(data,s)
            self.prev=sum(a)/2 if a else None
            self.ask=c[1] if c else None
        if hm==1047:
            a=q.quote(data,b['s'])
            status,move,cut=choose(b['closed'],b['trigger'] is not None,b['ref'],sum(a)/2 if a else None,b['d'])
            c=q.quote(data,s)
            u,w,keep8=recovery(b['d'],self.prev,sum(a)/2 if a else None,self.ask,c[0] if c else None) if cut else (None,None,0)
            r.update(status=status,move=move,cut=cut,u5=u,q5=w,retain=keep8,keep9=0,keep10=0)
            if cut:
                self.x=features(q,data,b,s,entry[1],self.prev,self.ask)
                preds=self.school.forecast(q,self.x)
                r.update(dict(zip(scores,preds)))
                r['keep9']=keep(preds[0])
                r['keep10']=keep(preds[5])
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
            if 'first' not in r and (b['closed'] or (hm>=1048 and r['cut'] and not r['keep10'])):
                if q.transactions.get_open_orders(s) or int(q.portfolio[s].quantity)!=1:raise RuntimeError('entry incomplete')
                q.send(v,-1)
                r['first']=hm
        if hm==1259:
            r['trigger']=b['trigger']
            assert r['first']==r['Fhm' if r['cut'] and not r['keep10'] else 'Hhm']
            assert all(p+'hm' in r for p in ('F','H','HL','FL','T'))
            if r['cut'] and self.x is not None:self.school.batch.append(('O',r['ticker'],self.x,r['Hnet'],r['Fnet'],r['ridge']))
            self.rows.append(r)
            q.trace.append(','.join(fmt(r.get(k)) for k in fields))
            self.cur=None
    def finish(self,q):
        assert self.cur is None
        rows=self.rows
        if not rows:return
        assert not self.school.batch and not self.school.aux
        q.set_runtime_statistic('trained9',str(len(self.school.history)))
        q.set_runtime_statistic('sessions9',str(len(set(r[0] for r in self.school.history))))
        q.set_runtime_statistic('v9check',hashlib.sha256('|'.join(self.school.verify).encode()).hexdigest()[:16])
        for k,val in self.school.count.items():q.set_runtime_statistic('n9'+k,str(val))
        for name,omit in [('all',False),('ex',True)]:
            a=[r for r in rows if not omit or r['ticker']!='NVDA']
            h=np.array([r['Hnet'] for r in a])
            f=np.array([r['Fnet'] for r in a])
            v=np.where([r['cut'] for r in a],f,h)
            w=np.where([r['retain'] for r in a],h,v)
            outs=[np.where([keep(r.get(k)) for r in a],h,v) for k in (scores[6:] if omit else scores[:6])]
            values=[len(h),h.sum(),v.sum(),w.sum()]+[z.sum() for z in outs]
            q.set_runtime_statistic('P10'+name,','.join(str(int(j)) for j in values))
            q.set_runtime_statistic('risk'+name,','.join(str(int(j)) for z in outs for j in (z.min(),((z>0)&(v<=0)&(h>0)).sum())))
