import numpy as np,json
from types import SimpleNamespace as NS
import mf_signals_joint as J
import mf_signals_eval as S
def test_qc():
    r=J.Research()
    K=dict(c=100,p=100,C=101,P=99,U=102,V=98,I=99,J=101)
    legs={k:k for k in K}
    b={a:{j:(100+.03*np.sin(j),500,100) for j in range(571,701)} for a in ['NVDA','AMD','SMH','AVGO','QQQ']}
    q={k:(3.,3.05,2,3) for k in K}
    r.refresh(8088)
    for z in range(113):
        if z==108:r.refresh(8089)
        side=[1,2,4][z%3]
        tr=NS(scan=([0,0,615,side],None,J.H.LEG[side][0],None,K,900,960),group=int(z<108))
        r.begin(tr,20220103 if z<108 else 20220405,615,(0,900,K,legs,q),b)
        for m in range(1,62):
            price=3+(1 if m<=15 else 0)*.20+.01*(z%4)
            r.step(615+m,b,lambda legs:{k:(price,price+.05,5,6) for k in K})
            if r.window is None:break
    assert len(r.id)==5 and len(r.led)==5 and len(r.fits)==5
    logs=[];stats={}
    ref=[[d,t,ty,None,None,buy,[None,None,sell]] for d,t,ty,buy,sell in r.id]
    s=NS(trial_=NS(records16=ref),bars_=b,log=logs.append,set_runtime_statistic=stats.__setitem__)
    S.finish(s,r,[202201,202202,202203,202204])
    assert json.loads(stats['Counts22'])['Books22']==30
    assert json.loads(stats['Counts22'])==dict(Books22=30,Pred22=15,Weights22=45,CI22=1)
    assert len(logs)==91
    print(max(map(len,logs)),stats['Counts22'])
if __name__=='__main__':test_qc()
