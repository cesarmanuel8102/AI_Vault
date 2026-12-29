from mf_signals_v12 import *
assert not extend([(108,220,8),(109,222,9),(110,224,10)],100)
assert extend([(108,220,8),(109,222,9),(111,226,10)],100)
assert not extend([(108,220,8),None,(111,226,10)],100)
assert not extend([(108,220,8),(109,222,11),(111,226,10)],100)
assert p75(list(range(19)))==float('inf') and p75(list(range(21)))==15.25
a=dict(name='NVDA',p=[9,10],big=[1,0],two=True,ok=True,fast=[1,0],d=True)
b=dict(name='SPY',p=[5,-1],big=[0,0],two=False,ok=True,fast=[0,1],d=False)
assert pick([a,b],0)==a and pick([a,b],1)==b
assert qty(a,0,15)==2 and qty(b,1,15)==0 and qty(b,1,1)==1
assert path(a,0,15)=='F' and path(a,0,8)=='T' and path(a,0,0)=='H'
a['seq']=[(660,10,3,1),(661,8,6,1),(662,-1,6,6)]
a['H']=660
assert [z[1] for z in exits(a,'H')]==[10,8,8,-1]
a['ok']=False
assert qty(a,0,15)==0
for mod in [ent,ten]:
    assert hasattr(mod,'features')
print('OK V12, no replacement, ex NVDA, size, rolling threshold, acceleration, partial fills, priority')

