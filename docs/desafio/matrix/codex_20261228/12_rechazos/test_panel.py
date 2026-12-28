from prep import *
from types import SimpleNamespace as N
from collections import Counter
def load(k):
    d={'QCAlgorithm':object}
    exec(read(k+'.py').split('\n',2)[2],d)
    return d
def test_gate():
    f=load('AUD')['liquid']
    assert f([500,510,1]) and not f([500,511,2])
    assert not f([100,110,1]) and not f([500,510,1],3)
    assert not f([101,103,0]) and not f(None)
def test_same():
    for k in ['MEC','APR','ORD']:assert read(k+'.py').replace("MODE='"+k+"'","MODE='AUD'")==read('AUD.py')
def test_expansion():
    for tag in ['AUD','MEC','APR','ORD']:
        m=load(tag)['MatrixSelect']()
        m.more=[];m.newpick=None;m.probes=[];m.c=Counter();m.why=Counter();m.signal=[115]
        m.memory={};m.learn={};m.trace=[];m.actions=[]
        for ix in range(2):
            key=str(ix)
            v=dict(legs={key:1},usd=-10+ix,units=1)
            m.more.append(dict(k=key,group='A',d=1,x=2-ix,vol=.01,s=key,limit=500,pick=None,pool={'ATM':v},reason='ok',valid={'ATM':v},trigger=None,actual=None))
        m.choose=lambda *args:None
        m.shot=lambda *args:[120,122,1]
        m.quote=lambda *args:(1.2,1.22)
        m.original_ok=lambda *args:True
        m.portfolio=N(invested=False,cash=10000)
        m.transactions=N(get_open_orders=lambda:[])
        sent=[]
        m.send=lambda v,s:sent.append(s)
        class Sym(str):id=N(strike_price=100.)
        for b in m.more:b['pool']['ATM']['legs']={Sym(b['k']):1}
        m.inspect_more(None,{'pick':None})
        m.begin_probes(None)
        assert (m.newpick or {}).get('k')=={'MEC':'0','ORD':'1'}.get(tag)
        if m.newpick:assert sent==[1]
        for b in m.more:
            b['probe']['ATM'][4]=[1132,140,145]
            b['closed']=True
        m.finish_probes()
        assert len(m.trace)==2 and m.learn['0','ATM']==(26/122,1) and m.memory=={}
def test_control():
    rows=js('ref/AMP.log.json')
    assert len(rows)==749 and len(js('ref/AMP.orders.json'))==110
    assert js('ref/AMP.qc.json')['runtimeStatistics']['considered']=='2217'

def test_mechanical_vs_rank():
    from cinta import decision
    x=dict(i=63,tipo='ATM',pred=-2.,impulso=0,ticker='X',admisible=False,veto=0,veto_apr=0)
    y=dict(i=63,tipo='ATM',pred=1.,impulso=-1,ticker='Y',admisible=True,estado='medido',veto=0,veto_apr=3)
    b={63:[x,y]}
    assert decision('MEC',b)[63][:2]==('X',None)
    assert decision('ORD',b)[63][:2]==('Y','ATM')
    assert decision('APR',b)[63][:2]==('Y','ATM')
    assert decision('SIN',b)[63][:2]==('-',None)
def test_shadow_closes_after_trigger():
    m=load('AUD')['MatrixSelect']()
    h=[250000,[100,102,1],-5,[100,102,1],None]
    b=dict(ref=100,trigger=None,s='SPY',d=1,vol=.01,probe={'ATM':h},pool={'ATM':{'legs':{'OPT':1}}},actual=None)
    m.probes=[b]
    m.quote=lambda d,s: (101.,102.) if s=='SPY' else (1.12,1.16)
    m.observe_exits(None,1033)
    assert b['trigger']==1033 and h[4] is None
    m.observe_exits(None,1034)
    assert h[4]==[1034,112,116]
def test_reporting_only():
    assert read('REG.py').split('        # Informe estadístico')[0]==read('AUD.py').split('        payload=json.dumps')[0]
