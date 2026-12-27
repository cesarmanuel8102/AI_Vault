from episodios import *
import hashlib,sys
from pathlib import Path
def usd(v):return float(str(v).replace(',','').replace('$',''))
tags='F1 F2 F3 M3 DIR PAN GLD CAL ITM'.split()
def reunir(ref=False):
 rows=yoel()+elon()
 audit=[]
 for tag in tags:
  if ref and tag=='M3':continue
  key=('ref' if ref else '')+tag
  path=Path(key+'.orders.json')
  if not path.exists():
   audit.append(dict(familia=tag,estado='pendiente' if not Path(key+'.failed.json').exists() else 'error_QC'));continue
  q=leer(key+'.qc.json')
  meta=leer(key+'.id.json')
  assert meta['backtestId']==q['backtestId'] and q['progress']==1 and q['completed']
  if not ref:
   assert meta['sha256']==hashlib.sha256(Path(key+'.py').read_bytes()).hexdigest()
   assert meta['protocol']==hashlib.sha256(Path('PROTOCOLO.md').read_bytes()).hexdigest()
  orders=leer(path)
  assert len(set(o['id'] for o in orders))==len(orders)
  rt=q['runtimeStatistics']
  ev=eventos(orders);g,pend=separar(ev,tag)
  cash=sum(e['bruto']-e['fee'] for e in ev)
  start=usd(q['statistics']['Start Equity']);final=usd(q['statistics']['End Equity'])
  delta=round(final-start-cash-usd(rt['Holdings']),4)
  bruto_cerrado=round(sum(e['bruto'] for x in g for e in x),4)
  com_cerrada=round(sum(e['fee'] for x in g for e in x),4)
  neto_cerrado=round(bruto_cerrado-com_cerrada,4)
  if not ref and tag in ['M3','CAL']:
   check=leer(key+'.realizado.json')
   assert check['backtestId']==meta['backtestId']
   assert abs(bruto_cerrado-float(check['bruto']))<.01 and abs(com_cerrada-float(check['fees']))<.01
   if tag=='M3':assert len(g)==136 and not pend
   if pend:
    # QC Holdings for a non-flat book is not a signed liquidation value.
    # Reconcile closed trades directly against QC's tradeStatistics and the open order fees against Net Profit.
    assert tag=='CAL' and len(pend)==1 and len(pend[0][0])==4
    delta=round(bruto_cerrado-abs(usd(rt['Fees']))-usd(rt['Net Profit']),4)
  err_fee=round(sum(e['fee'] for e in ev)-abs(usd(rt['Fees'])),4)
  exp=[x for x in g if str(x[0]['t'])[:10]>='2024-01-01']
  rec=[]
  for x in exp:
   try:r=episodio(tag,x)
   except (ValueError,AssertionError,IndexError) as e:
    print('NO CLASIFICADO',tag,x[0]['id'],str(e)[:40]);r=None
   if r:rec.append(r)
  status='OK' if abs(delta)<.02 and abs(err_fee)<.02 else 'descuadre'
  if ev and not any(e['fee']>0 for e in ev):status='sin_comision'
  if not exp and status=='OK':status='sin_cierres'
  audit.append(dict(familia=tag,estado=status,ordenes=len(orders),invalidas=sum(o['status']==7 for o in orders),cerradas=len(exp),abiertas=len(pend),completas=len(rec),inicio=start,fin=final,neto_qc=final-start,neto_cerrado=neto_cerrado,fee_cerrada=com_cerrada,control="realizado" if pend else "patrimonio",descuadre=delta,descuadre_fee=err_fee,desde=q['backtestStart'],hasta=q['backtestEnd'],proyecto=q['projectId'],id=q['backtestId']))
  if status=='OK':rows.extend(rec)
 return pd.DataFrame(rows),pd.DataFrame(audit)
def preparar(a):
 a=a.copy().sort_values(['inicio','familia','contrato'])
 # Economically identical signals at the same moment only count once (F1 before F3).
 a['duplicada']=a.duplicated(['inicio','contrato'])
 a['dia']=a.inicio.dt.tz_convert(et).dt.tz_localize(None).dt.normalize()
 a['anio']=a.dia.dt.year
 a['stress']=a.neto-a.fee-a.extra
 return a
