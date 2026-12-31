import mf_signals_v10 as J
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
    src=read('V10.py')
    exec(src[src.index('from datetime'):],ns)
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute):continue
        if ast.unparse(n.func.value)=='self' and n.func.attr.endswith('_'):
            inspect.signature(getattr(ns['SpecialistTen'],n.func.attr)).bind(None,*[None for arg in n.args])
def test_hour_label():
    ns={'QCAlgorithm':object}
    src=read('V10.py')
    exec(src[src.index('from datetime'):],ns)
    f=SimpleNamespace(utc_time=ns['datetime'](2023,1,1),time=ns['datetime'](2023,1,1,11,15),day_=ns['datetime'](2023,1,1).date(),news_syms={},syms={'NVDA':'NVDA'},news_={},seen_=set(),ac_=J.Ledger(),set_=set(),label_=lambda d,m:seen.append(m))
    seen=[]
    ns['SpecialistTen'].on_data(f,SimpleNamespace(bars={'NVDA':SimpleNamespace(is_fill_forward=True)}))
    assert seen==[675]
def test_module_links():
    import ast
    ns={'QCAlgorithm':object}
    src=read('V10.py')
    exec(src[src.index('from datetime'):],ns)
    for n in ast.walk(ast.parse(src)):
        if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in ['J','H','V','E','W','L']:
            assert hasattr(ns[n.value.id],n.attr)
def test_chain():
    ns={'QCAlgorithm':object}
    src=read('V10.py')
    exec(src[src.index('from datetime'):],ns)
    s=SimpleNamespace(close_=960,bars_={'NVDA':bars()},ch_={},option_chain_provider=SimpleNamespace(get_option_contract_list=lambda s,t:[]),syms={'NVDA':'NVDA'},time=ns['datetime'](2022,1,3,10,43))
    ns['SpecialistTen'].chain_(s,'NVDA',645)
    assert s.expiries_=={} and s.ch_=={'NVDA':{}}

def history():
    return [(8088,20220101+(i%8)*100,615,1 if i<220 else 2,i,62.,2.,[62.,2.],70.,i*.1,np.arange(17,dtype=float)) for i in range(360)]
def test_past():
    h=history()
    f=J.V.build(h+[(8089,*h[1][1:]),(8080,*h[2][1:])],8089)
    assert f['n']==360 and f['last']==20220801
    assert J.V.build(h[:99],8089)['B'] is None
def test_shrink():
    f=J.V.build(history(),8089)
    y,bits,reg=J.V.forecast(f,2,615,330,62,2,[62.,2.],8.)
    assert bits==15 and reg==1 and np.isclose(y[16],6) and np.isclose(y[2],7)
    assert np.isclose(y[1],8+359*.05)
    assert np.isclose(y[4]-y[0],(289.5-179.5)*.1*140/240)
    assert np.isclose(y[8]-y[0],.5*(314.5-289.5)*.1)
def test_no_data():
    assert np.all(J.V.forecast({},1,615,1,62,2,None,-5)[0]==-5)
    assert J.V.forecast(J.V.build(history(),8089),2,615,330,62,2,None,8.)[0][2]==8.
def trade(bad=False):
    b=J.Ledger();b.refresh(8089);v=curve()
    order=b.decide(20220401,615,100,v,0.,2,1.,data()[0][:5])
    assert order and order[4]==2**19-1
    assert np.isclose(F.menu(100,K,qs(),300,v,1.)[1][2][1],order[5][0])
    b.enter(order,lambda legs:{} if bad else qs(),960)
    return b
def test_flow():
    b=trade();b.close(674,lambda legs:qs(.9),None);assert b.live
    b.close(675,lambda legs:qs(.9),None)
    assert b.stats()[1]['labels']==1 and np.allclose(b.r[:,1:3],[26,22])
    assert len(b.history)==1
def test_skip():
    b=trade(True)
    assert not b.live and b.stats()[1]['no_entry']==1 and not b.history
def test_late():
    b=trade();b.close(675,lambda legs:{},None)
    b.close(676,lambda legs:qs(.9),None)
    assert b.stats()[1]['late']==1 and not b.history
def test_reject_training():
    b=J.Ledger();b.refresh(8089)
    v=curve(.5);v[3:403]=0
    a=b.decide(20220401,615,100,v,0.,2,140,data()[0][:5])
    assert a[4]==0 and a[5][0]<0
    b.enter(a,lambda legs:qs(),960)
    b.close(675,lambda legs:qs(.9),None)
    assert len(b.history)==1 and not b.out and b.r.sum()==0
def test_export():
    ns={'QCAlgorithm':object};src=read('V10.py')
    exec(src[src.index('from datetime'):],ns)
    b=trade();b.close(675,lambda legs:qs(.9),None)
    rt={};logs=[]
    f=SimpleNamespace(ac_=b,set_runtime_statistic=rt.__setitem__,hash_=hashlib.sha256(),months_={202201:np.ones(12)},records_=[],log=logs.append)
    ns['SpecialistTen'].on_end_of_algorithm(f)
    s=''.join(k[10:] for k in logs)
    assert json.loads(s)[3][0][11][1]==9000 and len(s)==int(rt['lenMS'])

def test_boundaries():
    assert J.rules(0.,0.,.25,0.)==(15,5)
    assert J.rules(1.,None,None,None)==(1,0)
    assert J.rules(1.,-.1,.2,-.01)==(15,10)
    assert len(J.active(True,0))==32
    assert J.active(False,15)==[0]
    assert J.active(True,15)==[0,16]
    assert J.active(False,7)==[0,8]
def test_log():
    for p in [.5,.8,.4]:
        v=curve(p);s=J.Ledger();s.refresh(8089)
        rec=s.decide(20220401,615,100,v,0.,2,1.,data()[0][:5])[1]
        assert rec and rec[12]==1 and rec[14]<rec[9][0]/100
        assert abs(rec[15]*rec[16]-rec[17]*rec[18]-rec[9][0]/100)<.006
def test_hist():
    def row(j):
        return (8088,20220101+j,615,1,3,60,5,[60,5,.4,5,0,.7,50,1,0,0],10,-40. if j%4==0 else 10.,np.ones(17),61.)
    h=[row(i) for i in range(100)]
    model=J.fit_cases(h+[(8089,*row(0)[1:]),(8080,*row(0)[1:])],8089)
    assert model[2:]==(100,25)
    p,q,d=J.classify(model,h[0],1)
    assert np.isclose(p,.25) and q==.25 and np.isclose(d,(8*(-40)+22*10)/30)
    assert J.fit_cases(h[:99],8089)[0] is None
    assert J.fit_cases(h[:29],8089)[1]=={}
    assert J.logistic(np.zeros((100,2)),[1]*19+[0]*81) is None
def test_ledgers():
    b=trade();b.close(675,lambda legs:qs(.9),None)
    assert b.history[0][-1]==63.
    assert np.allclose(np.asarray(b.stats()[-1])[:,1:3],[26.,22.])

