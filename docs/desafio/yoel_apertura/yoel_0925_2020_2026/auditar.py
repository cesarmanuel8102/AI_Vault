from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo
import csv,json
from lean.container import container
r=Path(__file__).resolve().parent
def num(x):return D(str(x).replace('$','').replace(',',''))
def save(name,rows):
    with (r/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def load(n):return json.loads((r/n).read_text())
def raw_orders(arm):
    f=r/(arm+'-ordenes.json')
    if f.exists():return load(f.name)
    orders={}
    for i in range(0,100000,100):
        page=container.api_client.post('backtests/orders/read',{**load(arm+'-id.json'),'start':i,'end':i+100})['orders']
        for o in page:orders[o['id']]=o
        if len(page)<100:break
    out=sorted(orders.values(),key=lambda o:o['id']);f.write_text(json.dumps(out));return out
metrics=[];trades=[]
for arm in ('todos','elegido','otros'):
    if not (r/(arm+'.json')).exists():continue
    data=load(arm+'.json');s=data['runtimeStatistics'];p=data['parameterSet']
    assert data['completed'] and not data['error'] and data['progress']==1
    assert p['arm']==arm and p['target_dte']=='0' and p['window']=='new' and p['take_profit']=='0.10' and p['allocation']=='0.1'
    assert all(int(s[k])==0 for k in ['Fresh entry depth unavailable','Entry exceeds displayed ask size','Close Rejects','Physical settlements'])
    assert num(s['Holdings'])==num(s['Unrealized'])==0
    open_positions={};detail=[]
    for o in raw_orders(arm):
        for e in o['events']:
            if e['status'].lower() not in ('filled','partiallyfilled'):continue
            assert o['securityType']==2
            sym=o['symbol']['value'];tag=o['tag'];qty=num(e['fillQuantity']);value=num(e['fillPrice']);fee=num(e.get('orderFeeAmount',0))
            if qty>0:
                fields=tag.split('|');ticker=fields[1]
                rank,signal=[next(v.partition('=')[2] for v in fields if v.startswith(k+'=')) for k in ['RANK','SIGNAL']]
                day=o['time'][:10];entry=datetime.fromisoformat(o['time'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York'))
                assert entry.hour*60+entry.minute>=570 and entry.date().isoformat()==day and sym.split()[1][:6]==day[2:].replace('-','')
                assert tag.startswith('ENTRY|') and sym not in open_positions
                assert arm=='todos' or ((ticker==rank)==(arm=='elegido') and rank!='NONE')
                op=dict(brazo=arm,ticker=ticker,contrato=sym,fecha=day,entrada_utc=o['time'],senal_et=signal,media=fields[4],elegido_0925=rank,contratos=qty,bruto=D(0),comisiones=D(0),neto=D(0))
                open_positions[sym]=[D(0),op]
            pos=open_positions[sym];pos[0]+=qty
            op=pos[1];op['bruto']-=100*qty*value;op['comisiones']+=fee
            if pos[0]==0:
                op['neto']=op['bruto']-op['comisiones'];detail.append(op);del open_positions[sym]
    assert not open_positions and len(detail)==int(s['Entries'])==int(s['Closed'])
    net=sum(t['neto'] for t in detail);fees=sum(t['comisiones'] for t in detail)
    assert abs(net-num(s['Net Profit']))<=D('.011') and abs(fees+num(s['Fees']))<=D('.011'),(net,s['Net Profit'],fees,s['Fees'])
    worst=min(detail,key=lambda x:x['neto']) if detail else {}
    row=dict(brazo=arm,entradas=len(detail),ganadoras=sum(t['neto']>0 for t in detail),neto=num(s['Net Profit']),peor=worst.get('neto'),contrato_peor=worst.get('contrato'),sin_0dte=s['No 0DTE Skips'],fees=fees,drawdown=data['statistics']['Drawdown'],qc=data['backtestId'])
    print(row,flush=True);metrics.append(row);trades.extend(detail)
if metrics:save('comparacion.csv',metrics)
if trades:save('operaciones.csv',trades)
if len(metrics)==3:
    base=[t for t in trades if t['brazo']=='todos'];excluded=[t for t in base if t['ticker']!=t['elegido_0925']]
    def key(t):return (t['ticker'],t['senal_et'],t['media'])
    actual={key(t) for t in trades if t['brazo']=='elegido'};original={key(t) for t in base}
    assert len(original)==len(base)
    for label,grp in [('excluidas_por_ranking',excluded),('retenidas_por_ranking',[t for t in base if t not in excluded]),('base_ausentes_en_cartera_elegida',[t for t in base if key(t) not in actual])]:
        print(label,len(grp),sum(t['neto']>0 for t in grp),sum(t['neto']<0 for t in grp),sum(t['neto'] for t in grp))
    print('nuevas_en_elegido',len(actual-original))
    if excluded:save('excluidas.csv',excluded)