def features(x):
 # Benchmark chart points carry QC timestamps. Use a lag of at least one complete calendar day.
 paths=[Path('bench_41245591.json')]
 for p in paths:
  if not p.exists():continue
  b=pd.DataFrame(leer(p),columns=['t','precio'])
  b.index=pd.to_datetime(b.t,unit='s',utc=True).dt.normalize().dt.tz_localize(None)
  b=b[~b.index.duplicated()].sort_index()
  ext=pd.DataFrame(leer('bench_41593452.json'),columns=['t','precio'])
  ext.index=pd.to_datetime(ext.t,unit='s',utc=True).dt.normalize().dt.tz_localize(None)
  # splice daily returns at the common timestamp, never a ratio of disjoint levels
  assert b.index.max() in ext.index
  ext.precio*=b.precio.iloc[-1]/ext.loc[b.index.max(),'precio']
  b=pd.concat([b,ext.loc[ext.index>b.index.max()]])
  if (x.dia.max()-b.index.max()).days>4 or b.index.min()>x.dia.min()-pd.Timedelta(days=32):continue
  lag=pd.DataFrame(dict(tend=b.precio.pct_change(28),vol=b.precio.pct_change().rolling(28).std()))
  lag=lag.reindex(x.dia-pd.Timedelta(days=2),method='ffill',tolerance=pd.Timedelta(days=4))
  if lag.isna().any().any():continue
  x['tend']=lag.tend.values;x['vol']=lag.vol.values
  return ['tend','vol'],'41245591+41593452'
 return [],'sin benchmark completo'
def pronosticar(x,features):
 x=x.copy()
 x['corte']=x.dia.dt.to_period('Q').dt.start_time
 x['logriesgo']=np.log1p(x.riesgo)
 x['logspread']=np.log1p(x.horquilla)
 x['logdias']=np.log1p(x.dte)
 x['logprima']=np.sign(x.prima)*np.log1p(x.prima.abs())
 cols=['lado','logdias','logprima','logspread','logriesgo']+features
 out=[]
 for cut in sorted(x.corte.unique()):
  if cut.year<2025:continue
  train=x[x.fin<cut.tz_localize(et).tz_convert('UTC')]
  test=x[x.corte==cut].copy()
  assert len(train)>0 and train.fin.max()<test.inicio.min()
  by=train.groupby('familia').ret.agg(['sum','count'])
  y=train.ret.to_numpy();mu=y.mean()
  test['n_train']=len(y);test['global']=mu
  test['hist']=test.familia.map((by['sum']+10*mu)/(by['count']+10)).fillna(mu)
  def design(v):
   return np.column_stack([v[cols].to_numpy(dtype=float)]+[(v.familia==k).astype(float).values for k in by.index])
  z=design(train);u=design(test)
  sd=z.std(0);sd[sd<1e-9]=1
  u=(u-z.mean(0))/sd;z=(z-z.mean(0))/sd
  beta=np.linalg.solve(z.T@z+20*np.eye(z.shape[1]),z.T@(y-mu))
  test['matrix']=mu+u@beta
  test['todas']=1.
  assert np.isfinite(test.matrix).all()
  out.append(test)
 return pd.concat(out)
def cartera(x,k,stress=False):
 balance=10000.;libre=None;orders=[]
 for r in x.sort_values(['inicio',k,'familia','contrato'],ascending=[True,False,True,True]).to_dict('records'):
  if r[k]<=0 or (libre is not None and r['inicio']<=libre):continue
  # Fills qualified on modelled cash at entry. Never exclude an assignment using hindsight.
  cap=r['reserva']
  if r['familia']=='GLD':cap=max(cap,max(parse(s[1:])[3] for s in r['contrato'].split(';') if s[0]=='-')*100*r['cantidad'])
  if cap>balance:continue
  p=r['stress' if stress else 'neto']
  if not np.isfinite(p):return None
  libre=r['fin'];balance+=p
  orders.append(dict(r,brazo=k,escenario='tension' if stress else 'base',saldo=balance,pnl=p))
 return pd.DataFrame(orders,columns=list(x.columns)+['brazo','escenario','saldo','pnl'])
