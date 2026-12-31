from auditar19 import choose,decode,oldfmt
from test19 import rows
from mf_signals_v19 import select
import random
def test_replay():
    rng=random.Random(172912)
    for i in range(500):
        r=rows()
        books=[]
        for a in r:
            a['sec']=rng.choice([-1,0,1,2,3])
            a['cs']=[rng.choice([0,600000,700000,-800000,2000001]) for k in a['cs']]
            a.update(d=rng.choice([-1,1]),alarm=rng.randint(0,1),tag=rng.randint(0,2),e=rng.randint(-1,1))
            slot='b' if a['tag'] else 'w'
            val=dict(a=rng.randint(30,200),deep=rng.randint(0,1),score=rng.randint(-1,6))
            a['tr']={slot:val} if rng.random()>.15 else {}
            elig=slot in a['tr'] and (slot=='b' or a['e']==1) and not(a['tag'] and a['d']>0 and a['alarm'])
            z=dict(estado='ok' if elig else 'x',ticker=a['name'],entrada=slot,sector=a['sec'],rankid=a['rank']+1,cap=300)
            books.append((z,dict(prima=val['a'],**val),a['cs']))
        used=rng.choice([0,30,160])
        prev=set() if not used else {rng.choice(['AAA','BBB','NVDA','XXX'])}
        extra=rng.randint(0,1)
        for mask in range(-1,16):
            for j in [0,1]:
                v=[a['rank']+1 for a,k in select(r,mask,j,used,prev,extra,300)]
                p,slot,_=choose(books,mask,j,used,prev,extra)
                assert v==[a['rankid'] for a,b in p]+([slot] if slot else [])
def test_multiples():
    v=decode('60,1,1,20000,80,2,692,0,50,4,695,3',120)
    assert v['exits'][0][2]==812 and v['exits'][1][2]==815
    assert oldfmt(v)=='60,80,3,812,0'

