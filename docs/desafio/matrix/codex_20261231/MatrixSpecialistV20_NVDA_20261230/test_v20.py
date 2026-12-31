import pytest
from mf_signals_exit import detectors,targets,trade,orient
def setup():
    s={i:(100,200,210) for i in range(91)}
    return s

def test_orient():
    assert orient(1,102,[100])==102 and orient(2,102,[100])==-102
    assert orient(4,98,[105,95])==orient(4,102,[105,95])==2

def test_confirm():
    s=setup()
    s[15]=s[16]=(99,190,200)
    assert detectors(s,16)==9 and targets(s,90)[9]==17
    assert targets(s,90)[1]==17 and targets(s,90)[2]==90

def test_divergence():
    s=setup();s[16]=(101,190,200)
    assert detectors(s,16)==12
    s[16]=(101,180,201)
    assert detectors(s,16)==8

def test_state():
    s=setup();s[11]=(102,220,240);s[16]=(100,210,260)
    assert detectors(s,16)==2
    s[16]=(101,210,260)
    assert detectors(s,16)==0

def test_same_detector():
    s=setup();s[15]=(99,195,205);s[16]=(101,190,200)
    assert targets(s,90)[13]==90 and targets(s,90)[8]==17
    s[15]=None
    assert targets(s,90)[8]==90
    assert targets(setup(),65)[4]==65

def test_no_future():
    s=setup();s[16]=(99,190,200)
    assert targets(s,90)[1]==17
    s[17]=(150,800,880)
    assert targets(s,90)[1]==17

def test_cost_late():
    s=setup();s[17]=None
    assert trade(s,1,17,2)==(18,-1400,-2800)
    s[1]=None
    assert trade(s,1,17,2)==None

def test_fail_closed():
    s=setup()
    with pytest.raises(ValueError):trade(s,1,91,1)

