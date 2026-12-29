"""Second calculation from simulated order events. Standard library only."""
import csv,json
from collections import defaultdict
from decimal import Decimal
def rows(file):
    with open('resultado/'+file+'.csv',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def read_orders(path):
    with open(path+'.orders.json',encoding='utf-8-sig') as f:orders=json.load(f,parse_float=Decimal)
    out={}
    for o in orders:
        action,i,kind=o['tag'].split('|')
        rec=out.setdefault(i,{'pnl':0})
        assert action not in rec
        e,=[ev for ev in o['events'] if ev['fillQuantity']]
        assert e['status']=='filled' and e['orderFeeAmount']==1
        rec[action]=(o['symbol']['id'],e['time'],e['fillPrice'],e['fillQuantity'])
        rec['pnl']-=100*e['fillQuantity']*e['fillPrice']+e['orderFeeAmount']
    return out
old,mid,new=map(read_orders,['ref/TRES','ref/V7','V8'])
assert len(new)==163 and set(new)==set(old)==set(mid)
for t in rows('contrafactual'):
    i=t['i'];u=old[i];s=mid[i];w=new[i]
    assert u['E']==s['E']==w['E']
    assert w['E'][0]==w['X'][0] and w['E'][3]==1 and w['X'][3]==-1
    hold=int(t['cut']) and float(t['u5'] or 0)>0 and float(t['q5'] or 0)>0
    assert w['X']==(u if hold else s)['X']
    assert w['pnl']==Decimal(t['Wnet'])
for label in ['todos','sin_NVDA']:
    sub=[t for t in rows('contrafactual') if label=='todos' or t['ticker']!='NVDA']
    ids=[t['i'] for t in sub]
    strata=defaultdict(list)
    for t in sub:
        if int(t['cut']):strata[(t['year'],t['ticker']=='NVDA')].append(t)
    baseline=sum(mid[i]['pnl'] for i in ids)
    recover=Decimal(0)
    for ts in strata.values():
        prop=Decimal(sum(int(t['retain']) for t in ts))/len(ts)
        baseline+=prop*sum(old[t['i']]['pnl']-mid[t['i']]['pnl'] for t in ts)
        recover+=prop*sum(old[t['i']]['pnl']>0 for t in ts)
    for r in rows('placebo'):
        if r['universo']==label and r['escenario']=='base':
            assert abs(Decimal(r['exacta'])-(baseline if r['metrica']=='neto' else recover))<Decimal('0.00001')
    for r in rows('resumen'):
        if r['universo']!=label:continue
        rec={'V4':old,'V7':mid,'V8':new}[r['metodo']]
        net=[rec[i]['pnl'] for i in ids]
        assert int(r['neto'])==sum(net) and int(r['peor'])==min(net)
        assert int(r['sacrificadas'])==sum(rec[i]['pnl']<=0<old[i]['pnl'] for i in ids)
        assert int(r['ahorro'])==sum(rec[i]['pnl']-old[i]['pnl'] for i in ids if old[i]['pnl']<0)
    print(label,'OK',len(ids),baseline,recover)
print('978 fills, same entries, exits, net, matched random control, OK')
