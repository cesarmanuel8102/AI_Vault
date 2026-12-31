from prep import *
import numpy as np,pandas as pd,itertools as it
import mf_signals_model as lab
O=Path('resultado');O.mkdir(exist_ok=True)
def out(d,name):
    df=pd.DataFrame(d)
    df.to_csv(O/(name+'.csv'),index=False,float_format='%.10g')
    return df
m=js('NVDA.id.json');bt=js('NVDA.qc.json');rt=bt['runtimeStatistics']
for k in ('projectId','backtestId'):assert bt[k]==m[k]
assert bt['completed'] and bt['progress']==1 and bt['statistics'].get('Total Orders','0')=='0'
assert m['sha256']==sha('NVDA.py') and m['protocol']==sha('PROTOCOLO.md')=='8c4ff8726725e314200defbee8c4d7f717b615ae8d76b73a34bbef1d9697c608'
for f,a in m['modules'].items():assert sha(f)==a
assert sha('NVDA.datos')==read('NVDA.sha256')
if rt.get('digestMS'):assert rt['digestMS']=='m'+str(int(sha('NVDA.datos')[:13],16))
lines=[s.split(',') for s in read('NVDA.datos').split('|')]
def group(k):return [s[1:] for s in lines if s[0]==k]
assert len(lines)==313 and [len(group(k)) for k in 'FXMSC']==[20,20,60,3,210]
fits=out([dict(zip(['q','inicio','G','S','T','fin_datos'],map(int,v))) for v in group('F')],'ajustes')
assert (fits.S==fits['T']).all() and (fits.fin_datos<fits.inicio).all() and fits.q.tolist()==list(range(2022*4,2027*4))
X=np.array(group('X'),float)
assert X.shape==(20,42)
assert np.allclose(np.abs(X[:,3]/X[:,2]-1)*1e4,X[:,5],atol=.0001)
for x in X:
    u,mag,ev,dur,cens,h,d,tie=x[4:12]
    assert u==int(x[3]>x[2]) and (not ev or h+dur<=60)
    for p in x[12:].reshape(5,6):
        assert 0<=p[0]<=1 and 0<=p[5]<=p[2]<=1 and 0<=p[3]<=p[4]<=60 and 0<=p[1]<=400
out(pd.DataFrame(X,columns='fecha minuto precio final sube mag toca dura abierto t0 lado empate'.split()+[s+'_'+k for s in lab.MODELS for k in ['p','mpb','pe','min','cond','peArriba']]),'muestras')
C=pd.DataFrame(group('C'),columns='year symbol turno total breve sin_barras sin_contexto sin_futuro usable cotizacion entrada'.split())
for k in C.columns:
    if k!='symbol':C[k]=C[k].astype(int)
C['posibles']=C.total-C.breve
assert (C.entrada==C.posibles-C.sin_barras).all()
assert not C.duplicated(['year','symbol','turno']).any()
out(C,'cobertura')
for _,r in fits.iterrows():
    q=r.q
    assert (r.fin_datos//10000)*4+(r.fin_datos//100%100-1)//3==q-1
M=np.array(group('M'),float);slots=np.array(group('S'),float)
assert np.array_equal(M[:,0],[y*100+i for y in range(2022,2027) for i in range(1,13)])
A=M[:,1:];t=A.sum(0)
assert np.allclose(t,slots[:,1:].sum(0),atol=1e-5)
N=C[(C.year>=2022)&(C.symbol=='NVDA')]
assert t[0]==int(rt['nObs'])==N.usable.sum()
for y in range(2022,2027):assert A[M[:,0]//100==y,0].sum()==N[N.year==y].usable.sum()
for i in range(3):assert slots[i,1]==N[N.turno==i].usable.sum()
models=lab.MODELS
cols='Brier acierto MAE_pb MAE_min Brier_cruce MAE_cond lado_acierto p_sube pred_pb p_cruce pred_min pred_cond'.split()
def results(v,g):
    for j,k in enumerate(models):
        vals=v[10+j*12:22+j*12]/[v[3] if r in (5,6,11) else v[0] for r in range(12)]
        yield dict(grupo=g,modelo=k,n=int(v[0]),subidas=int(v[1]),cruces=int(v[3]),abiertos=int(v[5]),empates=int(v[8]),magnitud_pb=v[2]/v[0],duracion_min=v[4]/v[0],**dict(zip(cols,vals)))
res=out(list(results(t,'total')),'resumen')
for j,k in enumerate(models):
    if rt.get('model'+k):assert np.allclose(res.loc[j,cols[:6]].to_numpy(dtype=float),list(map(float,rt['model'+k].split(','))),atol=1e-6)
out([r for m in M for r in results(m[1:],str(int(m[0])))],'meses')
yr=out([r for y in range(2022,2027) for r in results(A[M[:,0]//100==y].sum(0),str(y))],'anual')
hr=out([r for i,l in enumerate(('10:15','12:15','14:15')) for r in results(slots[i,1:],l)],'franjas')
keys=[];deltas=[]
for i,j in it.combinations(range(4),2):
    for k in (0,2,3):
        keys.append((models[i],models[j],cols[k]))
        deltas.append(A[:,10+12*i+k]-A[:,10+12*j+k])
D=np.array(deltas).T
est=D.sum(0)/t[0]
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000)
bs=(w@D)/(w@A[:,0])[:,None]
sd=bs.std(0,ddof=1)
crit=np.quantile(np.max(np.abs((bs-est)/np.where(sd>1e-12,sd,1)),axis=1),.95)
lo=est-crit*sd;hi=est+crit*sd
intervals=out([dict(referencia=a,candidato=b,metrica=k,mejora=est[z],inf95=lo[z],sup95=hi[z],critico=crit) for z,(a,b,k) in enumerate(keys)],'intervalos')
print(rt);print('tot',t[:10]);print(res[['modelo']+cols].round(6).to_string(index=False))
print(intervals.iloc[:,:6].round(6).to_string(index=False))
print(N.sum(numeric_only=True).to_dict());print(fits.iloc[:,2:5].agg(['min','max']))

