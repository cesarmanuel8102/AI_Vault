def orient(side,spot,strikes):
    if side==1:return spot
    if side==2:return -spot
    assert side==4 and len(strikes)==2
    return abs(spot-sum(strikes)/2)

def detectors(s,t):
    now,prior,first=(s.get(t-i) for i in (0,5,10))
    if not now or not prior:return 0
    x,b,a=now;u,c,d=prior
    if x is None or u is None:return 0
    fade=b<c and round(b+a,2)<round(c+d,2)
    h1=fade and x<u
    h2=bool(first and first[0] is not None and u>first[0] and c>first[1] and x<=first[0] and b<c)
    h3=fade and x>u and round(a-b,2)<=round(d-c,2)
    return h1+2*h2+4*h3+8*fade

def targets(s,last):
    out=[last]*16+[60,last]
    prev=detectors(s,15)
    for t in range(16,last-1):
        cur=detectors(s,t)
        for k in range(16):
            if (cur&prev if k&8 else cur)&((k&7) or 8):
                out[k]=min(t+1,out[k])
        prev=cur
    return out

def trade(s,entry,goal,legs):
    if not s.get(entry):return
    _,b,a=s[entry]
    if a+legs>1000:return
    for t in range(goal,max(s)+1):
        if not s.get(t):continue
        _,v,w=s[t]
        net=round(100*(v-a))-200*legs
        return t,net,net-200*legs-round(50*(a-b+w-v))
    raise ValueError('Unresolved exit')

