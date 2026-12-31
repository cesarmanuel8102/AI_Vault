import itertools
from mf_signals_v17 import NAMES,routes,Study,stage
from auditar17 import plan,summary
from types import SimpleNamespace
import pandas as pd

def test_selector():
    for d,tag,alarm,e,persist,back in itertools.product([-1,1],[0,1,8,31],[0,1],[-1,0,1],[0,1],[0,1]):
        if not tag and e!=1:continue
        assert dict(zip(NAMES,routes(d,tag,alarm,e,persist,back)))==plan(bool(tag),d==1,alarm,e,persist,back)

def test_falla32():
    for u in (0,1):
        x=Study(u)
        x.r={'b':{'actual':None},'tr':{}}
        for t in [1032,1033,1037,1038]:
            x.step(SimpleNamespace(assess=True,signal=[1]),None,t,None)
            assert not x.r['tr'] and x.sent is None
def test_no_retroactive_exit():
    x=Study(1); calls=[]
    v=dict(t=632,ref=100,d=-1,target=692,s='p',a=40,w=1)
    x.r=dict(tr=dict(i=v),b=dict(vol=.01))
    q=SimpleNamespace(shot=lambda *args:calls.append('q') or ([35,37] if len(calls)==2 else None))
    x.watch(q,None,633,99)
    assert not calls and v['target']==634
    x.watch(q,None,634,99)
    assert 'end' not in v
    x.watch(q,None,635,99)
    assert v['end']==[40,35,3,635,1]
def test_dd():
    x=pd.DataFrame(dict(trade=[1,0,1,1],neto=[-100,0,30,-70],estres=[-102,0,28,-72],S=[1,1,0,1],demora=[0,0,1,0]))
    r=summary(x)
    assert r['dd']==-140 and r['peor']==-100 and r['n']==3 and r['retrasos']==1 and r['dd_pct']==-1.4
def test_stage():
    bars={i:(10,8,9,20,9) for i in range(618,638)}
    bars[637]=(12,9,11,20,9)
    assert stage(bars,637,10,1)[0]==1
    assert stage(bars,637,10,-1)[0]==0
    del bars[636]
    assert stage(bars,637,10,1)[0]==-1

