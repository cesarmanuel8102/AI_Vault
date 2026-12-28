from mf_signals_model import *
def sample():
    t=Trial('EXT')
    t.freeze((2024,0))
    b=dict(k='ABC',group='A',vol=.01,x=.5,trend=.6,gap=.001,d=1)
    q=[98,100,20]
    for i in range(40):
        net=t.add(b,'ATM',q,q,[1132,122 if i%2 else 42,124 if i%2 else 44])
        assert net==(20 if i%2 else -60)
    return t,b,q
def test_costs_and_tail():
    t,b,q=sample()
    t.mode='COL'
    assert t.forecast(b,'ATM',q) is None
    t.freeze((2024,1))
    y=t.forecast(b,'ATM',q)
    assert np.allclose(y,[40,-20,.5,.5,.5,.5])
    assert not t.keep(y)
    assert not t.keep([40,9,.5,.51,.5,.5])
    assert t.keep([40,9,.5,.49,.5,.5])
def test_prevents_leakage():
    t,b,q=sample()
    import pytest
    with pytest.raises(AssertionError):t.freeze((2024,0))
    t.freeze((2024,1))
    assert t.forecast(b,'ATM',q) is None
    assert t.forecast(dict(b,k='XYZ'),'ATM',q,True) is None
    assert t.forecast(dict(b,k='XYZ'),'ATM',q)[0]==40
    assert t.forecast(dict(b,group='F'),'ATM',q,True)[0]==40
    t.add(b,'ATM',q,q,[1132,50,54])
    assert t.forecast(dict(b,k='DEF'),'ATM',q)[0]==40
def test_control_and_mode():
    from prep import read
    original=read('ref/AUD.py')
    for k in ['EV','COL','ESC','EXT']:
        s=read(k+'.py')
        assert s.replace(f"MODE='{k}'","MODE='EV'").replace(",int(net<=-q[1]/2) if b['ok'] and e else '-'",'')==read('EV.py')
        for fname in ['choose','original_ok','enter','send','observe_exits','on_data','track']:
            a='    def '+fname+'('
            assert original.split(a)[1].split('    def ')[0]==s.split(a)[1].split('    def ')[0]
        assert 'if not liquid(h,u[1]-u[0])' in s
        assert 'if old[\'pick\'] is not None:return' in s
