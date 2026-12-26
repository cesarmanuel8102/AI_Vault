"""Verifica los tramos de control sin acceder a QuantConnect ni a precios privados."""
import csv
from datetime import datetime,timedelta
from decimal import Decimal as D
from pathlib import Path
from collections import Counter
import json, sys

root=Path(__file__).resolve().parent
if not (root/'comparacion.csv').exists():
    root=root/'amplio_qc'
def read(name):
    with (root/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def load_runs():
    if (root/'corridas_nativas.json').exists():
        return {x['corrida']:(x['parametros'],x['metricas'],x['estado'],x['backtestId']) for x in json.loads((root/'corridas_nativas.json').read_text(encoding='utf8'))}
    runs={}
    for f in root.glob('*-id.json'):
        output=root/(f.name[:-8]+'.json')
        if not output.is_file():continue
        d=json.loads(output.read_text())
        runs[f.name[:-8]]=d['parameterSet'],d['runtimeStatistics'],d['status'],d['backtestId']
    return runs

def dt(s):return datetime.strptime(s,'%Y%m%d').date()
def index(o):return o['fecha'],o['ticker'],o['senal_et'],o['media']
def verify(partial=False):
    runs=load_runs()
    trades=read('operaciones.csv')
    summary={s['brazo']:s for s in read('comparacion.csv')}
    rows=[]
    for start,end,N in [('20200101','20251231',1508),('20260101','20261218',243)]:
        window=start+'-'+end
        for kind in ('cap','etf'):
            ref='cartera-'+kind+'-'+window
            assert int(summary[ref]['sesiones'])==N
            if kind=='cap':parts=['baseamplia-cap-'+window]
            else:
                parts=sorted((k for k,v in runs.items() if k.startswith('baseamplia-etf-tramo-') and start<=v[0]['first']<=end),key=lambda k:runs[k][0]['first'])
                cash=D(100000)
                levels={}
                nextday=dt(start)
                dates=set()
                for k in parts:
                    p,s,status,bid=runs[k]
                    assert status.rstrip('.')=='Completed' and summary[k]['qc']==bid
                    assert dt(p['first'])==nextday and dt(p['last'])<=dt(end)
                    assert D(p['cash_carry'])==cash and json.loads(p['levels_carry'])==levels
                    levels=json.loads(s['Levels carry'])
                    nextday=dt(p['last'])+timedelta(days=1)
                    mask=int(s['Dates mask'],16)
                    d={dt(p['first'])+timedelta(days=i) for i in range(mask.bit_length()) if mask & (1<<i)}
                    assert len(d)==int(s['Membership days'])==int(s['Ranked sessions'])==int(summary[k]['sesiones'])
                    assert not (dates & d) and max(d)<nextday and all(t.weekday()<5 for t in d)
                    dates.update(d)
                    ops=[op for op in trades if op['brazo']==k]
                    assert all(dt(x['fecha'].replace('-','')) in d for x in ops)
                    cash+=sum((D(x['neto']) for x in ops),D(0))
                    assert abs(cash-D(s['Cash carry']))<=D('.011')
                if partial and nextday<=dt(end):
                    print('PENDIENTE',window,len(dates),'de',N)
                    continue
                assert len(dates)==N and nextday==dt(end)+timedelta(days=1)
                for year,n in Counter(t.year for t in dates).items():
                    key=f'rank-etf-{year}0101-{year}'+('1218' if year==2026 else '1231')
                    assert int(runs[key][1]['Days'])==int(runs[key][1]['ControlMatches'])==n
            selected=[op for op in trades if op['brazo']==ref]
            base=[op for op in trades if op['brazo'] in parts]
            wins=[op for op in base if D(op['neto'])>0]
            out=[op for op in wins if op['ticker']!=op['elegido_0925']]
            assert not set(map(index,out)) & set(map(index,selected))
            assert sum(int(summary[k]['entradas']) for k in parts)==len(base)
            assert sum(int(summary[k]['ganadoras']) for k in parts)==len(wins)
            net=sum((D(op['neto']) for op in base),D(0))
            worst=min((D(op['neto']) for op in base if D(op['neto'])<0),default=None)
            absent=sum(index(op) not in set(map(index,selected)) for op in wins)
            row=dict(ventana=window,universo=kind,sesiones=N,entradas_base=len(base),neto_base=f'{net:.2f}',peor_base=worst,ganadoras_base=len(wins),fuera_top1=len(out),sin_misma_senal_en_top1=absent,entradas_top1=len(selected),neto_top1=summary[ref]['neto'],peor_top1=min((D(x['neto']) for x in selected if D(x['neto'])<0),default=None))
            print(row)
            rows.append(row)
    if not partial:
        assert len(rows)==4
        with (root/'exclusiones_ampliadas.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
if __name__=='__main__':verify('--partial' in sys.argv)
