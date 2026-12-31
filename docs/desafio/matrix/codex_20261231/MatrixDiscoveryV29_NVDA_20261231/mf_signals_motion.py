import numpy as np
from math import erf,log,sqrt,exp,pi
import mf_signals_clock as C
import mf_signals_econ as E
J=C.J
P=C.P

def greek(s,k,sign,mid,mins):
    if mins<=0:return
    v=E.varfit(s,k,sign,mid)
    if v is None:return
    z=log(s/k)/v+v/2
    return (.5*sign*(1+erf(sign*z/sqrt(2))),exp(-z*z/2)/(sqrt(2*pi)*s*v),v*sqrt(252*390/mins))
def motion(c,w,s,j,x):
    p=c['p'];t=w['t']
    if j-10 not in p:return
    acc=(sum(p[j][:2])-2*sum(p[j-5][:2])+sum(p[j-10][:2]))*.5
    dx=s[t+j][0]-s[t+j-5][0];a=b=v=0
    for k in c['keys']:
        g=[]
        for i in (j-5,j):
            if (k,i) not in w['gc']:
                q=w['legs27'].get(i,{}).get(k)
                w['gc'][k,i]=greek(s[t+i][0],w['K'][k],1 if k in ('c','I','C','U') else -1,(q[0]+q[1])*.5,w['mins']-i) if J.E.good(q,1,False) else None
            z=w['gc'][k,i]
            if z is None:return
            g.append(z)
        a+=100*g[0][0]*dx;b+=50*g[0][1]*dx**2;v+=g[1][2]-g[0][2]
    return x+[acc,a,b,v/len(c['keys']),w['mins']-j]
def peak(p,e,j,f):
    if e not in p or not p[e][2] or j not in p or j<=e:return
    price=p[e][1];bid=p[j][0];gain=bid-price-2*f
    if gain<=0:return
    top,i=max((p[h][0],h) for h in range(e,j+1) if h in p)
    if top>bid:return [(top-bid)/price,j-i,gain/price]
def regime(history,q):
    h=[(g,y) for i,g,y in history if q-8<=i<q]
    if not h:return [False,False],False
    avg=sum(y for g,y in h)/len(h)
    return [sum(g==k for g,y in h)>=10 and sum(y for g,y in h if g==k)+10*avg<0 for k in (0,1)],len(h)>=10 and avg<0
def accept(mask,bad,veto,rescue):
    return not (mask&1 and bad) and (not veto or bool(mask&2 and rescue))
def predict(model,x):
    if model is None or x is None:return None
    a,sd,b=model
    return float(b[0]+C.design((np.array(x)-a)/sd)@b[1:])
def rescue_x(w,pay):
    c=w['c'][0];p=c['p']
    if 5 not in p:return
    v=pay[c['group'],5][:,0]
    prev=w['fore'][0][0][3]@v;now=w['fore'][5][0][3]@v
    r=w['obs'][5][6]*w['bar']
    return [0,int(w['ty']==2),int(w['ty']==4),now-prev,r if w['ty']==1 else -r if w['ty']==2 else abs(r),(p[5][1]-p[5][0])/p[5][1]]
class Research(C.Research):
    def __init__(self):
        super().__init__()
        self.h27=[[],[],[]];self.returns27=[];self.rows27=[];self.errors27=[];self.support27={};self.open27=[]
    def refresh(self,q):
        super().refresh(q)
        self.h27=[[r for r in h if q-8<=r[0]<q] for h in self.h27]
        self.mods27=[C.train(h,q) for h in self.h27]
        self.reg27,self.pool27=regime(self.returns27,q)
    def begin(self,trial,day,t,origin,b,v,dl):
        super().begin(trial,day,t,origin,b,v,dl)
        self.window.update(legs27={},gc={})
    def step(self,m,b,quotes):
        w=self.window;j=m-w['t']
        if 1<=j<=58:
            q=quotes(w['legs']);w['legs27'][j]=q
            return super().step(m,b,lambda _:q)
        super().step(m,b,quotes)
    def finish(self,w,b):
        _,e,blocked=C.plan(w,self.pay26)[6]
        super().finish(w,b)
        s=b['NVDA'];t=w['t'];data=[[],[],[]];errors=[];common=[];states=0;rx=None
        orig=rich=profit=60
        for idx,c in enumerate(w['c']):
            p=c['p'];f=len(c['keys'])
            if max(p)<60:continue
            last=p[min(i for i in p if i>=60)][0]
            for j in range(11,59):
                x=C.state(p,s,t,j,w['ty'],w['spot'])
                if x is None:continue
                z=motion(c,w,s,j,x)
                base=predict(self.ridge,x);pred=predict(self.mods27[0],z)
                nxt=p[next(i for i in range(j+1,max(p)+1) if i in p)][0]
                y=last-nxt
                if z is not None:data[0].append((z,y))
                if pred is not None and base is not None:errors.append([abs(base-y),abs(pred-y)])
                if idx:continue
                if w['ok'] and not blocked and e in p and p[e][2] and orig==rich==60:
                    states+=1
                    if pred is not None and base is not None:common.append([abs(base-y),abs(pred-y)])
                if orig==60 and base is not None and base<0:orig=j+1
                choice=base if pred is None else pred
                if rich==60 and choice is not None and choice<0:rich=j+1
                extra=peak(p,e,j,f)
                if extra is not None:
                    row=x+extra;data[1].append((row,y))
                    if profit==60 and C.adverse(self.mods27[1],row):profit=j+1
        if errors:self.errors27.append((int(w['ok']),len(errors),*np.mean(errors,axis=0)))
        ref=w['c'][0];p=ref['p'];f=len(ref['keys'])
        plain=J.trade(p,e,orig,f)
        rescue=False
        if blocked:
            assert e==6
            rx=rescue_x(w,self.pay26);pr=predict(self.mods27[2],rx)
            rescue=pr is not None and pr>0
            if rx is not None:data[2].append((rx,plain[0]))
        for h,rows in zip(self.h27,data):
            if rows:
                x,y=map(np.array,zip(*rows));h.append((self.q,x,y))
        if not w['ok']:return
        prev=self.rows26[-1][1];reg=w['reg'];bad=self.reg27[reg]
        if common:self.open27.append((len(common),*np.mean(common,axis=0)))
        u=self.support27.setdefault((self.q,reg),np.zeros(11))
        nr=sum(g==reg and self.q-8<=q<self.q for q,g,_ in self.returns27)
        u[:2]=[nr,len(self.h27[2])]
        u[2:]+=np.array([1,int(bad),int(bad and prev[14,2]>0),blocked,int(rx is not None and self.mods27[2] is not None),int(rescue),int(rescue and plain[2]>0),states,len(common)])
        self.returns27.append((self.q,reg,prev[14,0]))
        out=[];zero=(0,0,0,0)
        for mask in range(16):
            h=rich if mask&4 else orig
            if mask&8:h=min(h,profit)
            out.append(J.trade(p,e,h,f) if accept(mask,bad,blocked,rescue) else zero)
        assert np.allclose(out[0],prev[14])
        out.extend([prev[15],prev[0],plain,zero if self.pool27 and sum(g==reg and self.q-8<=q<self.q for q,g,_ in self.returns27)>=10 else prev[14],zero])
        assert np.allclose(plain,prev[10])
        self.rows27.append((w['day'],np.array(out),[reg,int(bad),blocked,int(rescue),int(e<6),int(rich!=orig),int(profit<60),int(self.mods27[2] is not None)]))

