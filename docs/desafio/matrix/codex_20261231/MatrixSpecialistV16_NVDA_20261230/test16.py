from mf_signals_v16 import *
def test_control():
    assert all(votes({},None,0,j==0)[0][17]==int(j==0) for j in STEPS)
    assert all(votes({},None,0,j==0)[0][16]==0 for j in STEPS)

def test_derivatives():
    from math import erf,log
    for c in (-1,1):
        k=101;s=100.;minutes=1120;w=.025
        def value(u,v):
            x=log(u/k)/v+v/2
            return c*(u*(1+erf(c*x/sqrt(2)))-k*(1+erf(c*(x-v)/sqrt(2))))*.5
        z=greek(s,k,c,w,minutes)
        g=.002;dw=1e-6
        d=(value(s+g,w)-value(s-g,w))/(2*g)
        gamma=(value(s+g,w)-2*value(s,w)+value(s-g,w))/(g*g)
        v=(value(s,w+dw)-value(s,w-dw))/(2*dw)
        assert np.allclose(z,[s*d,.5*gamma*(.01*s)**2,.01*v*sqrt(minutes/(252*390)),-v*w*7.5/minutes],rtol=1e-5)

def test_causal():
    b={s:{k:(100+k/10000,100,100) for k in range(571,730)} for s in ('NVDA','SMH','QQQ')}
    mids={k:100+k*.1 for k in range(600,620)}
    x=(b,615,1,('c',),{'c':100},{'c':(1.90,2.,2,2)},345,mids)
    y=snap(*x)
    b['NVDA'][616]=(110,50,110);mids[616]=1234
    assert np.isfinite(y).all() and np.allclose(y,snap(*x))
    del mids[603]
    assert np.isnan(snap(*x)[12:16]).all()
    assert np.allclose(y[:12],snap(*x)[:12])

def test_train():
    rng=np.random.default_rng(7)
    h=[(20,20220102+i%12*100,1,rng.normal(size=20),i%2) for i in range(120)]
    md,note=learn(h+[(21,20230102,1,np.zeros(20),1),(11,20000101,1,np.zeros(20),1)],21,0)
    assert note==[120,60,20221202,16] and md[3][2].shape[0]==101
    c,p,near=votes(md,h[1][3],1)
    assert near and np.isfinite(p).all()
    assert np.allclose(p[:8],p[8:16])
    assert not learn(h[:99],21,0)[0]
    assert votes(md,h[1][3],4)[2] is None

def test_windows():
    for fail in [True,False]:
        t=Trial();t.refresh(8088)
        b={s:{k:(100,100,100) for k in range(571,732)} for s in ('NVDA','SMH','QQQ')}
        K={'c':100};q={'c':(1.9,2,1,1)}
        r=[20220106,615,1,1,[100],0,0,0,0,0,[20000,1000],[60,19000,1000],0,0]
        p=([8088,20220106,615,1],r,('c',),{'c':77},1<<17,[1])
        t.pre(p,b,K,q,710,[0]*5,960)
        for j in range(1,91):
            q1={} if fail and j==6 else {'c':(1.5,1.6,2,2)} if j==6 else {'c':(3,3.1,2,2)} if j==30 else q
            t.watch(615+j,lambda legs:q1,b)
            if j==1:t.begin((p,(200,1,5)))
        t.stats()
        assert t.b16[0,17,1]==(0 if fail else 28)
        assert np.allclose(t.b16[0,:17,1],-12)

