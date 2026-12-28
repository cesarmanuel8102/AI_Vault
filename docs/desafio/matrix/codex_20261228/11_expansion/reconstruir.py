from prep import *
import pandas as pd
def hybrid():
    sales={x['tag'].split('|')[1]:x for x in js('ref/LIQ.orders.json') if x['tag'].startswith('X|')}
    buys={x['tag'].split('|')[1]:x for x in js('ref/BOTH.orders.json') if x['tag'].startswith('B|') and x['events'][-1]['status']=='filled'}
    assert len(buys)==30 and len(sales)==55
    rows=[]
    for i,x in buys.items():
        y=sales[i]
        a,b=(o['events'][-1] for o in [x,y])
        assert a['symbol']==b['symbol'] and a['time']<b['time']
        net=(b['fillPrice']-a['fillPrice'])*100-a['orderFeeAmount']-b['orderFeeAmount']
        rows.append(dict(i=int(i),dia=x['time'][:10],contrato=x['symbol']['value'],compra=a['fillPrice'],venta=b['fillPrice'],neto=round(net,2)))
    return pd.DataFrame(rows)
if __name__=='__main__':
    t=hybrid()
    print(t.groupby(t.dia.str[:4]).neto.agg(['sum','size','min','max']))
    print(t.neto.agg(['sum','size','min','max']))
    t.to_csv('resultado/hibrida_reconstruida.csv',index=False)

