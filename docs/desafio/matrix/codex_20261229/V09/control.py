import csv,json
from decimal import Decimal
def rows(f):
    with open('resultado/'+f+'.csv',encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def readorders(f):
    with open(f+'.orders.json',encoding='utf-8-sig') as fp:orders=json.load(fp,parse_float=Decimal)
    d={}
    for o in orders:
        s,i,k=o['tag'].split('|')
        r=d.setdefault(i,dict(pnl=0))
        assert s not in r
        e,=[ev for ev in o['events'] if ev['fillQuantity']]
        assert e['status']=='filled' and e['orderFeeAmount']==1
        r[s]=(o['symbol']['id'],e['time'],e['fillPrice'],e['fillQuantity'])
        r['pnl']-=100*e['fillQuantity']*e['fillPrice']+e['orderFeeAmount']
    return d
a,b,c,d=map(readorders,['ref/TRES','ref/V7','ref/V8','V9'])
assert len(d)==163 and set(a)==set(b)==set(c)==set(d)
r={t['i']:t for t in rows('contrafactual')}
for i in d:
    assert a[i]['E']==b[i]['E']==c[i]['E']==d[i]['E']
    assert d[i]['E'][0]==d[i]['X'][0] and d[i]['E'][3]==1 and d[i]['X'][3]==-1
    sel=int(r[i]['cut']) and r[i]['ridge'] and float(r[i]['ridge'])<=0
    assert d[i]['X']==(b if sel else a)[i]['X']
for s in rows('resumen'):
    k=s['modo']
    if k not in ('V4','V7','V8','V9'):continue
    ex=s['universo']=='sin_NVDA'
    pnl={}
    for i,v in r.items():
        if ex and v['ticker']=='NVDA':continue
        stop=int(v['cut']) and v['ex'] and float(v['ex'])<=0
        book={'V4':a,'V7':b,'V8':c,'V9':(b if stop else a) if ex else d}[k]
        pnl[i]=book[i]['pnl']
    assert len(pnl)==int(s['n']) and sum(pnl.values())==int(s['neto']) and min(pnl.values())==int(s['peor'])
    assert sum(a[i]['pnl']>0>=v for i,v in pnl.items())==int(s['sacrificadas'])
    assert sum(a[i]['pnl']>0 and b[i]['pnl']<=0<v for i,v in pnl.items())==int(s['recuperadas'])
print('OK same entries, 1304 fills, two universes, timing and cohorts')
