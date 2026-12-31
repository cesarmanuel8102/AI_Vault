from mf_signals_v17 import *

def test_identity():
    a={'c':(2.,2.05,5,5),'p':(2.,2.05,5,5)}
    b={'c':(3.,3.10,5,5),'p':(1.3,1.35,5,5)}
    z=split(100,101,tuple(a),dict(c=100,p=100),a,b,150,29)
    assert abs(sum(z)-.30)<1e-8 and z[0]<0 and z[3]<0
    assert np.isnan(split(95,101,tuple(a),dict(c=100,p=100),a,b,150,29)).all()
def test_path_and_causality():
    b={s:{j:(100+j*.001,5,1) for j in range(615,670)} for s in ['NVDA','SMH','QQQ','SPY']}
    z={'c':(2.,2.1,1,1)}
    v={i:[20000+100*i,100] for i in range(14,30)}
    def extract():return features([5,20200101,615,1],('c',),dict(c=100),150,z,b,z,v,29)
    x=extract()
    assert np.isfinite(x).all() and x[14]==0 and abs(x[15]-.15/2.05)<1e-8
    b['NVDA'][645]=(1,1,1);v[30]=[500000,100]
    assert np.array_equal(x,extract())
    del v[20]
    assert np.isnan(extract()[14:16]).all()
def test_rolling():
    rng=np.random.default_rng(15)
    rows=[(10,20200102,615,rng.normal(size=17),i%2) for i in range(222)]
    rows2=[(q,d,t,x,1-y) for _,d,t,x,y in rows for q in (9,18,19)]
    f,n=fit17(rows+rows2,18)
    assert n[0]==222 and len(f)==16 and f[8][3]
    a=predict(f,rows[1][3],615)
    assert np.isfinite(a).all() and np.array_equal(a,predict(fit17(rows,18)[0],rows[1][3],615))
    assert fit17(rows[:189],18)[0][8][3] is None and not fit17(rows[:99],18)[0]
def test_gate():
    one=(None,[1]*16);zero=(None,[0]*16)
    assert gate({29:one,44:one})==29 and gate({29:zero,44:one})==44
    assert gate({}) is None and Q.pack(predict({},None,615)>.5)==0
    assert sorted(ORDER)==list(range(16)) and ORDER[:3]==(2,4,6)
def test_state():
    a=Trial()
    assert a.b17.shape==(3,16,9)
    a.refresh(8000)
    assert a.mod17=={29:{},44:{}}
def test_missing_75():
    a=Trial();a.q=5
    a.label17([5,20201012,615,1],1,{29:(np.zeros(17),np.ones(16))},{30:[1500,50],60:[1000,80]},{1:[1000,50]},29)
    assert a.hist17[29][0][-1]==1 and not a.hist17[44] and a.nb17[1,0,1]==1

