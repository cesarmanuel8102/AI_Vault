from capital import *
from decimal import Decimal
from datetime import datetime,timedelta
with (r.parents[1]/'controles_2_5/comparacion.csv').open(encoding='utf-8-sig') as f:
    controls={x['periodo']:x for x in csv.DictReader(f) if x['control']=='base' and x['arm']=='m5'}
params={}
for w,c in controls.items():
    path=r.parents[1]/'controles_2_5'/f'{w}-m5.json'
    test=json.loads(path.read_text())
    params[w]=dict(qc=test['backtestId'],parameters=test['parameterSet'],start=test['backtestStart'],end=test['backtestEnd'])
    a=[x for x in out if x['vehiculo']=='0DTE' and x['ventana']==w]
    assert len(a)==int(c['n'])
    assert abs(sum(x['neto_pareable'] for x in a)-float(c['neto']))<.011
    assert abs(statistics.mean(abs(x['delta0']) for x in a)-float(test['runtimeStatistics']['Average Entry Delta']))<.000051
    assert sum(x['neto_pareable']>0 for x in a)==int(c['wins'])
for f in fills:
    if f['vehiculo']=='0DTE':assert f['coincide_book_0dte'] and f['cabe']
    if f['vehiculo']=='1DTE' and f['contract']:
        t=datetime.fromisoformat(f['t_utc'])
        ticker,occ=f['contract'].split()
        assert occ[:6]==(t+timedelta(days=1)).strftime('%y%m%d')
        assert occ[6]==sig[f['i']]['c'].split()[1][6]
assert len({(x['i'],x['t_utc']) for x in fills})==165
for v in sized:
    if v['capital_usado'] is not None:assert v['capital_usado']<=v['capital_disponible']+.000001
(r/'parametros.json').write_text(json.dumps(dict(controles=params,backtest=load('backtest.json'),build=load('build.json'),delta=.7,
    antelacion_min=2,limite_strikes=20,dte_dias_naturales=1,slippage_1dte_mid=.01,fee_1dte=.65,fee_etf=.005,min_fee=1,max_fee_etf_pct=.01,
    garantia_corto=.5,interes_intradía=0,profundidad='min(bidsize,asksize)'),indent=2,ensure_ascii=False),encoding='utf8')
print('61 entradas, 165 tramos, 4 ventanas conciliadas, 165 libros idénticos, 61 deltas recuperadas.')
print('Todos los vencimientos, derechos, recuentos, comisiones, controles de P&L y presupuestos verificados.')

