from test14 import T,np

def test_noncausal_future_changes_nothing():
    b={s:{k:(100.+k/500,100+k,100) for k in range(580,720)} for s in ('NVDA','SMH')}
    q={'c':(1.9,2.,1,1)};args=(615,1,('c',),{'c':100},q,345)
    z=T.feature(b,*args)
    assert len(z)==24
    for h in b.values():
        for k in range(616,720):h[k]=(1,10000000,1)
    assert T.feature(b,*args)==z
    del b['NVDA'][614]
    assert T.feature(b,*args) is None

def test_first_fill_only_and_late_liquidation():
    t=T.Trial();t.refresh(8088)
    b={s:{k:(100,100,100) for k in range(571,732)} for s in ('NVDA','SMH')}
    K={'c':100};q={'c':(1.9,2,1,1)}
    r=[20220106,615,1,1,[100],0,0,0,0,0,[20000,1000],[61,19000,1000],0,0]
    p=([8088,20220106,615,1],r,('c',),{'c':1},1<<17,[1])
    t.pre(p,b,K,q,710,[0]*5,960)
    t.ch=[0,1,-1,3,0,0,0,0]
    for j in range(1,91):
        t.watch(615+j,lambda legs:{} if j in (2,60,63) else q,b)
        if j==1:t.begin((p,(200,1,5)))
    assert list(t.b14[:4,0])==[1,0,0,1]
    assert list(t.b14[:4,7])==[1,0,0,1]
    assert len(t.archive[0][2])==12 # j=0,3 miss exit, j=1 misses entry, j=2 misses decision quote
    assert not t.archive[0][3]

def test_quarter_purge():
    t=T.Trial()
    t.archive=[(j,j,[],[]) for j in range(30)]
    t.refresh(25)
    assert [r[0] for r in t.archive]==list(range(17,25))

def test_interactions_design():
    a=np.arange(1,25,dtype=float)
    assert list(T.interact(a))==[17*20,18*17,19*4,5*6]
    rng=np.random.default_rng(5)
    hist=[(0,j,[(rng.normal(size=24).tolist(),j)],[]) for j in range(101)]
    x=T.fit14(hist,0)
    assert (x[-1][0,8:]==0).all() and (x[-1][1,8:24]==0).all() and (x[-1][2,24:]==0).all()

