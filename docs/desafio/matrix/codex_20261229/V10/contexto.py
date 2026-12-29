groups=((),(5,),(6,),(7,),(5,6,7))
def context(d,early,prev,now,market,sector):
    if not early or not prev or not now or market is None or not sector or any(v is None for v in sector):return (None,)*3
    p=int((prev-early)*d>0 and (now-prev)*d>0)
    r=100*d*((now/prev-1)-market)
    breadth=d*sum(1 if v>0 else (-1 if v<0 else 0) for v in sector)/len(sector)
    return tuple(round(v*100000) for v in (p,r,breadth))
def snapshot(q,data,hm):
    if hm==1042:q.ctx42={}
    for name,s in q.sector10.items():
        px=q.quote(data,s)
        mid=sum(px)/2 if px else None
        if hm==1042:q.ctx42[name]=mid
        else:
            prev=q.ctx42.get(name)
            q.ctxret[name]=mid/prev-1 if mid and prev else None
def augment(q,b,early,prev,now):
    bench='SPY' if b['k']!='SPY' else 'QQQ'
    sector=[q.ctxret.get(k) for k in q.sector10 if k not in ('SPY','QQQ',b['k'])]
    return context(b['d'],early,prev,now,q.ctxret.get(bench),sector)
def reduced(data,cols):
    return [(t,name,x[:5]+tuple(x[j] for j in cols),y,src) for t,name,x,y,src in data]
def train(data):
    complete=[p for p in data if None not in p[2]]
    base=fit(reduced(data,()))
    return [base]+[fit(reduced(complete,c)) for c in groups]
def score(models,x):
    if x is None:return [None]*6
    base=predict(models[0],x[:5])
    if None in x:return [base]*6
    return [base]+[predict(m,x[:5]+tuple(x[j] for j in c)) if m is not None else base for m,c in zip(models[1:],groups)]

