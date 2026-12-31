import mf_signals_v6 as W
import numpy as np
from types import SimpleNamespace
from prep import read
K=dict(c=100,p=100,C=101,P=99,I=99,J=101)
def q(a=1.5):
    d={k:(a+u,a+u+.02,10,10) for k,u in zip(K,(0,0,-.4,-.4,.6,.6))}
    d['s']=(100.,100.01,4,8)
    return d
def v(h=.8):
    w=np.zeros(463);w[0]=h;w[3:403]=np.linspace(1,0,400)
    return w
def test_logistic():
    hist=[(t,((z,2,float(i==0),float(i==1),2,1,0),z if t<8 else 10)) for t in range(12) for z in [-1,1] for i in range(3) for _ in range(4)]
    f=W.logistic(hist,8)
    assert W.prob(f,hist[0][1][0],0)[0]<.5
    assert W.prob(f,hist[-1][1][0],2)[0]>.5
    assert W.prob(f,hist[0][1][0],1)[1]==.5
    assert W.logistic(hist,1) is None
def test_greeks():
    r=[W.estimate(j,K,q(),100,300,v(),1.) for j in [1,2,4]]
    assert r[0][5][0]>0>r[1][5][0]
    for x in r:
        assert x[5][1]>0 and x[5][2]<0 and x[5][3]>0
        assert W.veto(x,1,.5) and not W.veto(x,1,None)
        assert W.attribution(x,K,{},100) is None
    assert W.attribution(r[0],K,q(),100)[3]>0
def test_credits():
    for i in [5,6]:
        a,f,h,r=W.ticket(i,K,q())
        assert abs(a+38)<1.e-6 and abs(r-66)<1.e-6
        assert W.estimate(i,K,q(),100,300,v(),1)[5][1]<0
        assert W.ticket(i,K,q(.8),False)[0]<-40
    assert W.ticket(5,K,{'p':q()['p']}) is None
def test_joint():
    d={j:W.estimate(j,K,q(),100,300,v(),1.) for j in [5,7]}
    b=W.Book()
    b.enter({0:W.estimate(1,K,q(),100,300,v(),1.),19:d[5],20:d[7]},q(),K,20231204,615,{},.3)
    b.close(0,675,q(),100)
    partial=q();partial.pop('I')
    for j in [19,20]:b.close(j,675,partial,100)
    assert len(b.live)==2
    for j in [19,20]:b.close(j,676,q(),100)
    assert np.allclose(b.r[19:21,5],-8) and not b.live
    b.stats()
def test_original():
    F=W.F
    for h in (.3,.5,.7):
        for price in (1.,1.2,2.,3.):
            for dl in (-.2,.05):
                t=v(h);p=(t,None,0)
                opts=F.menu(100,K,q(price),300,t,np.exp(dl))
                a=F.select(opts,True,h,True,None)
                b,_=W.select(100,K,q(price),300,None,(p,p),dl,.4)
                for i,j in [(2,0),(0,17),(16,16)]:
                    assert a.get(i,(0,))[0]==b.get(j,(0,))[0]
def test_regime():
    L=W.L
    rows=[(a,j,t,a*100+1,(a,t,j),L.labels(100,[100+a/10]*60),(None,None,None),(a,j,a+t,a,1)) for a in range(8) for j in range(7) for t in range(3) for _ in range(6)]
    f,_=W.V.train(rows,8)
    g=W.specialist(rows,8)
    x=(1,1,0);ex=(None,None,None)
    org=W.V.predict(f,'NVDA',x,ex,1)
    p,flags=W.special(g,f[0],org,x,ex,1,(100,1,11,70,1))
    assert np.isfinite(p[0]).all() and flags.sum()==4
    assert np.array_equal(W.specialist(rows+[(8,0,2,801,x,None,ex,None)],8)[0],g[0])
def test_emit():
    ns={'QCAlgorithm':object}
    code=read('V6.py')
    exec(code[code.index('from datetime'):],ns)
    x=W.Book()
    x.enter({0:W.estimate(1,K,q(),100,300,v(),1)},q(),K,20220103,615,{},.6)
    x.close(0,675,q(),100)
    p=[];rt={}
    f=SimpleNamespace(ac_=x,records_=[],months_={202201:np.ones(39)},hash_=ns['hashlib'].sha256(),set_runtime_statistic=rt.__setitem__,log=p.append)
    ns['SpecialistSix'].on_end_of_algorithm(f)
    s=''.join(t.split(' ',2)[2] for t in p)
    assert len(s)==int(rt['lenMS'])
    for k,n,l in [('M',1,106),('R',21,60),('D',125,5),('S',37,14),('L',1,17)]:
        a=[t.split(',')[1:] for t in s.split('|') if t.startswith(k)]
        assert np.array(a).shape==(n,l)

def test_bench():
    items=[(a,((float(j),1,int(j==0),int(j==1),1,1,1),1 if j==1 else -1)) for a in range(8) for j in range(3) for _ in range(6)]
    assert W.logistic(items,8)[3]==[0,1,0]
def test_pair_without_parent():
    b=W.Book();b.enter({19:(5,None),20:(7,None)},q(),K,20231204,615,{},.3)
    assert not b.live

def test_contrasts():
    import pandas as pd
    p=np.ones((60,21,3))
    p[:,:,1:]+=np.arange(21).reshape(1,21,1)
    x=np.ones((60,42));x[:,19]=.4
    ns=dict(np=np,P=p,D={k:np.zeros(4) for k in range(144)},U=np.pad(p.sum(0),((0,0),(4,0))),S=np.array([[a,b,0,0,0,0,60,(b-a)*60,0,0,0,0,0,0] for a,b in W.pairs()]),X=x, W=W,tags=['V5-B']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['V2','V3-D','Reval','Credito','Debito'],out=lambda rows,key:pd.DataFrame(rows))
    s=read('auditar.py')
    exec(s[s.index('terms=[]'):s.index('def verify_rerun')],ns)
    t=ns['iv']
    assert t.query('contraste=="Efecto D" and metrica=="neto"').iloc[0].cambio==480
    assert np.isclose(t.query('metrica=="Brier_hora"').iloc[0].cambio,.6)
    assert len(t)==len(t.drop_duplicates(['contraste','metrica']))
def test_gamma_delta_symmetry():
    a,b=(W.estimate(i,K,q(),100,300,v(),1.) for i in (1,2))
    assert np.isclose(a[5][0]-b[5][0],100) and np.allclose(a[5][1:],b[5][1:])
    for p in (a,b):
        assert W.veto(p,2,None)==(p[4]>.5)
def test_paired_aggregate():
    x=W.Book()
    x.trades[0]={(1,0):(1,-20,0),(2,0):(2,100,0),(3,0):(2,35,0)}
    x.trades[1]={(3,0):(5,11,0),(4,0):(4,10,0)}
    assert list(x.switch(0,1))==[1,10,2,80,1,-24,0,0,1,1,100,-20]

def test_pair_original_insertion():
    for h in (.95,.05):
        pred=(v(h),None,0)
        picks,audit=W.select(100,K,q(),300,None,(pred,pred),0.,.6)
        assert 19 in picks and 0 in picks and list(picks).index(19)<list(picks).index(0)
        b=W.Book()
        b.enter(picks,q(),K,20231204,615,{},.6)
        assert all(j in b.live for j in (0,19,20))
        for j in list(b.live):b.close(j,675,q(),100)
        assert b.r[19,4]==b.r[20,4]==1
        b.stats()
