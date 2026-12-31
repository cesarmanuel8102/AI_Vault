from mf_signals_v15 import *
def event(i,ty,changes,bids):
    s=[0,0,0]
    check(i,ty,{0:100,**changes},[10000,100,1],{k:[v,100] for k,v in bids.items()},s)
    return s
def test_lose():
    for ty,p in [(1,[99,98]),(2,[101,102]),(4,[97,98])]:
        assert event(25,ty,dict(zip([20,25],p)),{20:10000,25:9000})==[26,0,0]
    assert not any(event(25,1,{20:103,25:102},{20:10000,25:9000}))
def test_profit():
    assert event(30,2,{20:95,25:96,30:97},{20:20000,25:18000,30:16000})==[0,31,0]
    assert event(30,4,{20:105,25:104,30:103},{20:20000,25:18000,30:16000})==[0,31,0]
def test_freeze():
    z=[0]*3
    for i in (59,64,69):
        check(i,4,{0:100,54:97,59:95,64:106,69:110},[1000,50,2],{k:[2000+k,50] for k in (54,59,64,69)},z)
    assert z==[0,0,65]
    assert event(59,1,{59:102},{59:10001})==[0,0,60]
def test_precedence():
    assert rule(15,[41,31,75])==31
    assert rule(8,[41,31,75])==75
    assert rule(2,[0,31,75])==60
def test_one():
    for old,expected in [(1.8,5),(2,0),(None,0)]:
        t=Trial();t.refresh(8088)
        b={s:{k:(100,100,100) for k in range(571,732)} for s in ('NVDA','SMH')}
        K={'c':100};q={'c':(1.9,2,1,1)}
        t.stamp15=(20220106,610)
        if old:t.old15={77:(old-.1,old,2,2)}
        r=[20220106,615,1,1,[100],0,0,0,0,0,[20000,1000],[60,19000,1000],0,0]
        p=([8088,20220106,615,1],r,('c',),{'c':77},1<<17,[1])
        t.pre(p,b,K,q,710,[0]*5,960)
        assert t.wait15==expected
        for j in range(1,91):
            t.watch(615+j,lambda legs:{} if j==6 else q,b)
            if j==1:t.begin((p,(200,1,5)))
        assert t.stats()[1][1][1]==(0 if expected else -12)
        assert t.b15[0,1]==-12
        assert t.f15[0][-1][0]==[7,19000]
def test_equal_strangle():
    state=[0]*3
    check(25,4,{0:100010000,20:100000000,25:100020000},[10000,100,1],{20:[9900],25:[9500]},state)
    assert not any(state)

