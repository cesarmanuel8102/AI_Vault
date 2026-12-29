from prep import *
from mf_signals_probe import *
import pytest
def test_gates():
    assert keep('CTRL',{})
    assert not keep('RV',{})
    assert not keep('RV',dict(RV=121,cost=121))
    assert keep('HIST',dict(RV=0,HIST=122,cost=121))
    assert not keep('RV',dict(RV=0,HIST=122,cost=121))
def test_folded():
    assert folded(0,1)==pytest.approx(math.sqrt(2/math.pi))
    assert folded(-3,0)==3
    assert folded(2,3)==folded(-2,3)
    assert forecast(101,100,60,[100]*13,.01)[0]==100
    assert forecast(100,100,60,[100]*12,.01)[0] is None
    assert forecast(100,100,60,[100,101]*6+[100],.01)[0]>forecast(100,100,30,[100,101]*6+[100],.01)[0]
def test_unchanged():
    for tag in ['CTRL','RV','HIST']:
        s=read(tag+'.py')
        assert s.replace(f"VAR='{tag}'","VAR='CTRL'")==read('CTRL.py')
        for f in ['send','enter','record_day','observe_exits','choose','begin_probes','inspect_more','track']:
            key='    def '+f+'('
            assert s.split(key)[1].split('    def ')[0]==read('ref/TRES.py').split(key)[1].split('    def ')[0]
def test_isolation():
    class Stub:
        def subscribe(self,s):return True
    class Obj:pass
    same,other=Obj(),Obj()
    same.id=Obj();same.id.strike_price=101
    b=dict(d=1,pool={'ATM':dict(legs={same:1})})
    bind(Stub(),b,{(-1,0,101000):other})
    assert b['pair']==(same,other) and b['pool']=={'ATM':dict(legs={same:1})}

