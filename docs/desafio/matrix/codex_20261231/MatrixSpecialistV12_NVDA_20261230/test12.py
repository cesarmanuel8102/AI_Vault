import pytest,ast
from pathlib import Path
from mf_signals_v12 import *
@pytest.mark.parametrize("p,late,z",[(None,True,60),([-1,0,0],True,0),([1,1,1],True,60),([1,-2,1],True,16),([1,-2,2],True,90),([-1,-2,3],False,0),([0.001,-1,-2],True,16)])
def test_choice(p,late,z):
    assert choose(p,late)==z
def case():
    b={k:{i:(100.,100) for i in range(590,617)} for k in ['NVDA','SMH']}
    q={'c':(1.,1.01,1,1)}
    return b,q,{'c':100.},[0,0,0,0,0,0,0]
def test_x():
    b,q,K,n=case()
    x=features(b,615,1,['c'],K,q,200,n)
    assert x[1]==[0,0,0] and x[2] is None and x[3]==[0]*4
    assert 0<x[5][0]<x[5][1]<x[5][2]
    b['NVDA'][616]=(200.,5000)
    assert x==features(b,615,1,['c'],K,q,200,n)
def test_fit():
    b,q,K,n=case()
    x=features(b,615,1,['c'],K,q,200,n)
    r=(9,20220102,x,1.5,[2.,3.,4.])
    assert not fit([r]*99,10) and not fit([r]*110,18) and not fit([r]*110,9)
    f=fit([r]*100,10)
    assert np.allclose(predict(f,x,1.5),[2,3,4])
    assert np.allclose(predict(f,x,5)[17],[2,3,4])
    assert np.allclose(predict(f,x,5)[15],[5.5,6.5,7.5])
@pytest.mark.parametrize('veto',[0,4])
@pytest.mark.parametrize('missing',[True,False])
def test_walk(veto,missing):
    b,q,K,n=case();t=Trial();t.refresh(8088)
    r=[20220103,615,1,1,[100],0,0,0,1<<17,[],[10100,100],[60,10000,100],1,veto]
    pick=([8088,r[0],615,1],r,['c'],K,1<<17,[2])
    t.pre(pick,b,K,q,200,n,960)
    assert t.pending[4][:18]==[60]*18
    t.begin((pick,(101,1,.5)))
    for j in range(2,91):
        t.watch(615+j,lambda _:{} if missing and j==16 else q)
    z=t.stats()
    assert z[1][19][1]==-3 and z[1][40][0]==int(not veto)
    assert len(t.hist)==int(not missing) and z[0][0][-1][0][0]==16+int(missing)
def test_main():
    tree=ast.parse(Path("V12.py").read_text(encoding="utf8"))
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=="on_data")
    scope=next(n for n in node.body if isinstance(n,ast.If) and 'self.picks_' in ast.unparse(n.test))
    assert [ast.unparse(x.value.func) for x in scope.body]==['self.ac_.enter','self.trial_.begin']
    assert 'self.trial_.pre(' in ast.unparse(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='origin_'))

def test_news_coverage():
    b,q,K,n=case()
    x=features(b,615,1,['c'],K,q,200,n)
    y=features(b,615,1,['c'],K,q,200,[log(5),log(2),log(2),0,1.,0,0])
    assert np.allclose(y[2],[log(2),log(4),1.,0.])
    hist=[(8,20220102,x,2.,[1.,2.,3.])]*40+[(9,20220503,y,1.,[4.,8.,10.])]*99
    model=fit(hist,10)
    assert 17 not in model
    f=predict(model,y,1.)
    for j in [2,3,6,7,10,11,14,15]:assert f[j]==f[j-2]
    model=fit(hist+hist[-1:],10)
    assert 17 in model
    assert np.allclose(predict(model,y,1.)[17],[4,8,10])
    g=predict(model,x,1.)
    assert g[15]==g[13] and not np.allclose(g[17],[4,8,10])

def test_future_labels_cannot_change_decision():
    b,q,K,n=case()
    x=features(b,615,1,['c'],K,q,200,n)
    hist=[(9,20220102,x,1.,[-1.,4.,2.])]*100
    y=(10,20220202,x,1.,[100.,-50.,7.])
    a=predict(fit(hist,10),x,1.)
    assert a==predict(fit(hist+[y]*500,10),x,1.)
    assert all(choose(p,True)==60 for p in a)
    assert choose(predict(fit(hist+[y]*500,11),x,1.)[0],True)==16

def test_two_leg_cash_vs_early():
    b,q,K,n=case()
    K={'C':101.,'P':99.}
    q={'C':(1.,1.01,1,1),'P':(1.10,1.11,1,1)}
    t=Trial()
    x=features(b,615,4,['C','P'],K,q,200,n)
    t.hist=[(8087,20211203,x,25.,[-5.,-10.,-1.])]*100
    t.refresh(8088)
    r=[20220103,615,4,1,[101,99],0,0,0,1<<17,[],[21200,200],[60,21000,200],1,0]
    pick=([8088,r[0],615,4],r,['C','P'],K,1<<17,[25])
    t.pre(pick,b,K,q,200,n,960)
    assert t.pending[4][:18]==[0]*18
    t.begin((pick,(212,2,1)))
    for j in range(2,91):t.watch(615+j,lambda _:q)
    z=t.stats()
    assert z[1][15][0]==0 and z[1][19][1]==-6 and z[1][19][2]==-12
    assert z[1][40][1]==-6

