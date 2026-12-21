from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
from datetime import datetime
import csv,json
r=Path(__file__).resolve().parent
def save(path, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def rd(path):return json.loads(path.read_text(),parse_float=D)
lists={(x['fecha'],x['ticker']):x for x in csv.DictReader((r/'preapertura/listas_por_fecha_ticker.csv').open(encoding='utf-8-sig'))}
assert len(lists)==454*56
bt=rd(r/'cartera/result.json');assert bt['completed'] and not bt.get('error') and bt['runtimeStatistics']['Holdings']=='$0.00'
groups=defaultdict(list)
for t in bt['totalPerformance']['closedTrades']:
    symbol=t['symbols'][0]['value']
    groups[symbol,t['entryTime']].append(t)
assert len(groups)==int(bt['runtimeStatistics']['Entries'])
details=[]; stats=[]
for (symbol,tm),ts in sorted(groups.items(),key=lambda x:x[0][1]):
    name,osi=symbol.split();day=tm[:10].replace('-','');direction=1 if osi[6]=='C' else -1
    assert osi[:6]==day[2:] and all(t['exitTime'][:10]==tm[:10] for t in ts)
    y=lists[day,name]
    pnl=sum(t['profitLoss']-t['totalFees'] for t in ts)
    item=dict(grupo=y['grupo'],dia=day,contract=symbol,entry=tm,lado=direction,neto=pnl)
    for a in ('graf','conf','pre'):
        item[a]=int(y['elegido_'+a] or 0)
        item[a+'_lado']=int(item[a] and int(y['lado_pre' if a=='pre' else 'lado_graf'])==direction)
    details.append(item)
assert abs(sum(x['neto'] for x in details)-D(bt['runtimeStatistics']['Net Profit'].replace('$','').replace(',','')))<D('.05')
for grp in ('ETF','TOP50','TODOS'):
    rows=[x for x in details if grp=='TODOS' or x['grupo']==grp]
    for a in ('todas','graf','graf_lado','conf','conf_lado','pre','pre_lado'):
        z=[x for x in rows if a=='todas' or x[a]]
        days=defaultdict(lambda:D(0))
        for x in z:days[x['dia']]+=x['neto']
        stats.append(dict(grupo=grp,filtro=a,N=len(z),n_total=len(rows),win=sum(x['neto']>0 for x in z),neto=sum(x['neto'] for x in z),peor=min((x['neto'] for x in z),default=0),sin_mejor_dia=sum(days.values())-max(days.values(),default=0),sesiones=len(days)))
save(r/'cartera/comparacion_listas.csv',stats);save(r/'cartera/compras_etiquetadas.csv',details)
for s in stats:print(*s.values())

