import mf_signals_v14 as T
import numpy as np
def test_select():
    ch=[0]+[-1]*7
    T.decide(ch,[0,1,-1,-1],0);T.decide(ch,[1,-1,2,1],1);T.decide(ch,[1,1,1,1],2)
    assert ch==[0,1,0,0,-1,1,-1,1]
def test_balanced():
    h=[(1,i,[([0.]*24,1)]*(16 if i%2 else 1),[]) for i in range(100)]
    h[0][2][0]=([0.]*24,-99.)
    assert T.fit14(h[:-1],0) is None
    assert np.allclose(T.score14(T.fit14(h,0),[0.]*24),0)
def test_exit():
    tape={i:[100+i,3] for i in range(1,60)}
    e=[110,10,1]
    x=T.late(0,e,tape)
    tape[60]=[1000,100];assert x==T.late(0,e,tape)
    del tape[35];assert T.late(0,e,tape) is None
def test_cycle():
    t=T.Trial();t.refresh(8088)
    b={s:{k:(100,100,100) for k in range(571,732)} for s in ('NVDA','SMH')}
    K={'c':100};q={'c':(1.9,2,1,1)}
    r=[20220106,615,1,1,[100],0,0,0,0,0,[20000,1000],[60,19000,1000],0,0]
    p=([8088,20220106,615,1],r,('c',),{'c':1},1<<17,[1])
    t.pre(p,b,K,q,710,[0]*5,960)
    for j in range(1,91):
        t.watch(615+j,lambda legs:q,b)
        if j==1:t.begin((p,(200,1,5)))
    assert len(t.stats()[0])==1
    assert np.allclose(t.b14[:,:3],[1,-12,-24])
    assert len(t.archive[0][2])==len(t.archive[0][3])==16
    assert t.b14[0][6]==-12

