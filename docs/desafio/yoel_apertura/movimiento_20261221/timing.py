from collections import defaultdict,deque
from pathlib import Path
from statistics import mean
from random import Random
import csv
r=Path(__file__).resolve().parent
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
rows=list(csv.DictReader((r/'preapertura/listas_por_fecha_ticker.csv').open(encoding='utf-8-sig')))
history=defaultdict(lambda:deque(maxlen=20)); scores=defaultdict(list); weights=defaultdict(list)
for x in sorted(rows,key=lambda x:(x['fecha'],x['ticker'])):
    v=x['apertura_exc_pb'];hist=history[x['ticker']]
    if v and len(hist)==20 and all(i is not None for i in hist):
        surprise=float(v)-mean(hist);date=x['fecha']
        for arm in ('graf','conf','pre'):
            if not x['falta_'+arm]:
                k=(x['grupo'],arm,date,int(x['elegido_'+arm]))
                scores[k].append(surprise)
    hist.append(float(v) if v else None)
report=[]
for group in ('TOP50','ETF'):
    for arm in ('graf','conf','pre'):
        daily=[(key[2],mean(v)-mean(scores[group,arm,key[2],0])) for key,v in sorted(scores.items()) if key[:2]==(group,arm) and key[3]==1 and scores.get((group,arm,key[2],0))]
        dif=[v for _,v in daily];rng=Random(218);block=5
        boot=[]
        for iteration in range(2000):
            sample=[]
            while len(sample)<len(dif):
                i=rng.randrange(len(dif));sample.extend(dif[(i+j)%len(dif)] for j in range(block))
            if sample:boot.append(mean(sample[:len(dif)]))
        if not boot:continue
        boot.sort()
        report.append(dict(grupo=group,brazo=arm,dias=len(daily),sorpresa_bps=round(mean(dif),2),lo=round(boot[49],2),hi=round(boot[1949],2),y2025=round(mean(v for d,v in daily if d[:4]=='2025'),2),y2026=round(mean(v for d,v in daily if d[:4]=='2026'),2)))
write(r/'preapertura/timing_intranombre.csv',report)
for row in report:print(row)

