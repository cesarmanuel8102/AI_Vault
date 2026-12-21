from pathlib import Path
from collections import defaultdict,Counter
from itertools import combinations
import math,csv,json,statistics
r=Path(__file__).resolve().parent
def load(n):return json.loads((r/n).read_text())
def save(n,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (r/n).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=fields);out.writeheader();out.writerows(rows)
sig=load('signals.json')
choice={i:row for i,*row in load('SEL.json')}
legs={(i,t):row for i,t,*row in load('LEG.json')}
with (r/'archive.csv').open() as f: books={(int(x['i']),x['t'][:19]):x for x in csv.DictReader(f)}
assert len(legs)==len(books)==165 and set(legs)==set(books) and len(choice)==61
assert load('qc_result.json')['statistics']['Total Orders']=='0'
out=[]; fills=[]; periods=[]; paired=[]
for s in sig:
    i,w,c,orders=(s[k] for k in ('i','w','c','orders'))
    chain,listed,quoted,d0,one,d1=choice[i]
    ticker,occ=c.split()
    side=1 if occ[6]=='C' else -1
    assert not d0 or d0*side>0
    shares=math.floor(abs(d0 or .70)*100+.5)
    units=orders[0][1]
    divisor=math.gcd(*(abs(q) for t,q in orders))
    cap0=units*100*float(books[i,orders[0][0]]['px'])
    orders_qc={x['id']:x for x in load(w+'-orders.json')['orders']}
    def archive_fee(t):
        order=orders_qc[int(books[i,t]['oid'])]
        events=[e for e in order['events'] if e['status']=='filled']
        assert sum(e['fillQuantity'] for e in events)==int(books[i,t]['q'])
        return sum(e.get('orderFeeAmount',0) for e in events)
    entry_fee=archive_fee(orders[0][0])
    assert abs(sum(archive_fee(t) for t,q in orders)-s['fees'])<.01
    cap0+=entry_fee
    for mode in ['0DTE','efectivo','ETF','1DTE']:
        fees=spread=slip=flow=0.
        missing=thin=0
        cap=exposure=price_unit=min_block=None
        for t,q in orders:
            q_orig,eq,opt,z=legs[i,t]
            h=books[i,t]; assert int(h['q'])==q==q_orig
            book=[float(h['b']),float(h['a']),int(h['bs']),int(h['az'])]
            fee=fill=None
            delta0=d0 if d0 else side*.70
            mid_eq=(eq[0]+eq[1])/2 if eq else None
            if mode=='efectivo':
                if q>0:cap=cap0;exposure=0
                continue
            quote=book if mode=='0DTE' else eq if mode=='ETF' else opt
            n=q*shares*side if mode=='ETF' else q
            mult=1 if mode=='ETF' else 100
            depth=min(quote[2:]) if quote else None
            if quote:
                b,a=quote[:2];mid=(a+b)/2
                cross=a if n>0 else b
                fill=float(h['px']) if mode=='0DTE' else cross+(mid*.01*(1 if n>0 else -1) if mode=='1DTE' else 0)
                fee=archive_fee(t) if mode=='0DTE' else max(1,.65*abs(n)) if mode=='1DTE' else min(.01*abs(n)*fill,max(1,.005*abs(n)))
                fees+=fee
                flow-=n*mult*fill+fee
                spread+=abs(n)*mult*abs(cross-mid)
                slip+=n*mult*(fill-cross)
                thin+=abs(n)>depth
                if q>0:
                    cap=cap0 if mode=='0DTE' else abs(n)*fill*mult*(.5 if n<0 else 1)+fee
                    price_unit=fill*mult*(.5 if n<0 else 1)
                    block=abs(n)//divisor if mode!='ETF' else units//divisor
                    min_block=price_unit*block
            else:missing+=1
            if q>0 and mid_eq:
                sensitivity=n if mode=='ETF' else units*100*(delta0 if mode=='0DTE' else d1) if mode!='1DTE' or d1 else None
                exposure=sensitivity*mid_eq if sensitivity is not None else None
            fills.append(dict(i=i,ventana=w,vehiculo=mode,t_utc=t,qty=n,contract=c if mode=='0DTE' else ticker if mode=='ETF' else one,
                              bid=quote[0] if quote else None,ask=quote[1] if quote else None,bidsize=quote[2] if quote else None,asksize=quote[3] if quote else None,
                              precio=fill,comision=fee,profundidad=depth,cabe=abs(n)<=depth if quote else None,
                              coincide_book_0dte=(z==book if z else None) if mode=='0DTE' else None))
        if mode=='0DTE':
            fees=s['fees']
            assert abs(flow-s['net'])<=.021*units
        state='OK'
        if mode=='1DTE' and not one:
            state='CADENA_AUSENTE' if not chain else 'NO_LISTADO_QC' if not listed else 'SIN_CANDIDATO_COTIZADO_CON_DELTA'
        elif missing:state='SIN_COTIZACION'
        elif thin:state='TAMANO_INSUFICIENTE'
        val=s['net'] if mode=='0DTE' else flow if not missing else None
        out.append(dict(i=i,ventana=w,utc=orders[0][0],subyacente=ticker,vehiculo=mode,estado=state,referencia=c,contrato_1dte=one,
                        strikes_listados=listed,candidatos_validos=quoted,delta0=d0,delta1=d1,acciones_por_contrato=shares,delta_proxy=d0 is None,
                        tramos=len(orders),sin_quote=missing,tramos_exceso=thin,neto_pareable=val if state=='OK' else None,neto_indicativo=val,
                        comisiones=fees if val is not None else None,media_horquilla_usd=spread if val is not None else None,deslizamiento_usd=slip if val is not None else None,
                        exposicion_delta_usd=exposure,capital_entrada=cap,capital_control=cap0,dentro_capital_control=cap<=cap0 if cap else None,
                        minimo_unidad_antes_comision=price_unit,minimo_bloque_proporcional_antes_comision=min_block,cap_supera_100k=cap>100000 if cap else None))
