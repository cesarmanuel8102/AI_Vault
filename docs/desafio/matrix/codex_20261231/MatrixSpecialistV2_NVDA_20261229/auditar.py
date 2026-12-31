from prep import *
import pandas as pd,numpy as np,sys
import mf_signals_econ as E
import datetime
def check_events():
    data=list(csv.DictReader(read('eventos.csv').splitlines()))
    assert len({v['accession'] for v in data})==len(data)==23
    eligible=[]
    for v in data:
        if not v['aceptacion']:continue
        ts=datetime.datetime.strptime(v['aceptacion'],'%Y%m%d%H%M%S')
        day=datetime.datetime.strptime(v['fecha'],'%Y%m%d').date()
        assert ts.date()<=day and v['tipo'] in ['10-Q','10-K'] and v['accession'].startswith('0001045810-')
        assert day<=datetime.date(2025,11,30)
        eligible.append(int(v['fecha']))
    assert E.FILES==eligible and len(eligible)==20
    print('Eventos verificados',len(eligible),sha('eventos.csv'))
check_events()

tag=sys.argv[1]
O=Path('resultado');O.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialist_NVDA_20261229')
def out(d,name):
    a=pd.DataFrame(d);a.to_csv(O/(name+'.csv'),index=False,float_format='%.10g')
    return a
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='2638e753c24405482d00e97ffeb129aca8588f8574091e473274281cbd22a225'
for f,h in rc['modules'].items():assert sha(f)==h
assert sha('mf_signals_model.py')==sha(prior/'mf_signals_model.py')
assert all(rc[k]==bt[k] for k in ['projectId','backtestId'])
assert bt['completed'] and bt['progress']==1 and bt['statistics']['Total Orders']=='0'
rt=bt['runtimeStatistics']
assert sha(tag+'.datos')==read(tag+'.sha256')
if rt.get('digestMS'):assert rt['digestMS']=='m'+str(int(sha(tag+'.datos')[:13],16))
lines=[a.split(',') for a in read(tag+'.datos').split('|')]
group=lambda s:[v[1:] for v in lines if v[0]==s]
cover=out([dict(year=int(y),**{k:int(v) for k,v in (a.split('=') for a in z)}) for y,*z in group('A')],'cobertura').fillna(0)
print(cover.to_string(index=False))
f=np.array(group('F'),int)
out(pd.DataFrame(f,columns='q inicio G S T pasado a1 a2 a12 a3 a13 a23 a123'.split()),'ajustes')
assert f.shape==(20,13) and (f[:,1]>f[:,5]).all()
assert f[:,6:].min()>=100,'check fallback'
assert (f[:,3]==pd.read_csv(prior/'resultado/ajustes.csv').S.values).all()
M=np.array(group('M'),float)
R=np.array(group('R'),float)
assert M.shape==(60,101) and R.shape==(16,33) and np.array_equal(R[:,0],np.arange(16))
assert np.array_equal(M[:,0],[y*100+i for y in range(2022,2027) for i in range(1,13)])
N=M[:,1];t=N.sum()
F=M[:,5:53].reshape(60,8,6)
P=M[:,53:].reshape(60,16,3)
print('n',t,'cruces',M[:,3].sum())
assert t==int(rt['nObs'])==3730
metrics=['Brier','acierto','MAE_pb','MAE_min','Brier_cruce','MAE_cond']
v1=pd.read_csv(prior/'resultado/meses.csv').query('modelo=="H"')
assert np.array_equal(v1.n,N)
div=np.column_stack([N]*5+[M[:,3]])
assert np.allclose(F[:,0,:]/div,v1[metrics].values,atol=1e-6)
names=['V1']+['+'.join(str(j+1) for j in range(4) if i&(1<<j)) for i in range(1,16)]
def preds(seq):return F[seq].sum(0)/div[seq].sum(0)
pred=preds(slice(None))
out([dict(variante=names[k],**dict(zip(metrics,a))) for k,a in enumerate(pred)],'prediccion')
trades=['call','put','straddle','strangle','bull_call','bear_put','accion']
rows=[];types=[]
for i,r in enumerate(R[:,1:]):
    n,net,stress=P[:,i,:].sum(0)
    assert n==sum(r[18:25]) and abs(net-sum(r[25:32]))<.001 and np.allclose([net,stress],r[16:18],atol=.001)
    if 'arm'+str(i) in rt:assert np.allclose([n,net,r[2],stress],list(map(float,rt['arm'+str(i)].split(','))),atol=.001)
    types.extend(dict(modelo=names[i],vehiculo=k,ops=int(o),neto=z) for k,o,z in zip(trades,r[18:25],r[25:32]))
    rows.append(dict(modelo=names[i],ops=int(n),neto=net,delta=net-P[:,0,1].sum(),peor=r[2],estres=stress,DD_pct=100*r[1],acierto_trades=r[10]/n if n else np.nan,comision=r[11],horquilla=r[12],medio_bruto=net+r[11]+r[12],desembolso_medio=r[13]/n if n else np.nan,retrasos=int(r[14]),minutos_extra=int(r[15]),bloqueadas=int(r[3]),faltante=int(r[4]),capital=int(r[5]),fecha=int(r[6]),hora_min=int(r[7]),vehiculo=trades[int(r[8])-1] if r[8] else '-',unidades=int(r[9]),**dict(zip(metrics,pred[i%8]))))
