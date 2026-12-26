from pathlib import Path
import csv, re, sys, math, hashlib, json, datetime as dt, statistics as st, subprocess, tempfile, shutil
from collections import Counter, defaultdict
import numpy as np
base=Path(__file__).resolve().parent
if not all((base/p).exists() for p in ('docs/desafio','ibkr_paper_30d','curva_qc.json','detalles.json','ejecuciones.json','ordenes_paridad.json')):
 raise SystemExit('Se requieren los insumos de la auditoría local. En el paquete público usa verificar.py.')
root=base/'docs/desafio'
sha='f63d20f894fe06c2da4bdf785b79d422efbedf69'
def write(n,rows):
 with open(base/(n+'.csv'),'w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((base/(n+'.json')).read_text(encoding='utf8'))
def data(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
files=sorted(p for p in root.rglob('*') if p.is_file())
rows=[['path','sha256','bytes','lines','links_QC','sections','claims_or_limits_extract']]
refs=set()
for p in files:
 s=p.read_text(encoding='utf-8-sig',errors='replace') if p.suffix!='.png' else ''
 ids=re.findall(r'quantconnect.com/project/(\d+)/(\w{32})',s);refs.update(ids)
 heads=' | '.join(l[:100] for l in s.splitlines() if l.startswith('#')) if p.suffix=='.md' else ''
 evidence=' | '.join(l.strip()[:250] for l in s.splitlines() if re.search('muert|rechaz|veredicto|descar|trunca|inadmis|pendiente|no valid|no pasa|\bfallo|esperanza|costes|limitaci',l,re.I)) if heads else ''
 rows.append([p.relative_to(base).as_posix(),filehash(p),p.stat().st_size,len(s.splitlines()),len(ids),heads[:2000],evidence[:4000]])
write('inventario',rows)
print('Inventario',Counter(p.suffix for p in files),'referencias con URL',len(refs))
sys.path[:0]=[str(base),str(root/'tests_85_15')]
from serie_economica import Dia,SerieEconomica
D=dt.date
se=SerieEconomica('IBKR',D(2027,1,1),D(2027,2,28))
se.registrar(Dia(D(2027,1,4),'IBKR',9900,10000,10000))
print('solo 4 enero',se.resumen_mensual(2027,1),'febrero',se.resumen_mensual(2027,2),'faltan',len([r for r in se.curva_principal() if r['provisional']]))
se.registrar(Dia(D(2027,1,4),'IBKR',10100,10000,10000))
print('mismo dia sobrescrito',se.resumen_mensual(2027,1)['pnl_mes'])
from ibkr_paper_30d.combo_85_15_tsmom import ETF_UNIVERSE,CloseSeries,compute_combo_signal
dates=tuple(d for i in range(650) if (d:=D(2025,1,1)+dt.timedelta(days=i)).weekday()<5)
etfs={s:CloseSeries(dates,tuple(100+i*0.1+i%2 for i in range(len(dates)))) for s in ETF_UNIVERSE}
btc=CloseSeries(tuple(dates[-1]+dt.timedelta(days=2*i-500) for i in range(253)),tuple(range(1,254)))
sig=compute_combo_signal(etfs,btc)
print('BTC con huecos',btc.dates[0],sig.btc_as_of,'ETF',dates[-1],sig.continuous_btc_weight)
with tempfile.TemporaryDirectory(dir=base) as folder:
 src=root/'opciones_2026_v2'; out=Path(folder)/'o';shutil.copytree(src,out)
 for p in (out/'resultados').glob('*'):p.unlink()
 t=subprocess.run([sys.executable,'-B','-X','utf8','reconstruir.py'],cwd=out,capture_output=True)
 print('F123 exit',t.returncode,t.stderr[-210:])
 for p in sorted((src/'resultados').glob('*')):
  q=out/'resultados'/p.name
  if p.name=='tabla_resumen.csv':
   import difflib
   print([l[:240] for l in difflib.ndiff(p.read_text(encoding='utf8').splitlines(),q.read_text(encoding='utf8').splitlines()) if l[0] in '-+'][:6])
  print(p.name,'equal normalized',q.exists() and p.read_text(encoding='utf-8-sig')==q.read_text(encoding='utf-8-sig'))
def binomtail(n,w,p):return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(w,n+1))
def lower(n,w):
 a=0;b=1
 for _ in range(50):
  m=(a+b)/2
  if binomtail(n+1,w+1,m)>.05:b=m
  else:a=m
 return (a+b)/2
for n in (30,60,100):
 w=next(w for w in range(n+1) if (w+1)/(n+2)>=.85 and lower(n,w)>=.75)
 print(n,w,lower(n,w),[binomtail(n,w,p) for p in (.6,.8,.85,.9)])
print('P N>=12',[(m,1-sum(math.exp(-m)*m**k/math.factorial(k) for k in range(12))) for m in [8,12,16]])
a=data(root/'matrix/elon_matrix_pareado.csv')
print('SPCX',len(a),len(set(r['fecha'] for r in a)))
for cost in [.001,.002]:
 ret=np.array([(float(r['precio_sal'])/float(r['precio_ent'])-1)*(1 if r['lado']=='long' else -1)-cost for r in a])
 R=ret/np.array([.4*float(r['rango_pct']) for r in a])
 print(cost,ret.mean(),np.prod(1+ret)-1,R.mean(),sum(ret>0),min(R),np.sum(R)-max(R),np.sum(R)-sum(sorted(R)[-2:]))
 weeks=defaultdict(list)
 for r,v in zip(a,R):weeks[r['semana']].append(v)
 g=np.array([(sum(v),len(v)) for v in weeks.values()])
 z=g[np.random.default_rng(20261226).integers(len(g),size=(50000,len(g)))].sum(axis=1)
 boot=z[:,0]/z[:,1]
 print('semanas',len(g),'IC',np.quantile(boot,[.025,.975]),'fraccion>0',np.mean(boot>0))
 print('mismos dias opciones',sum(float(r['pnl' if cost==.001 else 'pnl_x2']) for r in a),st.mean(float(r['R_b' if cost==.001 else 'R_b_x2']) for r in a))
elon=[l.strip('|').split('|') for l in next(root.glob('ELON_POR*')).read_text(encoding='utf8').splitlines() if re.match(r'^\| [A-Z]+ \| \d',l)]
print('tabla',len(elon),sum(int(r[1]) for r in elon),[r[0] for r in elon if all(float(r[i])>0 for i in [4,5,7,8])])
o=load('ordenes_paridad')
print('orders',len(set(r[0] for r in o)),Counter((r[4],r[5]) for r in o),Counter(r[6] for r in o))
curve={dt.datetime.fromtimestamp(row[0],dt.timezone.utc).date():row[-1] for row in load('curva_qc')}
days=sorted(curve)
print('QC fechas UTC',days[0],days[-1],len(days),'gaps',(days[-1]-days[0]).days+1-len(days))
for subset in [days,[d for d in days if d.year>=2023]]:
 for b in (21,63,126):
  eq=np.array([curve[d] for d in subset]);lr=np.diff(np.log(eq));N=len(lr)
  gen=np.random.default_rng(20261226)
  ix=gen.integers(N,size=(10000,math.ceil(365/b)))
  cs=np.r_[0,np.cumsum(np.tile(lr,2))]
  lens=np.minimum(b,365-np.arange(ix.shape[1])*b)
  annual=np.expm1((cs[ix+lens]-cs[ix]).sum(axis=1))
  print('proxy QC sin BIL',subset[0],b,np.mean(annual>0),np.quantile(annual,[.05,.5,.95]))
stats=load('detalles')
def usd(x):return float(x.replace('$','').replace(',',''))
m3={}
for k,v in sorted(stats.items(),key=lambda kv:kv[1]['created']):
 if v['projectId']==41609854 and v['completed' if 'completed' in v else 'status']:
  m3[v['parameterSet']['bloque']]=(k,v)
mat=[['bloque','id','sesiones','episodios','ejecutadas','ordenes','neto_QC','fees_abs','neto_duplicando_solo_fees']]
for m,(k,v) in sorted(m3.items()):
 r=v['runtimeStatistics'];n=usd(r['Net Profit']);f=abs(usd(r['Fees']))
 mat.append([m,k,*[int(r.get(c,r.get("M3 lineas"))) for c in ['M3 sesiones','M3 episodios','M3 ejecutadas']],int(v['statistics']['Total Orders']),n,f,n-f])
write('matrix_corridas',mat)
for nm in (5,6,7):
 print('M3',nm,[sum(row[i] for row in mat[1:] if (len(row[0])==nm if nm<7 else '202402'<=row[0]<='202411' and len(row[0])==6)) for i in range(2,9)])
print('Hashes actuales QC',[(p.stem,filehash(p))for p in sorted(base.glob('inspect*.txt'))])
