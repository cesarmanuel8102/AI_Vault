from auditar import *
logs=load('ejecuciones')
m3_fills=[['bloque','fecha','salida','contratos','cashflow_bruto','neto_QC','doble_solo_comision']]
by={5:{},6:{}}
for m,t in sorted(logs.items()):
 if not m.startswith('202'):continue
 times=defaultdict(list)
 for o in sorted(t,key=lambda o:o['id']):times[o['fill']].append(o)
 assert all(len(g)==2 for g in times.values())
 pending=defaultdict(list)
 for k,g in sorted(times.items()):
  stamp=k[:10]
  legs=' + '.join(sorted(p['symbol'] for p in g))
  gross=-sum(p['price']*p['quantity']*100 for p in g)
  if k[11:13] in ('14','15'):
   by[len(m)][stamp]=legs
   pending[legs].append((stamp,gross))
  else:
   date,v=pending[legs].pop(0)
   total=round(v+gross,2)
   m3_fills.append([m,date,stamp,legs,total,total-4,total-8])
 assert not any(pending.values())
write('matrix_fills',m3_fills)
for j,g in by.items():
 x=[r[-2] for r in m3_fills[1:] if len(r[0])==j]
 print('cuentas',j,len(x),sum(x),min(x),sum(z>0 for z in x))
print('fechas comunes',len(set(by[5])&set(by[6])),'mismas',sum(by[5][k]==by[6].get(k) for k in by[5]))
write('matrix_diferencias',[['fecha','trimestral','mensual']]+[[i,by[5].get(i),by[6].get(i)] for i in sorted(set(by[5])|set(by[6]))])
extra=[['ticker','n','bruto_medio','neto_5pb_lado','neto_10pb_lado','bruto_usd','id']]
for ticker in ['GLD','DIA','XLE','XLF','XLK','SMH']:
 t=sorted(logs[ticker],key=lambda o:(o['fill'],o['id']))
 assert len(t)%2==0
 r=[];pnl=0
 for a,b in zip(t[::2],t[1::2]):
  assert a['quantity']==-b['quantity'] and a['fill'][:10]==b['fill'][:10],(a,b)
  ret=(b['price']/a['price']-1)*(1 if a['quantity']>0 else -1)
  r.append(ret);pnl+=a['quantity']*(b['price']-a['price'])
 k,v=max(((k,v) for k,v in stats.items() if v['projectId']==41608968 and v['parameterSet'].get('simbolo')==ticker),key=lambda z:z[1]['created'])
 assert abs(pnl-usd(v['runtimeStatistics']['Net Profit']))<.02
 x=st.mean(r)
 print('ELON',ticker,len(r),round(x*1e4,3),round((x-.001)*1e4,3),round((x-.002)*1e4,3))
 extra.append([ticker,len(r),x,x-.001,x-.002,round(pnl,2),k])
write('elon_seis',extra)
loc=base/'vwap_local'
if loc.exists():
 audit=[['fecha','etf','validas','esperadas','estado','primer_fallo','senales','sha256_sesion']]
 for p in sorted(loc.glob('2026-12-2[1-4]/sesion.jsonl')):
  for l in p.read_text(encoding='utf8').splitlines():
   z=json.loads(l)
   if 'barras_esperadas' in z:
    audit.append([p.parent.name,z['etf'],z['barras_validas'],z['barras_esperadas'],z['estado'],z['primer_fallo'],str(z['senales']),filehash(p)])
 print('VWAP',len(audit)-1,sum(x[2] for x in audit[1:]),sum(x[3] for x in audit[1:]),Counter(x[4] for x in audit[1:]))
 write('vwap_estado',audit)
