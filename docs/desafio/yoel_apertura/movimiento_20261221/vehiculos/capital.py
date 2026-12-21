from report import *
# Additional capital-matched diagnostic. Size depends only on the entry quote and
# archived cash debit. Reject any later partial requiring a fractional unit.
sized=[]
for p in out:
    m=p['vehiculo']
    if m not in ('ETF','1DTE'):continue
    i=p['i']; s=sig[i]
    seq=[x for x in fills if x['i']==i and x['vehiculo']==m]
    entry=seq[0]
    cap=p['capital_control']
    qty0=s['orders'][0][1]
    side=1 if entry['qty']>=0 else -1
    mult=100 if m=='1DTE' else 1
    def fee(n,price):
        return max(1,.65*n) if m=='1DTE' else min(.01*n*price,max(1,.005*n))
    price=entry['precio']
    n=0;state=p['estado'];net=None;spent=None; exp=None
    if price is not None:
        unit=price*mult*(.5 if side<0 else 1)
        n=int(cap/unit)
        while n and n*unit+fee(n,price)>cap:n-=1
        spent=n*unit+fee(n,price) if n else 0
        exp=p['exposicion_delta_usd']*n/abs(entry['qty'])
        if not n:state='NO_CABE_UNIDAD'
        elif any(n*abs(q)%qty0 for _,q in s['orders']):state='FRACCION_INDIVISIBLE'
        elif any(x['precio'] is None for x in seq):state='SIN_COTIZACION'
        elif any(n*abs(q)//qty0>x['profundidad'] for x,(_,q) in zip(seq,s['orders'])):state='TAMANO_INSUFICIENTE'
        else:
            state='OK';net=0.
            for x,(_,q) in zip(seq,s['orders']):
                units=n*q//qty0*side
                net-=units*mult*x['precio']+fee(abs(units),x['precio'])
    sized.append(dict(i=i,ventana=p['ventana'],vehiculo=m,estado=state,unidades=n if price else None,capital_disponible=cap,
                      capital_usado=spent,exposicion_delta_usd=exp,neto=net,neto_control=s['net'] if net is not None else None))
save('igual_capital.csv',sized)
caps=[]
for w in ['extra','replica','original','recent','TOTAL']:
    for m in ['ETF','1DTE']:
        a=[p for p in sized if p['vehiculo']==m and (w=='TOTAL' or p['ventana']==w)]
        ok=[p for p in a if p['estado']=='OK']
        caps.append(dict(ventana=w,vehiculo=m,n=len(a),pares=len(ok),neto=sum(p['neto'] for p in ok) if ok else None,
                         control=sum(p['neto_control'] for p in ok) if ok else None,estados=json.dumps(Counter(p['estado'] for p in a))))
save('ventanas_igual_capital.csv',caps)

