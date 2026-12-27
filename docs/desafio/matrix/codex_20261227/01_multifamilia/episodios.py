from construir import repo,root
import pandas as pd,numpy as np, re,json
from pathlib import Path
from collections import Counter,defaultdict
et='America/New_York'
base=repo/'yoel_apertura/ampliacion_en_curso'
def leer(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def parse(s):
 m=re.fullmatch(r'(.+?)\s*(\d{6})([CP])(\d{8})',s)
 if not m:raise ValueError(s)
 return (m[1].strip(),pd.Timestamp('20'+m[2]),1 if m[3]=='C' else -1,int(m[4])/1000)
def registro(tag,t,end,key,qty,prima,spread,riesgo,lado,dte,bruto,fee,extra,real,obs='',absrisk=None):
 assert end>=t and riesgo>0 and qty>0 and fee>=0
 return dict(familia=tag,inicio=t,fin=end,contrato=key,cantidad=qty,prima=prima,horquilla=spread,riesgo=riesgo,lado=lado,dte=dte,bruto=bruto,fee=fee,extra=extra,neto=bruto-fee,reserva=absrisk if absrisk is not None else riesgo*qty,ret=(bruto-fee)/(riesgo*qty),real=real,obs=obs)
def yoel():
 a=pd.read_csv(base/'operaciones.csv')
 a=a[a.brazo.str.match('baseamplia-cap-(20200101-20251231|20260101-20261218)$|baseamplia-etf-tramo-')]
 assert len(a)==753
 f=pd.read_csv(base/'fills_qc.csv').groupby(['cartera','opcion_origen'])
 ret=[]
 for r in a[a.fecha>='2024'].itertuples():
  g=f.get_group((r.brazo,r.contrato))
  q=g[g.motivo=='ENTRY']
  assert len(q)==1
  x=q.iloc[0]
  t=pd.Timestamp(x.hora_et).tz_convert('UTC')
  end=max(pd.Timestamp(v).tz_convert('UTC') for v in g.hora_et)
  _,expiry,lado,_=parse(r.contrato)
  assert (expiry-pd.Timestamp(r.fecha)).days==0 and t==pd.Timestamp(r.entrada_utc)
  assert abs(r.neto-(-(g.precio*g.cantidad*g.multiplicador).sum()-g.comision.sum()+r.dividendos))<.011
  extra=((g.ask_envio-g.bid_envio)*g.cantidad.abs()*g.multiplicador/2).sum()
  assert x.ask_envio>=x.bid_envio>0
  obs='asignacion' if (g.multiplicador==1).any() else ''
  ret.append(registro('YC' if '-cap-' in r.brazo else 'YE',t,end,r.contrato,r.contratos,x.ask_envio,(x.ask_envio-x.bid_envio)/x.ask_envio,100*x.ask_envio,lado,0,r.neto+r.comisiones,r.comisiones,extra,True,obs,100*x.precio*r.contratos+x.comision))
 assert len(ret)==281
 return ret
def elon():
 a=pd.read_csv(repo/'matrix/elon_matrix_pareado.csv')
 out=[]
 for r in a.itertuples():
  if pd.isna(r.pnl) or pd.isna(r.ask) or pd.isna(r.spread_ent):continue
  t=pd.Timestamp(r.fecha+' '+r.ent_b,tz=et).tz_convert('UTC')
  end=pd.Timestamp(r.fecha+' '+r.sal_b,tz=et).tz_convert('UTC')
  assert abs(r.pnl_sin_fees-r.fees_implicitos-r.pnl)<.011
  out.append(registro('ELON',t,end,'SPCX '+str(r.K)+' '+r.exp,r.qty,r.ask,r.spread_ent/r.ask,r.ask*100,1 if r.lado_b=='long' else -1,r.dte,r.pnl_sin_fees,r.fees_implicitos,(r.spread_ent+r.spread_sal)*r.qty*50,False,'pareado',r.fill_ent*r.qty*100+r.fees_implicitos/2))
 return out
def eventos(orders):
 ev=[]
 for o in orders:
  q=o.get('orderSubmissionData') or {}
  for i,e in enumerate([e for e in o['events'] if e['status'].lower() in ('filled','partiallyfilled')]):
   eq=o['securityType']==1 or (o['type']==6 and i>0)
   k=e.get('symbolValue') or o['symbol']['value']
   if eq:k=k.split()[0]
   stamp=pd.Timestamp(e['time'],unit='s',tz='UTC')
   qty=e['fillQuantity']
   fee=float(e.get('orderFeeAmount',0))
   b,h=q.get('bidPrice',0) or 0,q.get('askPrice',0) or 0
   ev.append(dict(id=o['id'],combo=(o.get('groupOrderManager') or {}).get('id',0),t=pd.Timestamp(o['time']),finish=stamp,key=k,qty=qty,fee=fee,bruto=-qty*e['fillPrice']*(1 if eq else 100),bid=b,ask=h,eq=eq,ex=o['type']==6,extra=0 if o['type']==6 else (h-b)*abs(qty)*(.5 if eq else 50) if h>=b>0 else np.nan))
 return ev
def separar(ev,tag):
 # Group simultaneous combo legs, hold a complete package to the last fill.
 groups=defaultdict(list)
 for e in ev:groups[(e['t'],e['combo'] if tag=='M3' else 0)].append(e)
 pend=[];done=[]
 for t,g in sorted(groups.items()):
  if tag=='CAL':
   # A new double calendar may start while residual assigned legs still exist.
   # Attach each exit to its own contract set, including the post-assignment equity.
   hits=[pkg for pkg in pend if any(e['key'] in pkg[0] for e in g)]
   if hits:
    assert len(hits)==1
    z=hits[0]
   else:
    assert len(g)==4 and len(set(e['combo'] for e in g))==1
    z=[Counter(),[]];pend.append(z)
  elif tag=='M3':
   candidates=[z for z in pend if all(z[0][e['key']]*e['qty']<0 for e in g)]
   if candidates: z=candidates[0]
   else:
    z=[Counter(),[]];pend.append(z)
  elif not pend:z=[Counter(),[]];pend.append(z)
  else:z=pend[0]
  for e in g:
   z[0][e['key']]+=e['qty'];z[1].append(e)
  if not any(z[0].values()):done.append(z[1]);pend.remove(z)
 if tag=='CAL':
  assert all(len(set(e['key'] for e in gg if not e['eq']))==4 for gg in done)
  assert len(ev)==sum(len(gg) for gg in done)+sum(len(gg) for _,gg in pend)
 return done,pend
def episodio(tag,g):
 t=g[0]['t'];end=max(e['finish'] for e in g)
 legs=[e for e in g if e['t']==t]
 assert not any(e['ex'] or e['eq'] for e in legs)
 qty=abs(legs[0]['qty'])
 assert all(abs(e['qty'])==qty for e in legs)
 if not all(e['ask']>=e['bid']>0 for e in legs):return None
 prima=sum((e['ask'] if e['qty']>0 else e['bid'])*e['qty']/qty for e in legs)
 if abs(prima)<1e-7:return None
 spread=sum(e['ask']-e['bid'] for e in legs)/abs(prima)
 strikes=[parse(e['key']) for e in legs]
 dte=min((exp-t.tz_convert(et).tz_localize(None).normalize()).days for _,exp,_,_ in strikes)
 lado=strikes[0][2]*(1 if legs[0]['qty']>0 else -1) if len(legs)<4 else 0
 if len(legs)==2:
  assert strikes[0][2]==strikes[1][2]
  lado=int(np.sign(sum(-e['qty']*x[3] for x,e in zip(strikes,legs))))
 width=max([max(ks)-min(ks) for k in (1,-1) if (ks:=[a[3] for a in strikes if a[2]==k])])
 riesgo=(prima if prima>0 else width+prima)*100
 if riesgo<=0 or (len(legs)==1 and legs[0]['qty']<0):return None
 obs='asignacion' if any(e['eq'] for e in g) else ''
 if len(set(x[1] for x in strikes))>1 and not obs:obs='calendar'
 key=';'.join(sorted(('+' if e['qty']>0 else '-')+e['key'] for e in legs))
 total=lambda k:sum(e[k] for e in g)
 cost=-sum(e['bruto']-e['fee'] for e in legs)+(width*qty*100 if prima<0 else 0)
 return registro(tag,t,end,key,qty,prima,spread,riesgo,lado,dte,total('bruto'),total('fee'),total('extra'),True,obs,max(cost,qty*riesgo))
if __name__=='__main__':
 y=pd.DataFrame(yoel()+elon())
 print(y.groupby('familia').neto.agg(['size','sum','min']))
 print(y.groupby(['familia','obs']).size())
 ev=eventos(leer('sonda.f1'));g,p=separar(ev,'F1');print('sonda',len(g),len(p),sum(episodio('F1',x)['neto'] for x in g))
