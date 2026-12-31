import pytest
from mf_signals_v13 import *
@pytest.mark.parametrize("mask,v,accept",[(0,[None]*4,True),(15,[1,1,1,0],False),(15,[1,1,0,1],True),(15,[1,1,1,None],True),(4,[0,0,1,1],False),(4,[1,1,0,1],True),(3,[1,0,0,0],True),(1,[1,None,None,None],False)])
def test_votes(mask,v,accept):
    assert decide(mask,v)==accept
def test_weight_and_prior():
    x=[[0]]*100
    assert prob(logistic(x,[1]*25+[0]*75,[6]*25+[1]*75),[0])==pytest.approx(2/3)
    assert logistic(x[:99],[0]*99) is None
    hist=[(8,20200501,1,300,200,[1],[2],[3],1,[4],0)]*25+[(8,20200601,1,-100,200,[1],[2],[3],0,[4],1)]*75
    assert fit(hist,8)[1][1]==0 and fit(hist,17)[1][1]==0
    f,log=fit(hist,16)
    assert f['C',1]==.25 and nearby(f['D',1],[3])==(25,.25)
    assert nearby(f['S',1],[4])==(5,.75) and f['D',2] is None
@pytest.mark.parametrize("net,v",[(10,1),(0,0),(-1,0),(None,None)])
def test_label(net,v):
    assert label([net]+[-2]*15,True)==v
    assert label([1]+[2]*7+[1]*8,False)==0
@pytest.mark.parametrize("missing",[0,5,59,63])
def test_clock(missing):
    t=Trial();t.refresh(8088)
    b={k:{i:(100.,101) for i in range(590,710)} for k in ['NVDA','SMH','QQQ','SPY']}
    q={'c':(1.,1.01,1,1)};K={'c':100.}
    r=[20220103,615,1,1,[100],0,0,0,1<<17,[],[10100,100],[60,16000,100],1,0]
    pick=([8088,r[0],615,1,0,101.,1.],r,['c'],K,1<<17,[2])
    t.pre(pick,b,K,q,200,[0,0,0,0,1,0,0],960,[.6]*403)
    assert t.bits==65535
    t.begin((pick,(101,1,.5)))
    for i in range(2,91):
        def quotes(_):return {} if i==missing else {'c':(1+i/100,1.01+i/100,1,1)}
        t.watch(615+i,quotes,b)
    z=t.stats()
    assert z[1][15][1]==57 and z[1][31][1]==57
    rr=z[0][0]
    assert rr[10][0]==5700 and rr[11][1]==5800
    assert rr[10][1]==(None if missing==2 else 5600)
    assert (rr[13] is None)==(missing==59)
    assert z[3].get('entry_grid',0)==int(missing not in [5,63])
    assert z[3].get('exit_grid',0)==int(missing!=63)
    if missing==5:assert rr[10][4:6]==[None,None]
def test_same_engine():
    from pathlib import Path
    v=Path('V13.py').read_text(encoding='utf8')
    assert Path('ANT.py').read_text(encoding='utf8')==v.replace('set_start_date(2020','set_start_date(2017').replace('set_end_date(2026,12,28','set_end_date(2021,12,31').replace('day.year>=2022','day.year>=2019').replace('SpecialistThirteen','SpecialistEarlier')

def test_delayed_sale_after_diagnostic_grid():
    t=Trial();t.refresh(8088)
    b={k:{i:(100.,101) for i in range(590,710)} for k in ['NVDA','SMH','QQQ','SPY']}
    q={'c':(1.,1.01,1,1)};K={'c':100.}
    r=[20220103,615,1,1,[100],0,0,0,1<<17,[],[10100,100],None,1,0]
    pick=([8088,r[0],615,1,0,101.,1.],r,['c'],K,1<<17,[2])
    t.pre(pick,b,K,q,200,[0,0,0,0,1,0,0],960,[.6]*403)
    t.begin((pick,(101,1,.5)))
    for i in range(2,91):
        if i==76:r[11]=[76,10000,100]
        t.watch(615+i,lambda _:({} if 60<=i<=75 else q),b)
        if i==75:assert not t.result
    assert not t.past and not t.hist
    assert t.b13[0][7]==1 and t.b13[0][1]==-3
    assert not any(t.result[0][10]) and not any(t.result[0][11])
def test_future_data_excluded():
    hist=[(8,20200501,1,300,200,[1],[2],[3],1,[4],0)]*25+[(8,20200601,1,-100,200,[1],[2],[3],0,[4],1)]*75
    fut=[(9,20200803,1,-9999,200,[1],[2],[3],0,[4],0)]*200
    a=fit(hist,9)[0];b=fit(hist+fut,9)[0]
    assert prob(a['B'],[1])==prob(b['B'],[1]) and prob(a['C'],[2])==prob(b['C'],[2])
    for k in ['D','S']:assert nearby(a[k,1],[3])==nearby(b[k,1],[3])

