import itertools
import pandas as pd
from mf_signals_v18 import allowed,select,regime
from auditar18 import eligible
from test18 import cand
from types import SimpleNamespace
def test_decisiones():
 for d,tag,alarm,align,r4,r15,reg in itertools.product([-1,1],[0,1,4],[0,1],[0,1],[-1,1,0,9],[-1,0,1,9],[(-1,0,11),(1,6,5),(0,11,0),(9,-1,-1)]):
    a=cand(d=d,tag=tag)
    a.update(alarm=alarm,align=align,r4=r4,r15=r15,reg=reg)
    c=dict(estado='ok',d=d,tag=tag,alerta=alarm,alineada=align,r4=r4,r15=r15,spy=reg[0],suben=reg[1],bajan=reg[2])
    for m in range(-1,16):
        assert allowed(a,m)==eligible(c,m)
def test_spy_mas_11():
 syms=['SPY','QQQ']+list(range(11))
 q=SimpleNamespace(sector10={s:s for s in syms})
 bars={s:{571:(1,1,1,10,5),631:(9,4,6 if i>=8 else 4,10,5)} for i,s in enumerate(syms)}
 assert regime(q,bars)==(-1,5,6)
 del bars[0][571]
 assert regime(q,bars)==(9,-1,-1)
def test_simultaneas_y_veto():
 a=cand(); b=cand('B',120,d=-1)
 assert len(select(a,b,15,0,220))==2
 b.update(reg=(1,10,1))
 assert len(select(a,b,15,0,220))==1
 assert len(select(a,b,11,0,220))==2
def test_controles():
 from auditar18 import P,sha
 assert sha(P/'V17.0.datos')=='69066938f251db0491321e5d4268485bb9d252357ca3b18e074bfa36c78b3bcd'

