from mf_signals_v4 import *
from prep import read
import pytest
def test_learning():
    x=Adjust()
    x.freeze((2024,0))
    for day,p,h,r in [(1,.25,1,.4),(1,.25,1,.6),(2,.5,0,-.1)]:x.add(day,'ATM',p,h,r)
    def f(tag,k='ATM'):return x.evaluate(tag,k,.4,[-.2,.3],100)
    assert f('DOS')==pytest.approx([0,.4,0])
    with pytest.raises(AssertionError):x.freeze((2024,0))
    x.freeze((2024,1))
    assert f('DOS','ITM')==pytest.approx([0,.4,0])
    assert f('REF')==pytest.approx([0,.4,2])
    a=.4+.25/22
    assert f('PRO')==pytest.approx([(.5*a-.2)*100,a,2])
    assert f('PAG')==pytest.approx([(.4*6.5-.6*4.1)*100/21,.4,2])
    assert f('DOS')==pytest.approx([(a*6.5-(1-a)*4.1)*100/21,a,2])
def test_frozen():
    for tag in ('REF','PRO','PAG','DOS','TRES'):
        s=read(tag+'.py')
        assert s.replace(f"MODE='{tag}'","MODE='REF'")==read('REF.py')
        for fn in ('choose','enter','send','on_data','track','record_day','additional','original_ok'):
            p='    def '+fn+'('
            assert s.split(p)[1].split('    def ')[0]==read('ref/AUD.py').split(p)[1].split('    def ')[0]
        assert 'if old[\'pick\'] is not None:return' in s
        assert "MODE=='TRES' and len(choices)<3" in s
