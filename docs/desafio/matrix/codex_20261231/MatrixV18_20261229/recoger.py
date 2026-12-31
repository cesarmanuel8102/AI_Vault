from lote import *

def descargar(tag):
 q=read(Path(tag+'.qc.json'))
 assert q['completed'] and q['progress']==1
 ids={k:q[k] for k in ['projectId','backtestId']}
 assert ids['backtestId']==read(Path(tag+'.id.json'))['backtestId']
 p=Path(tag+'.orders.json')
 if p.exists():return
 orders={}
 for i in range(0,100000,100):
  chunk=Path(tag+f'.{i}.chunk')
  if chunk.exists():batch=read(chunk)
  else:
   for j in range(40):
    x=a.post('backtests/orders/read',dict(ids,start=i,end=i+100))
    if 'orders' in x:break
    assert x['status']=='loading'
    time.sleep(5)
   batch=x['orders']
   save(chunk,batch)
  for o in batch:orders[o['id']]=o
  if len(batch)<100:break
 assert orders or int(q['statistics']['Total Orders'])==0
 save(p,[orders[i] for i in sorted(orders)])
 show('ORDERS',tag,len(orders),q['statistics']['Total Orders'])
if __name__=='__main__':
 for tag in sys.argv[1:]:descargar(tag)
