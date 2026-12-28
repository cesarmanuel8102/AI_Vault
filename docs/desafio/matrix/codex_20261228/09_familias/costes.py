from auditar import *
def main():
    ops=pd.read_csv(dst/'operaciones.csv')
    d=ops[ops.grupo=='S'].copy()
    raw={o['id']:o for o in js('SCAN.orders.json')}
    vals=[]
    for r in d.itertuples():
        orders=[raw[int(n)] for n in r.ids.split()]
        assert len(orders)==2
        e,x=[o['orderSubmissionData'] for o in orders]
        assert orders[0]['tag'][0]=='E' and orders[1]['tag'][0]=='X'
        be,ae,bx,ax=e['bidPrice'],e['askPrice'],x['bidPrice'],x['askPrice']
        assert same((ae-be+ax-bx)*50,r.cruce) and same((bx-ae)*100-2,r.neto)
        vals.append([be,ae,bx,ax,50*(ae-be),50*(ax-bx)])
    d[['bid_e','ask_e','bid_x','ask_x','coste_entrada','coste_salida']]=vals
    save(d,'costes_adicionales')
    a=d.groupby('anio').agg(entradas=('i','size'),medio=('medio','sum'),entrada=('coste_entrada','sum'),salida=('coste_salida','sum'),comisiones=('fee','sum'),neto=('neto','sum'),peor=('neto','min')).reset_index()
    save(a,'costes_anuales')
    print(a.to_string(index=False));print(d.nsmallest(1,'neto').to_string(index=False));print(d[['medio','coste_entrada','coste_salida','fee','neto']].sum())
if __name__=='__main__':main()