save('tramos.csv',fills);save('operaciones.csv',out)
for w in ['extra','replica','original','recent','TOTAL']:
    rows=[v for v in out if w=='TOTAL' or v['ventana']==w]
    for m in ['0DTE','efectivo','ETF','1DTE']:
        a=[v for v in rows if v['vehiculo']==m]
        ok=[v for v in a if v['estado']=='OK']
        prices=[v for v in a if v['neto_indicativo'] is not None]
        caps=[v['capital_entrada'] for v in a if v['capital_entrada'] is not None]
        periods.append(dict(ventana=w,vehiculo=m,n=len(a),pares=len(ok),neto=sum(v['neto_pareable'] for v in ok) if ok else None,
                            con_precio=len(prices),neto_indicativo=sum(v['neto_indicativo'] for v in prices) if prices else None,
                            capital_mediana=statistics.median(caps) if caps else None,capital_max=max(caps,default=None),
                            superan_100k=sum(v>100000 for v in caps),dentro_capital_control=sum(v['dentro_capital_control']==True for v in a),
                            estados=json.dumps(Counter(v['estado'] for v in a))))
    for m,n in combinations(['0DTE','efectivo','ETF','1DTE'],2):
        a,b=[{v['i']:v['neto_pareable'] for v in rows if v['vehiculo']==mode and v['estado']=='OK'} for mode in (m,n)]
        keys=sorted(a.keys()&b.keys());x=sum(a[k] for k in keys);y=sum(b[k] for k in keys)
        paired.append(dict(ventana=w,a=m,b=n,n=len(keys),neto_a=x if keys else None,neto_b=y if keys else None,diferencia_b_a=y-x if keys else None,
                           superior_b=sum(b[k]>a[k] for k in keys),inferior_b=sum(b[k]<a[k] for k in keys),ids=' '.join(map(str,keys))))
save('ventanas.csv',periods);save('pareadas.csv',paired)


