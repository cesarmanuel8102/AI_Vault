from mf_signals_v14 import *
from prep import *
def test():
    assert len(paths(1,0,0))==19 and not any(paths(1,7,1))
    for n in range(8):
        for e in (-1,0,1):
            p=paths(0,n,e)
            assert p[0]==0 and p[1]==-1 and p[2]==(0 if n%2 else -1) and p[9]==(1 if e==1 else -1)
            assert p[16]==(0 if bin(n).count('1')>=2 else 1 if n and e==1 else -1)
    past=[(i,'AMD' if i<4 else 'NVDA',[1.,1.,1.],i) for i in range(5)]
    assert nn(past,5,[1.,1.,1.],0)==(10,5)
    assert nn(past,5,[1.,1.,1.],1)==(None,4)
    try:nn(past,4,[1.,1.,1.],0)
    except AssertionError:pass
    else:raise AssertionError
    b={m:(102,98,101,10,100) for m in range(618,638)}
    assert confirms(b,1,100)==1 and confirms(b,-1,100)==0
    b[637]=(101,98,99,10,100)
    assert confirms(b,-1,100)==1
    del b[636]
    assert confirms(b,-1,100)==-1
    assert revalue([20260101,'AMD',1,1000000,100000,100,102,329,200000,0,0])>0
    assert revalue([20260101,'AMD',-1,1000000,100000,100,102,329,200000,0,0])>0
    assert revalue([20260101,'AMD',1,1000000,100000,100,102,329,50,0,0])<0
    assert 'hm<=1037:self.study.bar' in read('V14.py')
    print('OK')
if __name__=='__main__':test()