assert (R[:,16]<58).all(),'revisar espera de 58 minutos y aislar cotizaciones'
assert (R[:,4]==0).all(),'revisar posiciones solapadas'
results=out(rows,'comparacion')
types=out(types,'instrumentos')
mon=out([dict(mes=int(m),n=int(N[j]),modelo=names[i],ops=int(P[j,i,0]),neto=P[j,i,1],estres=P[j,i,2],**dict(zip(metrics,F[j,i%8]/div[j]))) for j,m in enumerate(M[:,0]) for i in range(16)],'mensual')
annual=out([dict(year=y,modelo=names[i],ops=int(P[s,i,0].sum()),neto=P[s,i,1].sum(),estres=P[s,i,2].sum(),**dict(zip(metrics,preds(s)[i%8]))) for y in range(2022,2027) for s in [M[:,0]//100==y] for i in range(16)],'anual')
print(results[['modelo','ops','neto','peor','estres','DD_pct','retrasos','Brier','acierto','MAE_pb','MAE_min','Brier_cruce']].round(5).to_string(index=False))
print(types[types.modelo=='1+2+3+4'].round(2).to_string(index=False))
# Positive sign always means improvement, including for losses (scores)
mat=np.zeros((60,17,6))
mat[:,:16,:4]=-np.tile(F[:,:,[0,2,3,4]],(1,2,1))
mat[:,:16,4:]=P[:,:,1:]
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000)
metric=['Brier','MAE_pb','MAE_min','Brier_cruce','neto','estres']
diffs=[];labels=[]
def contrast(key,ma,cols=range(6)):
    for col in cols:
        vec=ma[:,col]
        if np.abs(vec).max()<1e-12:continue
        diffs.append(vec);labels.append((key,metric[col],col))
for i in range(1,16):contrast(names[i]+' vs V1',mat[:,i]-mat[:,0])
for i in range(16):contrast(names[i]+' vs efectivo',mat[:,i],[4,5])
pairs=[]
for h in range(4):
    z=[]
    for j in range(16):
        if j&(1<<h):continue
        k=j+(1<<h)
        d=mat[:,k]-mat[:,j]
        z.append(d)
        pairs.append(dict(H=h+1,desde=names[j],hasta=names[k],**dict(zip(metric,d.sum(0)/[t,t,t,t,1,1]))))
    contrast('H'+str(h+1)+' marginal',np.mean(z,0))
out(pairs,'marginales')
z=np.array(diffs).T
flag=np.array([a[2]<4 for a in labels])
point=z.sum(0)/np.where(flag,t,1.)
boot=w.astype(float)@z
boot[:,flag]/=(w@N)[:,None]
sd=boot.std(axis=0,ddof=1)
crit=np.quantile(np.max(abs(boot-point)/np.maximum(sd,1e-10),axis=1),.95)
intervals=out([dict(contraste=k,metrica=m,cambio=point[j],inf95=point[j]-crit*sd[j],sup95=point[j]+crit*sd[j],critico=crit) for j,(k,m,c) in enumerate(labels)],'contrastes')
print(intervals[intervals.contraste.str.startswith('1+2+3+4')|((intervals.contraste.str.endswith('marginal')) & (intervals.metrica=='neto'))].round(5).to_string(index=False))

