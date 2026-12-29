from mf_signals_v13 import *
from prep import *
from types import SimpleNamespace
def test():
    assert scanner(list(range(5,26)),1)&1 and scanner(list(range(25,4,-1)),-1)&1
    assert scanner([10]*21,1)==0 and scanner([10]*21,-1)==0
    assert scanner([10]*19+[9,11],1)&4
    bars={m:(101,99,100,10) for m in range(571,631)}
    assert orb(bars,1)==0
    bars[590]=(102,100,102,34)
    assert orb(bars,1)==1 and orb(bars,-1)==0
    bars[590]=(102,100,102,35)
    bars[630]=(100,97,98,35)
    assert orb(bars,1)==orb(bars,-1)==2
    del bars[572]
    assert orb(bars,1)==-1
    assert touch(1,100,.02,101,99)==touch(-1,100,.02,101,99)==-1
    assert touch(1,100,.02,101,100)==touch(-1,100,.02,100,99)==1
    assert not memory([4,10,1]) and memory([5,10,1]) and not memory([5,0,1])
    a=dict(name='AMD',features=[[0,1,0]]*2,p=[1,2],own=[0]*3,fam=[[0]*3]*2,orb=2)
    b=dict(a,name='NVDA',features=[[1,0,1]]*2,p=[-1,-1])
    pp=plans([a,b],0,a)
    assert len(pp)==22 and pp[9] is b and pp[2] is a and pp[18] is None and pp[11] is a and pp[17] is b
    assert plans([a,b],1,a)[9] is a
    q=SimpleNamespace(c=Counter(sessions=100))
    s=Study()
    s.entry.pre=s.entry.follow=lambda *args:None
    s.past=[(39,'x',0,1),(40,'y',0,1),(41,'z',0,1)]
    s.batch=[dict(b={'k':'A'},touch=1,real=[42]),dict(b={'k':'B'},touch=1,gap13=True,real=[999])]
    s.step(q,None,1259,None,None,None)
    assert s.past==[(41,'z',0,1),(100,'A',42,1)]
    assert len(read('V13.py'))<32000 and len(read('mf_signals_v13.py'))<32000
    print('OK')
if __name__=='__main__':test()
