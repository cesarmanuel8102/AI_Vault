from lote import a
import time
from collections import Counter
def grab(url,container):
    rows=[]
    for s in range(0,1000,100):
        for attempt in range(8):
            r=a.post(url,{'projectId':29652652,'start':s,'end':s+100})
            if container in r:break
            time.sleep(2)
        page=r[container]
        rows.extend(page)
        if len(page)<100:break
    return rows
orders=grab('live/orders/read','orders')
print('ordenes',len(orders),'id',len(set(t['id'] for t in orders)),'compuesto',len(set((t['id'],t['time'],t['symbol']['value']) for t in orders)),Counter(t['status'] for t in orders))
from datetime import datetime
sub=[t for t in orders if t['time']>'2026-10-29T22:14:42']
print('desde ultimo',len(sub),Counter(t['status'] for t in sub))
for t in sub:print(t['time'],t['id'],t['symbol']['value'],t['quantity'],t['price'],t['status'],t['tag'][:28],sum(i.get('orderFeeAmount',0) or 0 for i in t['events']))
ts=grab('live/trades/read','trades')
for day in ['2026-04-14','2026-08-17','2026-10-29']:
 z=[v for v in ts if v['entryTime']>day]
 print(day,len(z),sum(v['profitLoss']>v['totalFees'] for v in z),sum(v['profitLoss'] for v in z),sum(v['totalFees'] for v in z),sum(v['profitLoss']-v['totalFees'] for v in z))
from hive_actual import get
p=get('portfolio')['portfolio']
print('holdings',len(p['holdings']))

