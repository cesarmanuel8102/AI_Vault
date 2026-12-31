import mf_signals_v7 as J
import mf_signals_v5 as F
import numpy as np,json,hashlib
from types import SimpleNamespace
from prep import read
K=dict(c=100,p=100,C=101,P=99,I=99,J=101,U=102,V=98)
def qs(a=.6):
    return {k:(a+u,a+u+.02,10,10) for k,u in zip(K,(0,0,-.3,-.3,.7,.7,-.35,-.35))}
def curve(h=.8):
    w=np.zeros(463);w[0]=h;w[3:403]=np.linspace(1.,.1,400)
    return w
def data():
    return {i:(d,300+390*d,K,K,qs(.6+i*.35),True) for i,d in enumerate([0,2,5,9])}
def bars():
    return {m:(100*np.exp(.00001*(m-600)**2),1,1) for m in range(600,700)}
def test_price():
    v=curve(); y=100*np.r_[1+np.arange(401)/1e4,1-np.arange(401)/1e4]
    for i in [1,2,4]:
        st,stat=J.price(J.LEG[i][0],qs(),K,300,100,.03,J.E.dist(v),y)
        assert st==0 and np.allclose(stat[:2],F.menu(100,K,qs(),300,v,np.exp(.03))[i][2])
        assert stat[3]>0 and stat[4]<0 and stat[6]>0
def test_rank():
    picks,stats=J.rank(data(),0,1,100,curve(),0.,0)
    assert all(j not in picks for j in range(16) if j&2)
    assert stats==[0]*4
    for j in range(4):assert picks[16+j][0]==j
    assert picks[0]==picks[8] and picks[0][1]==0
    assert all(p[6][1]>0 for j,p in picks.items() if j<16 and j&1)
def test_failure():
    d=data();del d[1]
    d[2]=(*d[2][:-1],False)
    d[3][4].pop('P')
    a,s=J.rank(d,0,4,100,curve(.5),.03,1)
    assert s==[0,-1,4,1] and all(j not in a for j in (17,18,19))
def test_b():
    b=bars()
    assert J.test_speed(b,615,1)==J.test_speed(b,615,4)==1
    assert J.test_speed(b,615,2)==0
    del b[611]
    assert J.test_speed(b,615,1)==-1
def test_d():
    b=bars()
    assert J.persist(b,615,1) and J.persist(b,615,4) and not J.persist(b,615,2)
    del b[668]
    assert not J.persist(b,615,1)
def simulate(cl=960,weak=False):
    x=J.Book();t=615;b=bars();v=curve()
    order=x.order(20230301,t,1,100,v,data(),0,0.,b)
    x.enter(order,lambda legs:qs(),cl)
    x.close(t+59,lambda legs:qs(.4 if weak else 2.),b)
    x.close(t+60,lambda legs:qs(1.8),b)
    x.close(t+90,lambda legs:qs(.5),b)
    x.score(20230301,t,(1,50,1,18))
    x.stats()
    return x
def test_extension():
    x=simulate()
    assert x.r[8,4]==1 and x.r[0,1]==116 and x.r[8,1]==-14
    assert x.out[0][-2][8]==100 and simulate(700).r[8,4]==0 and simulate(weak=True).r[8,4]==0
def test_missing():
    x=J.Book();b=bars();o=x.order(20230301,615,4,100,curve(.5),data(),0,0.,b)
    x.enter(o,lambda legs:qs(),960)
    x.close(675,lambda legs:{'C':qs()['C']},b)
    assert 0 in x.live
    x.close(676,lambda legs:qs(),b)
    assert x.r[0,7]==1 and x.r[0,1]==-8
def test_emit():
    ns={'QCAlgorithm':object}
    src=read('V7R.py')
    exec(src[src.index('from datetime'):],ns)
    p=[];rt={}
    f=SimpleNamespace(ac_=simulate(),records_=[],months_={202201:np.ones(12)},hash_=hashlib.sha256(),set_runtime_statistic=rt.__setitem__,log=p.append)
    ns['SpecialistSeven'].on_end_of_algorithm(f)
    s=''.join(t.split(' ',2)[2] for t in p if t.startswith('MSNV '))
    assert len(s)==int(rt['lenMS'])
    a,m,r,u=json.loads(s)
    assert np.array(r).shape==(22,9) and u[0][11][0]==1 and len(u[0][-2])==22

def test_method_arguments():
    import ast,inspect
    ns={'QCAlgorithm':object}
    src=read('V7R.py')
    exec(src[src.index('from datetime'):],ns)
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute):continue
        if ast.unparse(n.func.value)=='self' and n.func.attr.endswith('_'):
            inspect.signature(getattr(ns['SpecialistSeven'],n.func.attr)).bind(None,*[None for arg in n.args])
def test_hour_label():
    ns={'QCAlgorithm':object}
    src=read('V7R.py')
    exec(src[src.index('from datetime'):],ns)
    f=SimpleNamespace(utc_time=ns['datetime'](2023,1,1),time=ns['datetime'](2023,1,1,11,15),day_=ns['datetime'](2023,1,1).date(),news_syms={},syms={'NVDA':'NVDA'},news_={},seen_=set(),ac_=J.Book(),set_=set(),label_=lambda d,m:seen.append(m))
    seen=[]
    ns['SpecialistSeven'].on_data(f,SimpleNamespace(bars={'NVDA':SimpleNamespace(is_fill_forward=True)}))
    assert seen==[675]
