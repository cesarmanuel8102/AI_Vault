import pytest
from mf_signals_v11 import *
@pytest.mark.parametrize("p,k,x,y,vol,r",[
([-2,-3,-4],1,0,10,[2,1,3,2],[1,1,1]),
([-2,-3,-3],2,-1,10,[1,1,3,2],[0,0,0]),
([None,-3,-4],4,-5,10,[1,0,None,1],[None,0,None]),
([2,1,0],4,4,10,[2,1,1,2],[0,1,0]),
([0,-1,-2],1,None,10,[2,1,0,0],[0,None,0])])
def test_e(p,k,x,y,vol,r):assert early(p,k,x,y,vol)==r
def test_late():
    u=list(range(30))
    assert extend(u,True)==1 and extend(u,False)==None
    u[-1]=20
    assert extend(u,True)==0
    u[-2]=None
    assert extend(u,True)==None
def test_vol():
    b={t:(100,) for t in range(16)}
    assert realized(b,15)==0 and realized(b,16) is None
@pytest.mark.parametrize("mask",[0,1,2,4,8,15])
def test_priority(mask):
    z=[1,1,1,1]
    assert horizon(mask,z,True)==(16 if mask&7 else 90 if mask&8 else 60)
    assert horizon(mask,[None]*4,True)==60 and horizon(17,z,False)==60
@pytest.mark.parametrize("veto",[0,4])
def test_ledger(veto):
    r=[20221004,615,1,1,[100],0,0,0,1<<17,[],[10100,100],[60,8000,100],1,veto]
    t=Trial()
    tr=[0,r[0],615,1]
    t.begin(((tr,r,['c'],{'c':'leg'},1<<17,None),(101,1,.5)),(None,{}, {},400,0),10,960)
    b={a:(100,) for a in range(600,710)}
    for i in range(2,91):
        def quotes(legs):
            v=0.80 if i==60 else (1.50 if i==90 else 0.90)
            return {'c':(v,v+.01,1,1)} if i!=16 else {}
        t.watch(615+i,quotes,b)
    rows,stats=t.stats()
    assert stats[0][1]==-23 and stats[2][1]==-13 and stats[2][-1]==1
    assert stats[17][1]==47 and stats[18][0]==int(not veto)
    assert rows[0][-1][0][0]==17

def test_main_wiring():
    import ast
    from pathlib import Path
    tree=ast.parse(Path("V11R.py").read_text(encoding="utf8"))
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=="on_data")
    scope=next(n for n in node.body if isinstance(n,ast.If) and 'self.picks_' in ast.unparse(n.test))
    assert [ast.unparse(x.value.func) for x in scope.body]==['self.ac_.enter','self.trial_.begin']
    assert len([n for n in ast.walk(node) if isinstance(n,ast.Call) and ast.unparse(n.func)=='self.trial_.begin'])==1

