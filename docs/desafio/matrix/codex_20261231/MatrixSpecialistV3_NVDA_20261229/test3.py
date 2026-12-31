import mf_signals_model as L
import mf_signals_econ as E
import mf_signals_v3 as V
import numpy as np
def test_same():
    rows=[(q,j,i,100*q+j,(j,i,q,i*q),L.labels(100,[100+(q-3)*j/10]*60),([1],[2],[3])) for q in range(8) for j in range(8) for i in range(3) for _ in range(5)]
    old=E.train([r for r in rows if r[1]!=7],8);model,_=V.train(rows,8)
    x=(3,2,8,16)
    for e in (([1],[2],[3]),(None,[2],[3])):
        a=V.predict(model,'NVDA',x,e,2)
        b=E.predict(old,x,e)
        assert a[2]==b[1][7] and np.allclose(a[0],b[0][7])
def test_picks():
    o={'NVDA':(1,.11,True,False,200),'TSLA':(2,.18,True,True,300),'AMD':(2,.18,True,True,250)}
    assert V.pick(4,o,10000)==('NVDA',1)
    assert V.pick(5,o,10000)==('AMD',2)
    assert V.pick(2,o,10000) is None
    assert V.pick(6,o,10000)==('AMD',2)
    assert V.pick(17,o,10000)==('TSLA',2)
    assert V.pick(7,o,180) is None
def test_neutral():
    for old,val in ((0,1),(1,0),(1,1)):
        o={'NVDA':(4,.02,old,val,300)}
        for i in range(16):
            assert bool(V.pick(i,o,10000))==bool(i&8 and val and (old or i&1))
def test_delay():
    a=V.Book();q={'C':(1,1.05,1,1),'P':(1,1.04,1,1)}
    a.enter(8,'NVDA',4,q,20230623,615,{});a.close(8,{'P':q['P']},675)
    a.enter(8,'AMD',1,{},20230623,735,{})
    a.enter(0,'AMD',1,{'c':q['C']},20230623,735,{})
    assert len(a.live)==2
    a.close(8,q,740);a.close(0,{'c':q['C']},795)
    a.stats()
    assert np.isclose(a.r[8,5],-13) and np.isclose(a.r[8,6],-26)
    assert a.r[8,21]==65 and a.r[8,1]==1
def test_extra():
    b={s:{i:(100+i/100,1,100) for i in range(571,616)} for s in L.ALL}
    dates=[20251119,20251120,20251121]
    nf=E.news_features([],1000,dates,dates[-1])
    ex,n=V.extra('NVDA',b,615,{}, {},120,[],1000,dates)
    assert n==nf and ex==E.extra(b,615,{}, {},120,nf)
def test_strangle_ev():
    v=np.zeros(463);v[0]=.5;v[3:403]=1
    q={'C':(.5,.52,1,1),'P':(.5,.52,1,1)}
    assert V.positive(v,100,{'C':101,'P':99},q,60,4)
    v[3:]=0
    assert not V.positive(v,100,{'C':101,'P':99},q,60,4)

def test_limits():
    from pathlib import Path
    limits=Path('auditar.py').read_text().split('def limits(j):')[1].split('def lv')[0]
    np.random.seed(29)
    for _ in range(100):
        z=np.zeros((1,27));p=np.zeros((60,1,3))
        opt=np.random.uniform(-500,900,(60,20,3))
        stress=opt-np.random.uniform(0,40,(60,20,3))
        active=np.random.rand(60,20,3)<np.random.uniform(0,1)
        opt*=active;stress*=active
        a=opt.sum(2);b=stress.sum(2)
        p[:,0,:]=np.column_stack([active.sum((1,2)),a.sum(1),b.sum(1)])
        z[0,[15,20,22,23,24,25]]=[min(0,opt.min()),max(0,opt.max()),min(0,stress.min()),max(0,a.max()),min(0,a.min()),max(0,b.max())]
        env=dict(np=np,P=p,U=z)
        exec('def limits(j):'+limits,env)
        hi,lo=env['limits'](0)
        assert (hi+1e-6>=np.stack([a.max(1),b.max(1)],1)).all()
        assert (lo-1e-6<=np.stack([a.min(1),b.min(1)],1)).all()
def test_nvda_not_replaced():
    book=V.Book();o={'AMD':(2,.27,True,True,500),'NVDA':(1,.11,True,True,250)}
    s,i=V.pick(4,o,10000)
    book.enter(4,s,i,{'p':(.8,.84,3,3)},20240102,615,{})
    assert not book.live and book.r[4,2]==1
def test_filing_scope():
    assert V.FILINGS['NVDA']==E.FILES
    assert all(max(d)<=20251130 for d in V.FILINGS.values())
    assert len(set(V.FILINGS['META']))==20

def test_empty_news_on_mapping():
    import types,datetime,sys
    from collections import defaultdict,deque,Counter
    class D(dict):
        def contains_key(self,k):return k in self
    from pathlib import Path
    import textwrap
    source=Path("V3R.py").read_text().split("    def on_data(")[1].split("    def on_end_of_algorithm")[0]
    scope=dict(datetime=datetime.datetime)
    exec("def on_data("+source,scope)
    a=types.SimpleNamespace(utc_time=datetime.datetime(2022,6,9),time=datetime.datetime(2022,6,8,20),news_syms={'META':'t','AMD':'x'},news_=defaultdict(deque),titles_=defaultdict(set),audit_=defaultdict(Counter))
    data=D(t=None,x=types.SimpleNamespace(description='earnings',is_fill_forward=False))
    data.bars={}
    scope['on_data'](a,data)
    assert a.audit_[2022,'META']['empty']==1 and a.audit_[2022,'AMD']['news']==1 and not a.news_['META']

