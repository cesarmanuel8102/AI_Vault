from mf_signals_v18 import *
def cand(s='A',n=100,d=1,tag=1):
 return dict(name=s,tr={k:{'a':n} for k in 'bw'},e=1,d=d,tag=tag,alarm=0,align=False,r4=9,r15=9,reg=(9,-1,-1))
def test_rehab():
 a=cand();a['alarm']=1
 assert allowed(a,-1) and not allowed(a,0) and not allowed(a,1)
 a.update(align=True,r4=-1,r15=-1)
 assert allowed(a,1) and not allowed(a,3)
def test_breadth():
 a=cand();a.update(reg=(-1,5,6))
 assert not allowed(a,4)
 a.update(reg=(-1,6,5))
 assert allowed(a,4)
 a.update(d=-1,reg=(1,6,5))
 assert not allowed(a,4)
def test_structure():
 r=cand()
 bars={k:(1,1,90 if k==631 else 95,1,100) for k in range(571,632)}
 prev=[(i,40,40) for i in range(767,961)]
 structure(r,bars,prev)
 assert r['r4']==r['r15']==-1 and not allowed(r,2)
 structure(r,bars,prev[1:])
 assert allowed(r,2)
def test_cap():
 a=cand();b=cand('B',150)
 assert len(select(a,b,15,0,250))==2 and len(select(a,b,15,0,249))==1
 b.update(tag=0)
 assert len(select(a,b,15,0,250))==1
 a.update(tag=0)
 assert len(select(a,b,15,0,250))==2
 a['e']=0
 assert not select(a,b,15,0,250)
def test_nvda():
 a=cand('NVDA');b=cand('B',110)
 assert not select(a,b,8,1,300) and len(select(b,a,8,1,300))==1
 assert len(select(b,a,0,0,300))==1 and len(select(b,a,-1,0,300))==1
def test_no_promotion():
 a=cand();b=cand('B')
 a['alarm']=1
 assert not select(a,b,8,0,250)
 a['tr']={}
 assert not select(a,b,15,0,250)

