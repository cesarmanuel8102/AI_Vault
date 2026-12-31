from mf_signals_v18 import *

def sample():
    rng=np.random.default_rng(1800)
    return [(10,20240101,g,rng.normal(size=15),rng.standard_normal()) for g in (0,1) for i in range(160)]
def test_rolling_and_transfer():
    r=sample()
    m,n=fit(r,18)
    assert n[0][0]==160 and len(m)==41
    x=r[0][3]
    a=infer(m,x,False)[0]
    assert np.isfinite(a).all() and np.isfinite(infer(m,x,True)[0]).sum()==16
    m2,_=fit(r+[(q,d,g,f,-y) for _,d,g,f,y in r for q in (9,18,19)],18)
    assert np.array_equal(a,infer(m2,x,False)[0])
    assert not fit(r,19)[0]
def test_no_amd():
    r=sample()
    m,n=fit(r[:200],18)
    a=infer(m,r[0][3],False)[0]
    assert np.array_equal(a[:8],a[8:16]) and np.isnan(a[17:]).all()
def test_ridge():
    r=sample()
    m,n=fit(r,18)
    assert np.allclose(m[3][1][:,0]-m[3][1][:,1],m[16][1][:,2])
    for _,_,_,x,_ in r:
        a,s=infer(m,x,False)
        assert len(s)==25 and s[3]==int(a[3]>0) and s[16]==int(a[16]>0)
def test_pressure_path():
    p=Path18(20240301,615,1,('c',),{},135,'NVDA')
    b={'NVDA':{615+i:(100+i,100,99+i) for i in range(61)}}
    for i in range(30):
        p.observe(i,{'c':(2+i*.01,2.1+i*.01,3,1)},b,{29:{}})
    x=p.sn[29][0]
    assert np.isfinite(x).all() and np.allclose(x[13:],[.5,1])
    assert np.isclose(x[7:10].sum(),x[6]) and np.isclose(x[10:13].sum(),np.log(129/100))
    b['NVDA'][645]=(2,1,1)
    assert np.array_equal(x,p.features(29,b['NVDA']))
    del p.bids[15]
    assert np.isnan(p.features(29,b['NVDA'])[7:13]).all()
def test_coverage():
    m,n=fit(sample(),18)
    x=np.ones(15);x[13]=np.nan
    v,s=infer(m,x,False)
    for k in ORDER:
        assert np.isnan(v[k])==bool(k&4)
        if k&4:assert not s[k]
def test_no_lookahead():
    a=Trial();a.refresh(8000)
    assert not a.mod18[29]
    p=Path18(20240301,615,1,('c',),{},135,'NVDA')
    p.buy=True;p.mid=40000;p.bids={30:100,61:50}
    p.sn[29]=(np.ones(15),np.full(25,.6),np.ones(25,int))
    a.group=0;a.labels18(p)
    assert not a.hist18[29]
    p.bids[60]=75;a.labels18(p)
    assert a.hist18[29][0][4]==25/40000

