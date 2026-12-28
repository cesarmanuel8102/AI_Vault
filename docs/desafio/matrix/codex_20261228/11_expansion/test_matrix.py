from prep import *
import datetime as dt
from types import SimpleNamespace as N
import numpy as np
from collections import Counter
def engine(k):
    env=dict(QCAlgorithm=object,ImmediateFillModel=object)
    exec(read(k+'.py').split('\n',2)[2],env)
    return env
def test_ref():
    for x in ['LIQ','BOTH']:
        v=js('ref/'+x+'.id.json')
        assert sha('ref/'+x+'.py')==v['sha256'] and v['protocol']==sha('ref/PROTOCOLO.md')
        assert all(sha(f)==h for f,h in v['modules'].items())
def test_models():
    for k in ['AMP','MAG','HIB']:
        z=engine(k)
        assert len(z['SIGNALS'])==812 and z['gate'](5.,5.10,2,13)=='pass' and z['gate'](5.,5.10,2,12)=='cost'
def test_family():
    m=engine('MAG')
    f=m['regmag']([(1,'ATM',[0],1,3),(2,'ATM',[1],2,5),(2,'ATM',[1],2,5),(2,'ITM',[0],2,8)])
    assert set(f)=={'ATM'} and f['ATM'][1:]==(1.5,2.,4.)
def test_top():
    m=engine('AMP')['MatrixSelect']()
    m.time=dt.datetime(2023,12,30)
    m.us={'SPY':'SPY'}
    m.securities={'SPY':N(exchange=N(hours=N(is_date_open=lambda d:d>=dt.datetime(2024,1,2))))}
    class S:
        def __init__(self,n):self.value=n
    def row(n,c,v):
        return N(symbol=S(n),market_cap=c,has_fundamental_data=bool(c),dollar_volume=v,company_reference=N(country_id='USA',company_id=n),security_reference=N(security_type='ST00000001'))
    items=[row('N'+str(i),1000-i,i) for i in range(1,70)]+[row('GLD',0,120),row('SPY',0,180)]
    a=m.expand_selection(items)
    assert m.univ_day==dt.date(2024,1,2) and m.univ_source==dt.date(2023,12,30)
    assert {s.value for s in a}=={'N46','N47','N48','N49','N50','GLD'}
def test_priority():
    m=engine('AMP')['MatrixSelect']()
    m.search(None,{'pick':'ATM'})
def test_trigger():
    z=engine('HIB')
    assert z['through'](1,1.01,1.02,True) and not z['through'](1,1.02,1.02,True)
def test_liq_untouched():
    for arm in ('AMP','MAG','HIB'):
        r=read(arm+'.py')
        assert "b['vol']*math.sqrt(60/390)" in r
        assert "self.set_cash(10000)" in r and "v['units']=1" in r

def test_open_before_preparation():
    m=engine('AMP')['MatrixSelect']()
    m.time=dt.datetime(2024,1,2,9,31)
    m.day=m.time.date()
    m.done=set()
    m.us={};m.univ={};m.work={};m.signal=(63,'FB');m.assess=True
    m.on_data(N(splits={}))
    assert m.done=={931} and not m.work
def test_recheck():
    from collections import Counter
    z=engine('MAG')
    z['predict']=lambda x,f:(1,0)
    algo=z['MatrixSelect']()
    algo.time=1
    algo.original_ok=lambda *args:True
    algo.quote=lambda *args:(10,11)
    algo.test=False
    algo.value=lambda *args:(150,150,8)
    algo.fitmag={'ATM':(0,1,0,.06)}
    algo.c=Counter()
    algo.portfolio=N(cash=10000)
    sent=[]
    algo.send=lambda *args:sent.append(True)
    for width,ok in [(.08,False),(.04,True)]:
        z['observe']=lambda *args:('pass',width,'r')
        b=dict(reason='ok',s='s',valid={'ATM':dict(cap=200,legs={1:1},usd=20,w=.04,units=1,feat=[0]*11+[np.log1p(150)])},live={},pick='ATM')
        algo.enter(None,b)
        assert b['accepted']=='ATM' and bool(sent)==ok
