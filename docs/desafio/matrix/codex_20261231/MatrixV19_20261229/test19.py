from mf_signals_v19 import *
from types import SimpleNamespace as NS
def rows():
    return [dict(rank=i,sec=1+i,cs=[0]*i,d=1,name=t,tag=1,e=1,alarm=0,tr={'b':dict(a=50,score=10-i,deep=True)}) for i,t in enumerate(['AAA','NVDA','BBB','CCC'])]
def picks(m,r=None,ex=0,used=0,past=set(),extra=False,cap=300):
    return ''.join(str(v['rank']) for v,k in select(rows() if r is None else r,m,ex,used,past,extra,cap))
def test_references():
    assert picks(-1)=='0' and picks(0)=='01' and picks(1)=='0123' and picks(1,ex=1)=='023'
def test_priority():
    r=rows();r[0]['alarm']=1
    assert not picks(15,r)
    assert not picks(15,past={'AAA'})
    assert picks(1,past={'BBB'})=='013'
    r=rows();r[1]['tag']=0;r[1]['tr']['w']=r[1]['tr']['b']
    assert picks(1,r)=='023'
def test_sector():
    r=rows();r[1]['sec']=1;r[3]['cs'][2]=-700000
    assert picks(3,r)=='02'
    r[3]['cs'][2]=-699999
    assert picks(3,r)=='023'
    r[3]['sec']=0
    assert picks(3,r)=='02'
def test_h3():
    r=rows();r[1]['tr']['b']['score']=11
    assert picks(4,r)=='011'
    r[1]['tr']['b']['deep']=False
    assert picks(4,r)=='01'
    assert picks(15,extra=True)=='0123'
    assert picks(15,used=101)=='012' and picks(15,used=100)=='0123'
    assert picks(15,used=50)=='01230'
def test_missing_dates():
    x=rows()[0];x['b']={'dates':None}
    assert pairwise(x,x)>700000
def test_delay():
    st=Study()
    fake=NS(shot=lambda *_:[60,62,1],portfolio={'ABC':NS(quantity=2)})
    r=dict(s='ABC',b={},sent=0)
    v=dict(t=632,target=658,out=[])
    st.watch(fake,NS(quote_bars={'ABC':NS(last_bid_size=1)}),r,'b',v,658,None)
    assert v['out']==[[60,2,658,0]]
    fake.shot=lambda *_:[46,50,1]
    st.watch(fake,NS(quote_bars={'ABC':NS(last_bid_size=2)}),r,'b',v,659,None)
    assert v['out'][1]==[46,4,659,1]
def test_constant():
    x={'b':{'dates':list(range(21)),'past13':[3.0]*21}}
    assert pairwise(x,x)>700000