def metricas(x):
 dif=[]
 for per,y in [('2025',x[x.anio==2025]),('2026',x[x.anio==2026]),('total',x)]:
  if not len(y):continue
  for k in ['global','hist','matrix']:
   mse=((y.ret-y[k])**2).mean()
   base=((y.ret-y['hist'])**2).mean()
   dif.append(dict(periodo=per,brazo=k,n=len(y),mse=mse,r2_hist=1-mse/base if base else np.nan,signo=((y.ret>0)==(y[k]>0)).mean(),positivas=sum(y[k]>0)))
 return pd.DataFrame(dif)
def economia(x):
 filas=[]; trades=[]
 for stress in [False,True]:
  for k in ['todas','global','hist','matrix']:
   c=cartera(x,k,stress)
   if c is None:
    filas.append(dict(periodo='total',brazo=k,escenario='tension',estado='datos insuficientes'));continue
   if len(c):trades.append(c)
   for per,y in [('2025',c[c.anio==2025]),('2026',c[c.anio==2026]),('total',c)]:
    n=len(y);p=y.pnl.sum()
    filas.append(dict(periodo=per,brazo=k,escenario='tension' if stress else 'base',estado='asignacion_revisar' if y.obs.eq('asignacion').any() else 'replay',n=n,neto=p,peor=y.pnl.min() if n else None,sin_mejor=p-max(0,y.pnl.max()) if n else 0,ganadoras=sum(y.pnl>0)))
 return pd.DataFrame(filas),pd.concat(trades) if trades else pd.DataFrame()
def bootstrap(x):
 v=pd.DataFrame(dict(error=(x.ret-x['matrix'])**2,base=(x.ret-x['hist'])**2))
 m=v.groupby(x.dia.dt.to_period('M')).sum().to_numpy()
 r=np.random.default_rng(20261226)
 a=m[r.integers(0,len(m),(5000,len(m)))].sum(1)
 vals=1-a[:,0]/a[:,1]
 return dict(meses=len(m),inf=np.quantile(vals,.025),sup=np.quantile(vals,.975),fraccion=(vals>0).mean())
def evaluar(ref=False):
 d=Path('referencia' if ref else 'definitivo');d.mkdir(exist_ok=True)
 a,q=reunir(ref);a=preparar(a)
 q.to_csv(d/'qc.csv',index=False)
 a.to_csv(d/'episodios.csv',index=False)
 a.groupby(['familia','anio']).neto.agg(['size','sum','min']).to_csv(d/'origen.csv')
 print(q[['familia','estado','cerradas','abiertas','completas','descuadre']].to_string(index=False),flush=True)
 if q.estado.eq('pendiente').any():return
 a=a[~a.duplicada].copy()
 feat,bench=features(a)
 print('benchmark',bench)
 score=[];cash=[];b=[]
 for label,exclude in [('principal',['M3']),('sin_Yoel',['M3','YC','YE']),('sin_ELON',['M3','ELON']),('sin_sonda',['M3','DIR']),('sin_GLD',['M3','GLD']),('sin_CAL',['M3','CAL']),('con_M3',[])]:
  if label=='con_M3' and 'M3' not in a.familia.values:continue
  z=a[~a.familia.isin(exclude)]
  x=pronosticar(z,feat)
  sc=metricas(x);ca,tr=economia(x)
  score.append(sc.assign(variante=label));cash.append(ca.assign(variante=label))
  b.append(dict(variacion=label,benchmark=bench,**bootstrap(x)))
  if label=='principal':
   x.to_csv(d/'predicciones.csv',index=False);tr.to_csv(d/'cartera.csv',index=False)
 pd.concat(score).to_csv(d/'prediccion.csv',index=False)
 pd.concat(cash).to_csv(d/'economia.csv',index=False)
 pd.DataFrame(b).to_csv(d/'incertidumbre.csv',index=False)
 print('RESULTADO',d,flush=True)
if __name__=='__main__':evaluar('ref' in sys.argv)
