from mf_signals_v15 import *
def test():
    b={i:(101,99,100,50,100) for i in range(618,638)}
    for i in range(633,636):b[i]=(101,99,100+(i-632)*.2,50,100)
    assert stage(b,635,100,1)==(1,1) and stage(b,635,100,-1)==(0,0)
    assert stage(b,637,100,1)==(0,0)
    b[634]=(101,99,99,50,100)
    assert stage(b,635,100,1)==(1,0)
    del b[634]
    assert stage(b,635,100,1)==(-1,-1)
    h=[(i/1000,1-2*(i%2),12.) for i in range(20)]
    assert regimes(h[:19],.01,-1)==[None]*3 and regimes(h,.01,+1)==[12.]*3
    r=dict(S=0,pred=[[1]*3,[-5]*3],trade={636:dict(a=35),637:dict(a=36),638:dict(a=34)},cond={636:(1,1),638:(0,0)})
    assert route(15,r,0)==638 and not route(15,r,1) and route(0,r,0)==0 and route(4,r,0)==636
    assert route(20,r,0)==638
    r['trade'][637]['a']=30
    assert route(15,r,0)==637
    r['trade'][637]['a']=35;r['trade'][638]['a']=35
    assert not route(15,r,0)
    r['S']=1
    for i in range(16):
        assert route(i,r,0)==632
        assert route(i,r,1)==(0 if i&1 else 632)
    print('OK')
if __name__=='__main__':test()
