from mf_signals_v19 import *
def track(t=615):
    return Track((8080,20220101,t,1),0,('c',),{'c':1},{'c':100.},225,960,'NVDA')

def test_horizons():
    assert track(855).allowed==[1,2] and track().allowed==[1,2,3]
    v=np.zeros((3,17));v[0,1]=v[1,1]=.04;v[2,1]=1.
    assert choose(v,[1,2])[1]==1 and choose(v,[1,2,3])[1]==3
    assert choose(v,[1,2])[20]==0 and choose(v,[1,2])[17]==0
    assert choose(np.full((3,17),np.nan),[1])[1]==0
def test_training():
    r=np.random.default_rng(1900)
    h=[(10,20220403,k,r.normal(size=16),r.normal()) for k in range(3) for i in range(108)]
    a,b=fit(h,18)
    assert len(a)==17
    cc=fit(h+[(q,d,k,x,-y) for _,d,k,x,y in h for q in (9,18,19)],18)[0]
    x=h[0][3].copy()
    assert np.array_equal(forecast(a,x),forecast(cc,x))
    assert not fit(h,19)[0]
    u=fit(h[:151],18)[0]
    assert u[1] is u[5] and 16 not in u
    x[10]=np.nan;f=forecast(a,x)
    assert np.isfinite(f[5]) and np.isnan(f[7])
def test_mark():
    p=track();b={'NVDA':{615+i:(100+.01*i,1,1) for i in range(121)}}
    for j in range(60):
        bid=2.18 if j==6 else 2.25 if j==59 else 2.0
        p.observe(j,{'c':(bid,bid+.05,1,1)},b,{(0,h):{} for h in p.allowed})
    assert p.win==[True,False] and p.actions[0][20]==3 and not any(p.actions[1])
    assert np.isfinite(p.x[0,3]).all()
    assert p.x[0,3][14]==0 and p.x[0,3][9]==0
    assert np.isclose(p.x[0,1][13]*4,p.x[0,3][13])
    assert np.isclose(p.x[0,1][7],.18/2.025)
    before=p.x[0,1].copy()
    p.observe(60,{'c':(4.,4.10,1,1)},b,{})
    assert np.array_equal(before,p.x[0,1])
def test_missing_59():
    p=track()
    p.asks[1]=[20500,300];p.mid=20350
    p.decide({},{});assert not any(p.actions[0])
def test_daily_position_block():
    t=Trial();t.refresh(8000)
    for tm in (615,735):
        p=track(tm);p.asks={1:[21000,100],6:[22200,100]}
        p.bids={59:[23000,100],60:[23500,300],75:[24000,200],90:[24200,200],122:[23800,300]}
        p.actions=[[3]*17+[0,1,2,3] for i in range(2)]
        p.win=[True,True]
        t.closed19[p.date,tm]=p
        t.records16.append([p.date,tm,1,0,[100],list(p.asks.values()),[None,p.first(45),p.first(60),p.first(75)],[0]*4])
    t.accounts19()
    assert t.b19[0,1,9]==1 and t.b19[0,1,0]==1 and t.b19[0,1,1]==26
    assert t.b19[1,1,9]==0 and t.b19[1,1,0]==2 and t.b19[0,17,0]==2
def test_outside():
    a=Trial();p=track()
    a.scan=((8000,20220101,615,1),None,('c',),{'c':1},p.K,225,960);a.group=1
    data={'AMD':({'c':2},{'c':102},102,225,[102],3)}
    q={'c':(1.25,1.28,1,1)}
    a.start19({'AMD':{615:(102,1,1)}},q,3,data,lambda legs:q)
    assert len(a.open19)==2

