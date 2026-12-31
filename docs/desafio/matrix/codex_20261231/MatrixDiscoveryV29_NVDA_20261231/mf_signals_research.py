import numpy as np
import mf_signals_pattern as M
import mf_signals_fields as F
import mf_signals_econ as E
from collections import defaultdict,deque
import json
NA=np.nan
STATIC=['put','strangle','apertura','mediodia','dte','minutos_inicio','iv_prevista_cambio','prob_alza','magnitud_prevista','prob_tocar','duracion_prevista','alza_primera','filing','atm_implicito','sesgo_atm','distancia_atm','ev_bruto_usd','volatilidad_origen']
def metrics(slot,truth,est):
    active=np.isfinite(est)
    slot[:,0]+=active
    slot[:,1]+=active*((est>=0)==(truth>=0))
    slot[:,2]+=np.where(active,(est-truth)**2,0.)
    slot[:,3]+=active*truth**2

class Research:
    def __init__(self):
        self.clock=defaultdict(lambda:deque(maxlen=20))
        self.pool=[];self.train=[];self.model=None
        self.identity=[];self.baseline=np.zeros((2,20,2),dtype=int);self.window=None;self.rows=[];self.notes=[]
        self.cover=np.zeros(8,dtype=int);self.names=None
        self.pred=np.zeros((2,20,4))
        self.miss=0
    def refresh(self,q):
        self.train=[r for r in self.train if q-8<=r[0]<q]
        self.pool=[r for r in self.pool if q-8<=r[0]<q]
        self.model=M.fit(self.train,q)
        self.q=q
        self.notes.append([q,len(self.train),len(self.pool)])
    def endday(self,b):
        if self.window:
            assert self.window['unselected']
            self.miss+=1;self.window=None
        a=b.get('NVDA',{})
        for m in a:
            if all(y in a for y in range(m-4,m+1)):
                self.clock[m].append(sum(a[y][1] for y in range(m-4,m+1)))
    def begin(self,trial,day,t,origin,v,dl,nf,extras,now,news):
        if self.window:
            assert self.window['unselected']
            self.miss+=1
        tr,r,keys,legs,K,mins,end=trial.scan
        ty=tr[3];s=extras[0];dte=origin[0]
        static=[ty==2,ty==4,t==615,t==735,dte,mins,dl,v[0],np.sum(v[3:403]>.5),v[1],np.sum(v[403:]>.5),v[2],nf[-1] if nf[-2] else NA]+(list(s[:3]) if s is not None else [NA]*3)+[trial.pending[0][5][0],tr[4]]
        self.window=dict(dte=dte,day=day,t=t,side=ty,keys=keys,K=[K[k] for k in keys],legs=legs,mins=mins,unselected=trial.group,static=static,path={},sizes={},buys=[],now=now,news=news,extra=origin[3],strikes=K,atm={})
        self.cover[0]+=1
    def step(self,m,b,quotes,volume):
        if self.window is None:return
        w=self.window;j=m-w['t']
        if j<0:return
        path=w['path'];keys=w['keys'];legs=w['legs']
        q=quotes(w['extra'])
        ok=all(E.good(q.get(k),1,False) for k in keys)
        if ok:
            bid=100*sum(q[k][0] for k in keys);ask=100*sum(q[k][1] for k in keys)
            path[j]=(round(bid,2),round(ask,2))
            w['sizes'][j]=[(*q[k],volume(legs[k])) for k in keys]
            if j in (1,6) and ask+len(keys)<=1000 and all(E.good(q[k]) for k in keys):w['buys'].append(j)
            w['atm'][j]={k:E.mid(q[k]) for k in ['c','p','C','P'] if E.good(q.get(k),1,False)}
        if j<60 or (not ok and w['buys']):return
        self.window=None
        self.finish(w,b)
    def snapshot(self,w,b,j):
        t=w['t'];path=w['path'];now=w['now']
        def news(u):
            vals=[row for row in w['news'] if 900<=now+60*u-row[0]<=86400]
            return [sum(now+60*u-row[0]<=3600 for row in vals),len(vals),sum(row[1] for row in vals),sum(row[2] for row in vals)]
        def calc(h):
            z=F.snap(b,t,h,w['side'],w['K'],w['keys'],w['mins'],path,w['sizes'],self.clock,news)
            sub=b['NVDA'][t+h][0];v=w['atm'][h]
            z['sesgo_cp']=(v['c']-v['p'])/(v['c']+v['p']) if {'c','p'}<=v.keys() else NA
            z['impl_cp']=(v['c']+v['p'])/sub if {'c','p'}<=v.keys() else NA
            def sig(k):
                if k not in v:return NA
                f=E.varfit(sub,w['strikes'][k],1 if k in 'cC' else -1,v[k])
                return f*np.sqrt(252*390/(w['mins']-h)) if f else NA
            z['iv_vecina']=sig('C')-sig('P')
            z['iv_relativa']=z['iv_vega']-(sig('c')+sig('p'))*.5
            z['min_restantes']=np.log(w['mins']-h)
            a=sig('c');p=sig('p')
            z['iv_atm']=(a+p)/2
            z['asimetria_iv']=a-p
            return z
        if any(h not in path or h+t not in b['NVDA'] for h in [0,j,j-5]):return
        past=calc(j-5);present=calc(j)
        if self.names is None:
            self.nd=len(past)+4;self.names=list(past)+['reloj','spot_revalorado','iv_revalorada','efecto_horquilla']+STATIC
            self.eq=np.zeros((2,self.nd,7));self.ind=np.zeros((2,len(self.names),9));self.years=defaultdict(lambda:np.zeros((self.nd,3)))
        assert list(past)==list(present)==self.names[:self.nd-4]
        for h,z in ((j-5,past),(j,present)):
            val=0.;step=0.;rest=0.
            if h-5 in w['sizes'] and t+h-5 in b['NVDA']:
                so=b['NVDA'][t+h-5][0];sn=b['NVDA'][t+h][0]
                for k,key,qo,qn in zip(w['K'],w['keys'],w['sizes'][h-5],w['sizes'][h]):
                    side=1 if key in ('c','C','I','U') else -1
                    sig=E.varfit(so,k,side,E.mid(qo))
                    if sig is None:val=step=rest=NA;break
                    c,d=E.mark(np.array([so,sn]),k,side,sig*np.sqrt((w['mins']-h)/(w['mins']-h+5)))
                    val+=c-E.mid(qo);step+=d-c;rest+=E.mid(qn)-d
            else:val=step=rest=NA
            ref=sum(path[0])/200
            z.update(reloj=val/ref,spot_revalorado=step/ref,iv_revalorada=rest/ref,efecto_horquilla=z['bid5']-z['prima5'])
        context=[w['side']==2,w['side']==4,t==615,t==735,j-5,past['min_restantes'],past['dist_strike'],past['realizada15'],past['NVDA5'],past['SMH5'],past['QQQ5'],past['spread']]
        move=[present[k] for k in ('NVDA5','SMH5','QQQ5','AMD5','AVGO5')]+[abs(present['NVDA5']),present['velocidad']]
        return (self.q,np.array(list(past.values()),float),np.array(list(present.values()),float),np.array(context,float),np.array(move,float))
    def equation(self,cur,which,year):
        _,x,y,c,m=cur
        a,b,u=M.apply(self.model,x,y,c,m)
        good=np.isfinite(a)&np.isfinite(b)
        err=np.where(good,a*a,0);base=np.where(good,(y-x)**2,0)
        self.eq[which]+=np.column_stack((good,base,err,np.where(good,b*b,0),good*((y-x>0)==(y-x-a>0)),good*(abs(a)<abs(y-x)),good*(abs(b)<abs(y-x))))
        if which==0:self.years[year]+=np.column_stack((good,base,err))
        return u
    def finish(self,w,b):
        t,day,ty,path=w['t'],w['day'],w['side'],w['path']
        buys=w['buys'];admit=not w['unselected']
        if admit:
            def px(i):
                b,a=path[i]
                return [int(round(100*a)),int(round(100*(a-b)))]
            u=next((i for i in range(60,max(path)+1) if i in path),None)
            self.identity.append([day,t,ty,w['dte'],w['K'],[px(i) if i in buys else None for i in (1,6)],None if not buys else [u,int(round(path[u][0]*100)),px(u)[1]]])
        if not buys:
            if admit:self.rows.append((day,{}))
            return
        self.cover[1]+=1
        anchor=16+(day*17+t)%43
        cal=self.snapshot(w,b,anchor)
        if cal:
            self.equation(cal,0,day//10000)
            self.train.append(cal)
        j=M.first(path)
        if j is not None:self.cover[2]+=1
        signal=self.snapshot(w,b,j) if j is not None else None
        def sale(goal):
            u=next(i for i in range(goal,max(path)+1) if i in path)
            return u,path[u]
        sixty,px=sale(60)
        sc=np.full(20,NA)
        if signal:
            self.cover[3]+=1
            u=self.equation(signal,1,day//10000)
            raw=np.r_[signal[2],w['static']];res=np.r_[u,[NA]*len(STATIC)]
            early,pa=sale(j+1)
            y=(px[0]-pa[0])/(sum(path[j])*.5)
            if admit:
                self.cover[4]+=1
                sc,uni=M.analog(self.pool,self.q,ty,raw,res,self.names,self.nd)
                if np.isfinite(sc[8]):self.cover[5]+=1
                for i in (1,6):
                    if i in buys:
                        metrics(self.pred[int(i==6)],y,sc)
                        self.baseline[int(i==6),:,int(y>=0)]+=np.isfinite(sc)
                if 6 in buys:
                    for k,scores in enumerate(uni):
                        metrics(self.ind[k,:,:4],y,scores)
                        delta=pa[0]-px[0]
                        stressed=delta-((pa[1]-pa[0])-(px[1]-px[0]))*.5
                        cut=scores<0
                        self.ind[k,:,4]+=cut
                        self.ind[k,:,5]+=cut*delta
                        self.ind[k,:,6]+=cut*stressed
                        self.ind[k,:,7]+=cut*(delta>0)
                        self.ind[k,:,8]+=cut*max(0,delta)
            self.pool.append((self.q,ty,raw,res,y))
        if not admit:return
        goals=[M.exitgoal(j,z) for z in sc]
        goals[17]=j+1 if j is not None else 60
        books={}
        for i,entry in enumerate((1,6)):
            if entry not in buys:continue
            bb,ask=path[entry];f=len(w['keys'])
            def pnl(goal):
                lag,(bid,a)=sale(goal)
                net=round((bid-ask)*100)-200*f
                return [lag,net,net-200*f-round((a-bid+ask-bb)*50)]
            books[i]=[pnl(goal) for goal in goals]
            self.cover[6]+=sum(z[0]>g for z,g in zip(books[i],goals))
        self.rows.append((day,books))

