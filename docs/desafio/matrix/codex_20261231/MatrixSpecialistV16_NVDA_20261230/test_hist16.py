import mf_signals_v7 as H
import mf_signals_v16 as T
from pathlib import Path
exec('class HistoryTrial'+Path('HIST3.py').read_text().split('class HistoryTrial')[1].split('class SpecialistSixteenHistoric')[0])
def test_quote_collision():
    t=HistoryTrial();t.refresh(8088)
    b={s:{k:(100,100,100) for k in range(571,901)} for s in ('NVDA','SMH','QQQ')}
    K={'c':100};q={'c':(1.9,2,1,1)}
    def pre(m):
        p=([8088,20220106,m,1],None,('c',),{'c':m},0,[1])
        t.pre(p,b,K,q,200,[0]*5,960)
        return p
    p=pre(615)
    for i in range(1,121):
        t.watch(615+i,lambda legs:q if i<=60 else {},b)
        if i==1:t.begin((p,(200,1,5)))
    assert t.scan is None and len(t.pending16)==1
    p=pre(735)
    t.watch(736,lambda legs:q,b)
    assert not t.pending16 and t.num==[0,1] and t.scan[0][2]==735
    t.begin((p,(200,1,5)))
    for i in range(2,121):t.watch(735+i,lambda legs:q if i<=60 else {},b)
    t.endday()
    assert len(t.missing16)==1 and t.num==[0,2]
    assert t.stats()[1][1][16][0]==1

