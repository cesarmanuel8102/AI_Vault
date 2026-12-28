from ver import *
def pares(d,ev):
    for k,b in [('LIM','SCAN'),('BOTH','LIQ')]:
        events=ev[k]
        buy=events[events.tipo=='B'].set_index('i')
        ref=ev[b]
        ent=ref[ref.tipo=='E'].set_index('i')
        sale=ref[ref.tipo=='X'].set_index('i')
        assert buy.index.is_unique and set(buy.index)==set(ent.index)
        sell=events[events.tipo=='S'].set_index('i')
        for i,r in buy.iterrows():
            old=ent.loc[i]
            assert old.contrato==r.contrato and r.enviado==old.enviado and same(old.ask_fill,r.ask_envio) and same(old.bid_fill,r.bid_envio)
            if i in sell.index:
                x=sell.loc[i];y=sale.loc[i]
                assert x.enviado==y.enviado and same(x.ask_envio,y.ask_fill) and same(x.bid_envio,y.bid_fill),(i,x,y)
        assert set(sell.index)==set(d[k].i)
        print(k,'pares',len(buy),len(sell))
    denied=d['SCAN'][~d['SCAN'].i.isin(d['LIQ'].i)]
    labels=pd.read_csv(D/'senales.csv')[['i','motivo']]
    m=denied.merge(labels,on='i',validate='1:1')
    assert len(m)==len(denied)
    save(m.groupby('motivo').agg(n=('i','size'),ganadoras=('neto',lambda x:(x>0).sum()),neto=('neto','sum'),peor=('neto','min')).reset_index(),'excluidas')
if __name__=='__main__':
    p=proposal_table()
    d={};ev={}
    for k in ['SCAN','LIQ','LIM','BOTH']:
        if k in ('LIM','BOTH') and not Path(k+'.log.json').exists():break
        d[k],ev[k],_=check(k,p)
    if len(d)==4:pares(d,ev)

