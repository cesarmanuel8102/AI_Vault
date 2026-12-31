import numpy as np
import mf_signals_research as R
import mf_signals_summary as S
import mf_signals_pattern as M
from types import SimpleNamespace as NS
import json
def run(side=1):
    b={sym:{i:(100+.0003*(i%17),80+i,100) for i in range(571,690)} for sym in R.F.MARKETS}
    keys={1:['c'],2:['p'],4:['C','P']}[side]
    K={'c':100,'p':100,'C':101,'P':99}
    legs={k:k for k in K}
    trial=NS(scan=([0,0,615,side,12],None,keys,legs,K,350,960),group=0,pending=[[0,0,0,0,0,[2]]])
    rs=R.Research();rs.refresh(8088)
    for i in range(11):rs.endday(b)
    def window(day):
        rs.begin(trial,day,615,[0,0,0,legs],np.ones(464),0,[1]*7,[None]*3,1000,[])
        for j in range(61):
            p=(1 if j<16 else .9)+j/1000
            rs.step(615+j,b,lambda d:{k:(p,p+.04,10,12) for k in d},lambda s:12)
    window(20220104)
    assert len(rs.pool)==1 and rs.rows[0][1][0][17][0]==17
    assert len(rs.names)==len(set(rs.names))
    q,ty,raw,res,y=rs.pool[0]
    rng=np.random.default_rng(42)
    rs.pool=[(q,ty,rng.normal(size=len(raw)),rng.normal(size=len(raw)),y) for i in range(105)]
    assert rs.train
    rs.train=[(q,*[rng.normal(size=u.shape) for u in rs.train[0][1:]]) for j in range(120)]
    rs.refresh(8089);window(20220404)
    assert rs.cover[5]==1
    stats={};logs=[]
    qc=NS(bars_=b,trial_=NS(records16=[a[:6]+[[None,None,a[6]]] for a in rs.identity]),log=logs.append,set_runtime_statistic=lambda k,v:stats.update({k:v}))
    S.finish(qc,rs,[202201,202202,202203,202204])
    assert len([s for s in logs if 'Performance ' in s])==40 and max(map(len,logs))<850
    assert stats['Columns']==str(len(rs.names))
    return rs
def test_window():
    for side in [1,2,4]:run(side)
def test_no_current_q():
    scores,_=M.analog([(90,1,None,None,1)]*105,90,1,[1],[1],['x'],1)
    assert np.isnan(scores).all()
if __name__=='__main__':
    r=run();print(len(r.names),r.nd,r.names)
def test_tie():
    z=np.zeros((1,4))
    R.metrics(z,1.,np.array([0.]))
    assert z[0,1]==1 and M.exitgoal(21,0)==60
def test_check_ledger():
    assert hasattr(R.Research(),'identity')

