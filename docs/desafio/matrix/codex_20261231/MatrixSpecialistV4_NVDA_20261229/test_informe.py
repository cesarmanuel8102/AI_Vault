from pathlib import Path
import numpy as np,pandas as pd
def test_emision():
    import mf_signals_v4 as W
    import hashlib
    from types import SimpleNamespace
    from collections import Counter
    code=Path('V4R.py').read_text(encoding='utf-8-sig')
    ns={'hashlib':hashlib,'QCAlgorithm':object,'np':np}
    exec(code[code.index('def flat('):],ns)
    a=W.Book()
    for j in range(20):
        assert a.signal(j,1)
        a.enter(j,1,{'c':(1,1,1,1)},20230201,615,{},960)
        a.close(j,675,{'c':(1.20+j*.01,1.30+j*.01,1,1)})
    a.sel[:,0]=1
    raw=[];rt={}
    fake=SimpleNamespace(ac_=a,records_=[],audit_={},months_={202302:np.ones((3,15))},hash_=hashlib.sha256(),log=raw.append,set_runtime_statistic=rt.__setitem__)
    ns['SpecialistFour'].on_end_of_algorithm(fake)
    trace=''.join(s.split(' ',2)[2] for s in raw)
    assert int(rt['lenMS'])==len(trace)
    lines=[x.split(',') for x in trace.split('|')]
    def group(k):return np.array([x[1:] for x in lines if x[0]==k],float)
    assert group('R').shape==(20,55) and group('M').shape==(1,106)
    d=group('D');d=d[np.argsort(d[:,0])]
    assert d.shape==(45,5)
    np.testing.assert_allclose(d[[15,20,40,41,42,43,44],1],[15,-16,1,2,4,8,-13])
def test_estimador():
    ns=dict(np=np,P=np.random.default_rng(1).normal(size=(60,20,3)),X=np.ones((60,3,15)),U=np.zeros((20,36)),D=np.zeros((45,5)),tags=[str(i) for i in range(20)],out=lambda rows,k:pd.DataFrame(rows),names=['Fijo','Malla','Ruptura'])
    code=Path('auditar.py').read_text(encoding='utf-8-sig')
    exec(code[code.index('terms=[]'):],ns)
    assert ns['iv'].shape[0]==132
    p=ns['P']
    ef=ns['iv'].query('contraste=="Efecto C" and metrica=="estres"').iloc[0]
    assert abs(ef.cambio-sum((p[:,k+4,2]-p[:,k,2]).sum()/8 for k in [0,1,2,3,8,9,10,11]))<1e-8
