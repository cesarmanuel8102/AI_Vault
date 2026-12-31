import mf_signals_v8 as J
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
def test_method_arguments():
    import ast,inspect
    ns={'QCAlgorithm':object}
    src=read('V8R.py')
    exec(src[src.index('from datetime'):],ns)
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute):continue
        if ast.unparse(n.func.value)=='self' and n.func.attr.endswith('_'):
            inspect.signature(getattr(ns['SpecialistEight'],n.func.attr)).bind(None,*[None for arg in n.args])
def test_hour_label():
    ns={'QCAlgorithm':object}
    src=read('V8R.py')
    exec(src[src.index('from datetime'):],ns)
    f=SimpleNamespace(utc_time=ns['datetime'](2023,1,1),time=ns['datetime'](2023,1,1,11,15),day_=ns['datetime'](2023,1,1).date(),news_syms={},syms={'NVDA':'NVDA'},news_={},seen_=set(),ac_=J.Book(),set_=set(),label_=lambda d,m:seen.append(m))
    seen=[]
    ns['SpecialistEight'].on_data(f,SimpleNamespace(bars={'NVDA':SimpleNamespace(is_fill_forward=True)}))
    assert seen==[675]
def test_fallback():
    w=J.E.dist(curve());a,b=J.features(bars(),645,1)
    for x in J.revise(w,{},615,a,b,1): assert np.array_equal(x,w)
def test_no_future():
    u=np.zeros(3)
    r=[(8088,615,u,np.array([.3,0,-.3,0]),u,.1) for j in range(100)]
    h=J.train(r+[(8089,615,u,u,u,1.)],8089)
    assert len(h[615][2])==100 and np.isclose(h['B'][3],.1)
    w=J.E.dist(curve(.6))
    x=J.revise(w,h,615,u,u,1)
    assert J.sign(x[1])>J.sign(x[0]) and np.isclose(J.sign(x[2]),.7)
    for z in x:assert np.isclose(z.sum(),1) and np.min(z)>=0
def test_bands():
    w=J.E.dist(curve())
    assert np.isclose(sum(J.bins(w)),1.)
    assert np.isclose(J.summary(w)[2],curve()[3:403].sum())
    for h in (0,.5,1):
        w=J.E.dist(curve(h));u=np.zeros(3)
        fit={615:(u,u+1,np.zeros((50,3)),np.tile([.5,.1,-.1,-.5],(50,1)))}
        x=J.revise(w,fit,615,u,None,0)
        assert np.isclose(x[1].sum(),1.) and not np.any(x[1][w==0])
def trial():
    b=J.Book();z=curve();s=645
    order=b.order(20220103,s,100.,z,0.,data(),0,bars(),32.)
    assert order and set(order[0])==set(range(19))
    b.enter(order,lambda legs:qs(),960)
    b.close(s+59,lambda legs:qs(),bars());assert b.live
    b.close(s+60,lambda legs:qs(.9),bars())
    b.score(20220103,s,(1,50,1,18))
    return b
def test_trial():
    b=trial()
    assert len(b.stats()[0])==34
    assert b.r[0,1]==26 and b.r[0,2]==22
    assert b.r[:,0].sum()==19
def test_cap():
    ob=J.Book()
    x=(0,0,0,{'c':'c'},('c',),[0]*7,63,[100])
    y=(0,1,0,{'I':'I'},('I',),[0]*7,62,[99])
    rec=[0,645,[],[],[],None]
    ob.enter(({0:(1,x,x),8:(1,y,x)},rec),lambda legs:qs(),960)
    assert 8 not in ob.live and rec[4][0][1]==3 and 0 in ob.live
def test_log():
    ns={'QCAlgorithm':object}
    src=read('V8R.py')
    exec(src[src.index('from datetime'):],ns)
    rt={};logs=[]
    f=SimpleNamespace(ac_=trial(),set_runtime_statistic=rt.__setitem__,hash_=hashlib.sha256(),months_={202201:np.ones(12)},records_=[],log=logs.append)
    ns['SpecialistEight'].on_end_of_algorithm(f)
    s=''.join(k[10:] for k in logs)
    assert json.loads(s)[2][0][5][0]==1 and len(rt['pred202201'].split(','))==33

def test_module_links():
    import ast
    ns={'QCAlgorithm':object}
    src=read('V8R.py')
    exec(src[src.index('from datetime'):],ns)
    for n in ast.walk(ast.parse(src)):
        if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in ['J','H','V','E','W','L']:
            assert hasattr(ns[n.value.id],n.attr)
def test_chain():
    ns={'QCAlgorithm':object}
    src=read('V8R.py')
    exec(src[src.index('from datetime'):],ns)
    s=SimpleNamespace(close_=960,bars_={'NVDA':bars()},ch_={},option_chain_provider=SimpleNamespace(get_option_contract_list=lambda s,t:[]),syms={'NVDA':'NVDA'},time=ns['datetime'](2022,1,3,10,43))
    ns['SpecialistEight'].chain_(s,'NVDA',645)
    assert s.expiries_=={} and s.ch_=={'NVDA':{}}

