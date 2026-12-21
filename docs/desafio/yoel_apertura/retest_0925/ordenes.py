from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
from datetime import datetime,timezone
import json,csv,time
from lean.container import container
r=Path(__file__).resolve().parent
def money(x):return D(str(x).replace('$','').replace(',',''))
def write(name,rows):
    with (r/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def orders_for(name,ids):
    path=r/(name+'-ordenes.json')
    if path.exists():return json.loads(path.read_text())
    orders={}
    for i in range(0,100000,100):
        d=container.api_client.post('backtests/orders/read',{**ids,'start':i,'end':i+100})
        raw=d['orders']
        for o in raw:orders[o['id']]=o
        if len(raw)<100:break
    raw=list(orders.values());path.write_text(json.dumps(raw),encoding='utf8');return raw
results=[];ledger=[]
for group in ('ETF','TOP50'):
    arms=[]
    for arm in ('break','retest'):
        name=group+'-'+arm
        if not (r/(name+'.json')).exists():continue
        d=json.loads((r/(name+'.json')).read_text());s=d['runtimeStatistics']
        assert d['completed'] and not d['error'] and d['progress']==1 and s['Holdings']=='$0.00' and s['Unrealized']=='$0.00'
        assert all(int(s[k])==0 for k in ['Fresh entry depth unavailable','Entry exceeds displayed ask size','Close Rejects','Physical settlements'])
        p=d['parameterSet']
        assert p['group']==group and p['arm']==arm and p['allocation']=='0.1' and p['take_profit']=='0.10' and p['target_dte']=='0' and p['checks']=='m5'
        ids=json.loads((r/(name+'-id.json')).read_text())
        events=defaultdict(list)
        for o in orders_for(name,ids):
            symbol=o['symbol']['value']
            for e in o['events']:
                if e['status'].lower() in ('filled','partiallyfilled'):
                    events[symbol].append((o,e))
        records=[]
        for sym,ev in events.items():
            ev.sort(key=lambda pair:(pair[1]['time'],pair[0]['id']))
            buys=[(o,e) for o,e in ev if e['fillQuantity']>0]
            assert len(buys)==1 and buys[0][0]['tag'].startswith('ENTRY|'),sym
            assert all(o['securityType']==2 for o,e in ev),sym
            qty=sum(money(e['fillQuantity']) for o,e in ev)
            assert qty==0,(sym,qty,ev[-1])
            gross=sum(-money(e['fillPrice'])*money(e['fillQuantity'])*100 for o,e in ev)
            fee=sum(money(e.get('orderFeeAmount',0)) for o,e in ev)
            first=buys[0][0]['time']
            assert sym.split()[1][:6]==first[:10].replace('-','')[2:]
            records.append(dict(grupo=group,brazo=arm,contrato=sym,entrada_utc=first,contratos=buys[0][1]['fillQuantity'],ultima_salida_utc=datetime.fromtimestamp(ev[-1][1]['time'],timezone.utc).isoformat(),bruto=gross,fees=fee,neto=gross-fee))
        assert len(records)==int(s['Entries'])==int(s['Closed'])
        pnl=sum(t['neto'] for t in records);fees=sum(t['fees'] for t in records)
        assert abs(pnl-money(s['Net Profit']))<D('.011'),(name,pnl,s['Net Profit'])
        assert abs(fees+money(s['Fees']))<D('.011')
        worst=min(records,key=lambda t:t['neto'])
        res=dict(grupo=group,brazo=arm,entradas=len(records),neto=money(s['Net Profit']),peor=worst['neto'],contrato_peor=worst['contrato'],ganadoras=sum(t['neto']>0 for t in records),fees=fees,selecciones=s['Selected'],con_nivel=s['Eligible'],rupturas=s['Breaks'],vuelven=s['Returns'],recuperan=s['Reclaims'],sin_0dte=s['No 0DTE Skips'],expiraciones=s['Residual expirations'],drawdown=d['statistics']['Drawdown'],qc=d['backtestId'])
        results.append(res);arms.append(res);ledger.extend(records);print(res,flush=True)
    if len(arms)==2:
        assert all(arms[0][k]==arms[1][k] for k in ['selecciones','con_nivel','rupturas','vuelven','recuperan'])
        row=dict.fromkeys(results[0],'');row.update(grupo=group,brazo='efectivo',entradas=0,neto=0,fees=0)
        results.append(row)
if ledger:
    write('posiciones.csv',ledger);write('comparacion.csv',results)

