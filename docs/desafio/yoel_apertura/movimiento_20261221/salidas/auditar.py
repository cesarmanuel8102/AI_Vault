from collections import Counter, defaultdict
from decimal import Decimal as D
from pathlib import Path
from datetime import datetime, timedelta
import csv
import json
import shutil

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parents[1] / 'controles_2_5'
WINDOWS = ('extra','replica','original','recent')
ETFS = ('DIA','GLD','IWM','QQQ','SPY','USO')
ARMS = ('M5','ATR')
ZERO = D(0)
def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), parse_float=D)
def money(x):
    return D(x.replace('$','').replace(',',''))
def save(name, rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
def percentage(x,y):
    return round(100*x/y,2) if y else None

def audit(bt,trace,variant):
    st=bt['runtimeStatistics']
    assert bt['completed'] and bt['progress']==1 and not bt['error']
    assert money(st['Holdings'])==money(st['Unrealized'])==0
    assert D(bt['statistics']['Start Equity'])==100000
    assert abs(money(st['Equity'])-100000-money(st['Net Profit']))<=D('.01')
    books={b[0]:b for b in trace['BOOK']}
    assert len(books)==len(trace['BOOK'])
    used=Counter()
    for oid,c,t,q,px,bid,ask,bs,az,depth in sorted(books.values()):
        assert 0<abs(q)<=depth==min(bs,az)-used[c,t]
        assert px>=ask-D('.0001') if q>0 else px<=bid+D('.0001')
        used[c,t]+=abs(q)
    groups=defaultdict(list)
    for tr in bt['totalPerformance']['closedTrades']:
        c=tr['symbols'][0]['value']
        t=tr['entryTime']
        assert t[:10]==tr['exitTime'][:10] and c.split()[-1][:6]==t[2:10].replace('-','')
        groups[c,t].append(tr)
    records={}
    used_orders=set()
    fees=ZERO
    for k,trades in groups.items():
        ids=sorted({oid for t in trades for oid in t['orderIds']})
        assert all(books[i][1]==k[0] for i in ids)
        assert not used_orders.intersection(ids)
        used_orders.update(ids)
        first=books[ids[0]]
        qty=first[3]
        assert qty>0 and sum(books[i][3] for i in ids)==0 and all(books[i][3]<0 for i in ids[1:])
        fee=sum(t['totalFees'] for t in trades)
        fees+=fee
        net=sum(t['profitLoss'] for t in trades)-fee
        gross_book=-sum(books[i][3]*books[i][4]*100 for i in ids)
        assert abs(gross_book-fee-net)<=D('.02')*qty
        records[k]=dict(qty=qty,px=first[4],net=net,fee=fee,oid=ids[0],sell_time=books[ids[1]][2])
    assert used_orders==set(books)
    assert len(records)==int(st['Entries'])==int(st['Closed'])
    assert abs(fees+money(st['Fees']))<=D('.02')*len(records)
    assert abs(sum(row['net'] for row in records.values())-money(st['Net Profit']))<=D('.02')*len(records)
    assert D(st['Max spent pct'])<=10 and int(st['Entry exceeds displayed ask size'])==int(st['Fresh entry depth unavailable'])==0
    if variant:
        snapshots={row[0]:row for row in trace['ATRIN']}
        assert {v['oid'] for v in records.values()}==set(snapshots) and len(trace['ATRIN'])==len(records)
        hits={(c,t):(direction,ref,now,atr) for c,t,direction,ref,now,atr in trace['ATRHIT']}
        assert len(hits)==len(trace['ATRHIT'])==int(st['Target Exits'])
        for (contract,entry),v in records.items():
            _,ticker,sig,atr,direction,ref=snapshots[v['oid']]
            assert ticker==contract.split()[0] and direction in (-1,1) and atr>0 and ref>0
            v.update(signal=sig,atr=atr,direction=direction,ref=ref,hit=False,spot_hit='')
            if (contract,v['sell_time']) in hits:
                d,b,now,a=hits.pop((contract,v['sell_time']))
                assert (d,b,a)==(direction,ref,atr) and d*(now-b)>=D('.5')*atr-D('1e-10')
                v.update(hit=True,spot_hit=now)
        assert not hits
    return records

def main():
    controls=ROOT/'control_archivado'
    controls.mkdir(exist_ok=True)
    arms={}
    details=[]
    daily_rows=[]
    funds=[]
    summary=[]
    metadata=[]
    signal_counts=[]
    for w in WINDOWS:
        for suffix in ('.json','-id.json','-trace.json'):
            name=w+'-m5'+suffix
            if not (controls/name).exists(): shutil.copyfile(ARCHIVE/name,controls/name)
            assert (controls/name).read_bytes()==(ARCHIVE/name).read_bytes()
        for arm in ARMS:
            prefix=controls/(w+'-m5') if arm=='M5' else ROOT/w
            bt=load(prefix.with_suffix('.json'))
            tr=load(prefix.with_name(prefix.name+'-trace.json'))
            ids=load(prefix.with_name(prefix.name+'-id.json'))
            assert ids['backtestId']==bt['backtestId']
            st=bt['runtimeStatistics']
            if arm=='M5':
                control=bt
            assert all(bt[k]==control[k] for k in ('parameterSet','backtestStart','backtestEnd'))
            for label in ('Signals','MA20 Signals','MA40 Signals','MA100 Signals','MA200 Signals','Repeated qualifying signals','No 0DTE Skips','Quote Skips','Economics Skips','Quality Skips','Entries'):
                signal_counts.append(dict(window=w,arm=arm,metric=label,value=int(st[label])))
            assert sum(int(st['MA'+str(n)+' Signals']) for n in (20,40,100,200))==int(st['Signals'])
            rec=audit(bt,tr,arm=='ATR')
            arms[w,arm]=rec,st
            metadata.append(dict(window=w,arm=arm,**ids,signals=st['Signals'],positions=len(rec),targets=st['Target Exits'],failure=st['Failure Exits'],time=st['Time Exits'],fees=st['Fees'],partials=st['Exits in blocks'],drawdown=bt['statistics']['Drawdown'],net=st['Net Profit'],net_fills=sum(v['net'] for v in rec.values())))
        a,b=[arms[w,x][0] for x in ARMS]
        for k in sorted(set(a)|set(b),key=lambda k:k[1]):
            x,y=a.get(k,{}),b.get(k,{})
            details.append(dict(window=w,contract=k[0],entry_utc=k[1],qty_M5=x.get('qty',''),qty_ATR=y.get('qty',''),fill_M5=x.get('px',''),fill_ATR=y.get('px',''),net_M5=x.get('net',''),net_ATR=y.get('net',''),delta=y.get('net',0)-x.get('net',0),signal_ET=y.get('signal',''),atr=y.get('atr',''),direction=y.get('direction',''),ref_fill=y.get('ref',''),hit=y.get('hit',''),spot_hit=y.get('spot_hit','')))
    for window in (*WINDOWS,'TOTAL'):
        scope=WINDOWS if window=='TOTAL' else (window,)
        row=dict(window=window)
        day_values={}
        for arm in ARMS:
            rec={k:v for w in scope for k,v in arms[w,arm][0].items()}
            days=Counter()
            pnl=Counter({t:ZERO for t in ETFS})
            for (c,t),v in rec.items():
                days[t[:10]]+=v['net']
                pnl[c.split()[0]]+=v['net']
            day_values[arm]=days
            by_day=sorted(days,key=days.get,reverse=True)
            gains=[days[d] for d in by_day if days[d]>0]
            worst=min(rec,key=lambda k:rec[k]['net'])
            top=max(pnl,key=pnl.get)
            losses=sorted(d for d in days.values() if d<0)
            winning_positions=sorted((v['net'] for v in rec.values() if v['net']>0),reverse=True)
            net=sum(money(arms[w,arm][1]['Net Profit']) for w in scope)
            values=dict(net=net,signals=sum(int(arms[w,arm][1]['Signals']) for w in scope),entries=len(rec),wins=sum(v['net']>0 for v in rec.values()),worst_trade=rec[worst]['net'],worst_contract=worst[0],worst_day=days[by_day[-1]],worst_date=by_day[-1],best_day=days[by_day[0]],best_date=by_day[0],best_day_pct_positive=percentage(sum(gains[:1]),sum(gains)),top3_days_pct_positive=percentage(sum(gains[:3]),sum(gains)),net_ex_best=net-days[by_day[0]],top_ETF=top,top_ETF_pct_positive=percentage(max(pnl.values()),sum(x for x in pnl.values() if x>0)))
            values.update(worst_day_pct_losses=percentage(sum(losses[:1]),sum(losses)),worst3_days_pct_losses=percentage(sum(losses[:3]),sum(losses)),top3_positions_pct_gains=percentage(sum(winning_positions[:3]),sum(winning_positions)))
            row.update({k+'_'+arm:v for k,v in values.items()})
            funds.extend(dict(window=window,arm=arm,ETF=t,net=pnl[t]) for t in ETFS)
        a={k:v for w in scope for k,v in arms[w,'M5'][0].items()}
        b={k:v for w in scope for k,v in arms[w,'ATR'][0].items()}
        common=set(a)&set(b)
        row.update(common=len(common),entries_added=len(set(b)-common),entries_lost=len(set(a)-common),winners_lost=sum(a[k]['net']>0>=b[k]['net'] for k in common),winners_gained=sum(b[k]['net']>0>=a[k]['net'] for k in common),changed_entry_price=sum(a[k]['px']!=b[k]['px'] for k in common))
        row['delta']=row['net_ATR']-row['net_M5']
        da,db=[day_values[arm] for arm in ARMS]
        differences={t:db[t]-da[t] for t in sorted(set(da)|set(db))}
        best=max(differences,key=differences.get)
        row.update(best_delta_day=best,best_delta=differences[best],delta_ex_best=row['delta']-differences[best])
        worst_delta=min(differences,key=differences.get)
        row.update(worst_delta_date=worst_delta,worst_delta=differences[worst_delta],delta_ex_worst=row['delta']-differences[worst_delta])
        if window!='TOTAL':
            daily_rows.extend(dict(window=window,date=t,M5=da[t],ATR=db[t],delta=v) for t,v in differences.items())
        summary.append(row)
    for filename,data in [('comparacion.csv',summary),('operaciones.csv',details),('dias.csv',daily_rows),('concentracion_etf.csv',funds),('validacion_QC.csv',metadata),('senales.csv',signal_counts)]:
        save(filename,data)
    print('Cuatro pares validados', summary[-1], flush=True)
if __name__=='__main__':
    main()





