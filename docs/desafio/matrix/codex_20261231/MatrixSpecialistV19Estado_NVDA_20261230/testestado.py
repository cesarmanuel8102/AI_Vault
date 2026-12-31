from mf_signals_estado import *
def mk():
    return Track((8000,20200102,615,1),0,('c',),{'c':1},{'c':100.},225,960,'NVDA')
def simulated(shock):
    p=mk()
    b={'NVDA':{615+i:(100+.001*i+(1 if shock and i>44 else 0),1,1) for i in range(91)}}
    for j in range(91):
        px=2+j*.01+int(shock and j>44)
        p.observe(j,{'c':(px,px+.05,1,1)},b,{})
    return p
def test_rules():
    t=np.arange(16,90)
    v=np.full((len(t),16),np.nan)
    v[:,1]=.1;v[8,1]=0.;v[:,3]=.5
    z=rule(v,t,90)
    assert np.all((np.argmax(z,axis=0)+17)[[0,1,3]]==[60,25,90])
def test_strict_next_and_no_imputed_label():
    a=np.array([[1,0],[1,0],[0,1],[1,1]],bool)
    ix,yy=labels(a,np.array([1,0,1,1],bool),np.array([120,90,90,140]),100)
    assert list(ix)==[0,2] and np.allclose(yy,[[-.3,-.3],[.5,.5]])
def test_no_future():
    p=simulated(False);r=simulated(True)
    model={i:{m:({0:(np.zeros(len(cols(m))),np.ones(len(cols(m))))},np.full(len(cols(m))+1,.001)) for m in range(16)} for i in (0,1)}
    p.path(model);r.path(model)
    for i in range(2):
        assert np.isfinite(p.rows[i]).all()
        assert np.array_equal(p.rows[i][:29],r.rows[i][:29])
        assert np.array_equal(p.val[i][:29],r.val[i][:29])
        assert np.array_equal(p.sell[i][:29],r.sell[i][:29])
        assert not np.array_equal(p.rows[i][29:],r.rows[i][29:])
def test_training():
    rng=np.random.default_rng(1986)
    h=[(10,20220403,k,rng.normal(size=(l%20+1,17)),rng.normal(size=(l%20+1,16))) for k in range(3) for l in range(108)]
    m,_=fit(h,18)
    assert len(m)==16 and not fit(h[:99],18)[0]
    assert not fit(h,19)[0]
    alt=fit(h+[(q,d,k,x,-y) for _,d,k,x,y in h for q in (9,18,19)],18)[0]
    assert np.array_equal(forecast(m,h[4][3]),forecast(alt,h[4][3]))
    short=fit(h[:199],18)[0]
    assert np.allclose(short[0][0][0][0],short[4][0][0][0])
def test_equal_weight():
    rng=np.random.default_rng(1234)
    h=[(10,20220403,0,rng.normal(size=(1,17)),rng.normal(size=(1,16))) for l in range(108)]
    alt=h[1:]+[(q,d,k,np.repeat(x,21,axis=0),np.repeat(y,21,axis=0)) for q,d,k,x,y in h[:1]]
    assert np.allclose(forecast(fit(h,18)[0],h[0][3]),forecast(fit(alt,18)[0],h[0][3]))
def test_books():
    t=Trial();t.refresh(8001);p=simulated(False);t.finish19(p)
    t.records16.append([p.date,p.t,1,0,[100],list(p.asks.values()),[None,p.first(45),p.first(60),p.first(75)],[0]*4])
    t.accounts19()
    assert t.b19[0,5,1]==52 and t.b19[0,17,1]==82
    assert t.trial19[0][9][1]==-90
    assert t.b19[1,5,1]==47 and len(t.hist19[0])==1
def test_gap():
    p=simulated(False);del p.bids[60]
    assert p.first(60)[0]==61
    t=Trial();t.refresh(8001);t.finish19(p)
    assert len(t.hist19[0][0][3])==72

def test_start():
    a=Trial();p=mk()
    a.scan=((8000,20220101,615,1),None,('c',),{'c':1},p.K,225,960);a.group=1
    data={'AMD':({'c':2},{'c':102},102,225,[102],3)}
    q={'c':(1.25,1.28,1,1)}
    a.start19({'AMD':{615:(102,1,1)},'NVDA':{615:(100,1,1)}},q,3,data,lambda legs:q)
    assert len(a.open19)==2
def test_normalization():
    x=np.ones((2,17));m={0:({0:(np.zeros(8),np.ones(8)),1:(np.ones(8),np.ones(8))},np.ones(9))}
    assert forecast(m,x)[0,0]==9 and forecast(m,x,1)[0,0]==1 and np.isnan(forecast(m,x,2)[0,0])

def test_full_quarter():
    t=Trial()
    t.refresh(8000)
    for k in range(103):
        p=simulated(False);p.date+=k;p.group=1
        t.finish19(p)
    t.refresh(8001)
    assert len(t.mod19[0])==16
    p=simulated(False);t.finish19(p)
    assert t.t19[0,0,5,0]==1 and t.t19[0,0,5,1]==73
    assert p.sell[0][-1].all()

