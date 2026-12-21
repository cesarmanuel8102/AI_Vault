import csv,json
from collections import Counter
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
data=json.loads((p/'pares.json').read_text())
codes='FANBOM'
def parse(i):
    idx,d,t,h,s,price,atr,p90,a,c,*issue=i
    return dict(id=idx,session=d,etf=t,signal_et=f'{h:02d}:30',side=s,close=price,atr=atr,p90=p90,
                immediate=a[0],confirmed=a[1],delay=a[2],issue=' '.join(issue),
                control_session=c[0] if c else None,control_atr_pct=c[1] if c else None,
                control_p90=c[2] if c else None, control_immediate=c[3][0] if c else None,
                control_confirmed=c[3][1] if c else None,control_delay=c[3][2] if c else None)
rows=sorted(map(parse,data),key=lambda z:z['id'])
with (p/'casos_pareados.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
def counts(sample):
    return {f:dict(Counter(r[f] for r in sample)) for f in ['immediate','confirmed','control_immediate','control_confirmed']}
def measure(sample,func):
    # Retain every eligible instrument from a sampled signal session together.
    grouped={}
    for r in sample:
        d=r['session']
        num,den=func(r)
        group=grouped.setdefault(d,[0,0])
        group[0]+=num
        group[1]+=den
    v=np.array(list(grouped.values()),dtype=float)
    idx=np.random.default_rng(61221).integers(0,len(v),(20000,len(v)))
    boot=v[idx].sum(axis=1)
    boot=boot[boot[:,1]>0]
    total=v.sum(axis=0)
    if total[1]==0:return None
    return [round(100*total[0]/total[1],3),*[round(float(x),3) for x in np.quantile(100*boot[:,0]/boot[:,1],[.025,.975])]]
matched=[r for r in rows if r['control_session']]
res=dict(n=len(rows),sessions=len({r['session'] for r in rows}),matched=len(matched),matched_sessions=len({r['session'] for r in matched}),
         control_dates=len({r['control_session'] for r in matched}),counts_all=counts(rows),counts_matched=counts(matched),
         discrepancies=[r['id'] for r in rows if r['issue']])
def diff(sample,f,g):
    return measure(sample,lambda r:(int(r[f]=='F')-int(r[g]=='F'),1))
res['rate_all']={f:measure(rows,lambda r:(int(r[f]=='F'),1)) for f in ('immediate','confirmed')}
res['rate_control']={f:measure(matched,lambda r:(int(r[f]=='F'),1)) for f in ('control_immediate','control_confirmed')}
res['matched_diffs']={f:diff(matched,f,'control_'+f) for f in ('immediate','confirmed')}
res['confirmation_delta']=diff(rows,'confirmed','immediate')
res['increment_over_control']=measure(matched,lambda r:(int(r['confirmed']=='F')-int(r['immediate']=='F')-int(r['control_confirmed']=='F')+int(r['control_immediate']=='F'),1))
res['conditional_triggered']=measure(rows,lambda r:(int(r['confirmed']=='F'),int(r['delay'] is not None)))
res['omitted_immediate']=dict(Counter(r['immediate'] for r in rows if r['confirmed']=='O'))
res['wait']=dict(Counter(r['delay'] for r in rows if r['delay'] is not None))
res['atr_ratio_range']=list(map(float,np.quantile([r['control_atr_pct']/(r['atr']/r['close']) for r in matched],[0,.5,1])))
res['control_session_sizes']=dict(Counter(Counter(r['control_session'] for r in matched).values()))
res['max_unresolved_bounds_pp']={}
for f in ('immediate','confirmed'):
    g='control_'+f
    res['max_unresolved_bounds_pp'][f]=[
        measure(matched,lambda r:(int(r[f]=='F')-int(r[g] in ('F','B','M')),1))[0],
        measure(matched,lambda r:(int(r[f] in ('F','B','M'))-int(r[g]=='F'),1))[0]]
# Sensitivity to the same calendar session appearing on either side of a pair.
parent={}
def find(d):
    parent.setdefault(d,d)
    while d!=parent[d]:
        parent[d]=parent[parent[d]]
        d=parent[d]
    return d
for r in matched:
    parent[find(r['session'])]=find(r['control_session'])
linked=[dict(r,session=find(r['session'])) for r in matched]
res['linked_date_groups']=len({r['session'] for r in linked})
res['linked_date_diffs']={f:diff(linked,f,'control_'+f) for f in ('immediate','confirmed')}
(p/'metricas.json').write_text(json.dumps(res,indent=2),encoding='utf8')
print(json.dumps(res,indent=2))


