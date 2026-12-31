import mf_signals_v5 as W
import numpy as np
from types import SimpleNamespace
from prep import read
K=dict(c=100,p=100,C=101,P=99,I=99,J=101)
def q(a=1.5):
    d={k:(a+u,a+u+.02,10,10) for k,u in zip(K,(0,0,-.4,-.4,.6,.6))}
    d['s']=(100.,100.01,4,8)
    return d
def test_delta():
    x=W.iv_x(100,K,q(),300,[1]*12)
    items=[(t,(x,.1 if t<8 else 9.)) for t in range(9) for i in range(26)]
    f,n=W.train(items,8)
    assert n==208 and abs(W.delta(f,x)-.1)<1e-9 and W.delta(f,None)==0
    assert W.iv(100,K,{},300) is None
    assert abs(W.iv(100,K,q(),300)/W.iv(100,K,q(),240)-np.sqrt(.8))<1e-9
def test_risk():
    assert abs(W.es(np.array([-1,-5,1]),np.array([.4,.03,.57]))-3.4)<1e-9
    assert not W.valid(5,(98,2,1),K,1000)
    assert not W.valid(5,(-20,2,1),K,1000)
    assert not W.valid(1,(1000,1,1),K,1000)
def test_direction():
    opt={1:(1,250,[10,-10],[.1,-.1]),7:(4,400,[20,10],[.2,.1])}
    p=W.select(opt,True,.6,True,None)
    assert p[0][0]==1 and 2 not in p and p[18][0]==1 and p[15][0]==7
    p=W.select(opt,False,.6,True,None)
    assert all(k&1 for k in p) and 1 in p
def test_rescue():
    opt={4:(1,200,[1,2],[.1,.1])}
    p=W.select(opt,True,.5,False,3.)
    assert 8 in p and 16 not in p and 17 not in p and 15 in p
    assert 8 not in W.select(opt,True,.5,False,-1.)
    assert W.rescue(100,K,q(),300,np.zeros(130))<0
    assert W.rescue(100,K,q(),300,np.array([-.1,.1]))>0
def test_consistency():
    for h in [.3,.5,.7]:
        v=np.zeros(463);v[0]=h;v[3:403]=np.linspace(.9,.01,400)
        p=W.menu(100,K,q(),300,v,1.)
        assert set(p)==set(W.TYPES) and p[7][0]==4
        for j in [1,2,4]:
            assert W.V.positive(v,100,K,q(),300,j)==(p[j][2][0]>0)
            assert p[j][2][0]==p[j][2][1]
        assert not W.menu(100,K,{},300,v,1)
def test_book():
    x=W.Book();l={0:(5,1,[1,3]),1:(7,4,[1,2])}
    x.enter(l,q(),K,20220103,615,{},True,None)
    x.close(0,675,{'c':q()['c']});assert 0 in x.live
    x.close(0,676,q());x.close(1,675,q())
    assert x.r[0,11]==1 and abs(x.r[0,5]+8)<1e-7 and abs(x.r[1,5]+2.04)<1e-6
    assert np.allclose(x.switch(0,1)[4:6],[1,5.96])
    x.stats()
def test_emit():
    ns={'QCAlgorithm':object}
    code=read('V5.py')
    exec(code[code.index('from datetime'):],ns)
    x=W.Book()
    x.enter({0:(4,1,[1,3])},q(),K,20220103,615,{},True,-30.)
    x.close(0,675,q())
    p=[];rt={}
    f=SimpleNamespace(ac_=x,records_=[],months_={202201:np.ones(12)},hash_=ns['hashlib'].sha256(),set_runtime_statistic=rt.__setitem__,log=p.append)
    ns['SpecialistFive'].on_end_of_algorithm(f)
    s=''.join(t.split(' ',2)[2] for t in p)
    assert len(s)==int(rt['lenMS'])
    for k,n,l in [('M',1,73),('R',19,62),('D',98,5),('S',37,10),('L',1,11)]:
        a=[t.split(',')[1:] for t in s.split('|') if t.startswith(k)]
        assert np.array(a).shape==(n,l)
def test_linking_and_news():
    import re
    code=read('V5.py')
    assert all(hasattr(W,k) for k in re.findall(r'\bW\.(\w+)',code))
    ns={'QCAlgorithm':object}
    exec(code[code.index('from datetime'):],ns)
    value=SimpleNamespace(title='NVDA earnings',is_fill_forward=False)
    class Data(dict):
        def contains_key(self,k):return k in self
    d=Data(x=value)
    f=SimpleNamespace(utc_time=ns['datetime'](2023,1,1),time=ns['datetime'](2023,1,1,10,15,1),news_syms={'NVDA':'x'},audit_=ns['defaultdict'](ns['Counter']),titles_={'NVDA':set()},news_={'NVDA':[]})
    for _ in range(2):ns['SpecialistFive'].on_data(f,d)
    assert len(f.news_['NVDA'])==1 and f.news_['NVDA'][0][1:]==(1,0)
def test_marginal():
    import pandas as pd
    z=np.ones((60,19,3));z[:,:,1:]+=np.arange(19).reshape(1,19,1)
    x=np.ones((60,15));x[:,9]=1.5
    d={k:np.zeros(4) for k in range(104)}
    u=z.sum(0)
    labels=['V3-D']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['V2','V4-A','U']
    ns=dict(np=np,P=z,D=d,U=np.pad(u,((0,0),(4,0))),S=np.array([[a,b,0,0,0,0,60,(b-a)*60,0,0] for a,b in W.pairs()]),X=x, W=W,tags=labels,out=lambda rows,key:pd.DataFrame(rows))
    s=read('auditar.py')
    exec(s[s.index('terms=[]'):],ns)
    t=ns['iv']
    assert t.query('contraste=="Efecto D" and metrica=="neto"').iloc[0].cambio==480
    assert t.query('metrica=="mejora_MAE_log"').iloc[0].cambio==.5
    assert len(t)==len(t.drop_duplicates(['contraste','metrica']))
def test_controls():
    gen=np.random.default_rng(29)
    for _ in range(60):
        v=np.zeros(463);v[0]=gen.random();v[3:403]=np.sort(gen.random(400))[::-1]
        px=q(gen.uniform(.8,3.))
        menu=W.menu(100,K,px,200,v,1.)
        original=gen.random()>.5
        p=W.select(menu,original,v[0],True,None)
        assert p.get(0)==p.get(17)
        assert p.get(2)==p.get(18)
        assert p.get(0)==p.get(8)
        assert (0 in p)==(original and (v[0]>.55 or v[0]<.45 or W.V.positive(v,100,K,px,200,4)))

def test_qc_artifacts():
    import sys,subprocess
    subprocess.run([sys.executable,'-B','-X','utf8','control_resultados.py','V5'],check=True)
