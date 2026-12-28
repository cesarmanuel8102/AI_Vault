from cuentas import *
def check(tag):
    h=js(tag+'.qc.json')
    assert h['completed'] and h['progress']==1
    orders=js(tag+'.orders.json')
    assert len(orders)==int(h['statistics']['Total Orders'])
    prior={(q['tag'],q['symbol']['id']):(q['time'],q['quantity'],q['price']) for q in js('ref/AMP.orders.json')}
    groups=defaultdict(list)
    for o in orders:
        sig=(o['tag'],o['symbol']['id'])
        if sig in prior:assert prior.pop(sig)==(o['time'],o['quantity'],o['price'])
        i=int(o['tag'].split('|')[1])
        groups[i].append(o)
    assert not prior
    rec=[]
    for i,(a,b) in sorted(groups.items()):
        assert a['quantity']==1 and b['quantity']==-1 and a['symbol']['id']==b['symbol']['id']
        x,y=[o['events'][-1] for o in (a,b)]
        assert all(z['status']=='filled' and z['orderFeeAmount']==1 for z in (x,y))
        rec.append(dict(i=i,dia=panel.loc[i].dia,ticker=a['symbol']['value'].split()[0],origen='nueva' if prev[i][4]=='CASH' else 'base',neto=round(100*(y['fillPrice']-x['fillPrice'])-2,6)))
    t=pd.DataFrame(rec)
    assert equal(t.neto.sum()+10000,money(h['statistics']['End Equity']))
    print(tag,'saldo',money(h['statistics']['End Equity']))
    print(t.groupby('origen').neto.agg(['size','sum','min','max']))
    print(t[t.origen=='nueva'].groupby(t.dia.str[:4]).neto.agg(['size','sum','min']))
if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:check(tag)

