from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV3_NVDA_20261229')
ref=js(prior/'V3R.id.json')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='456e038ae30d748a07a17355fcad276474e0bb6fe2774a6c7fb4dc718866b5c9'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in ref['modules'].items():assert sha(k)==v
assert bt['completed'] and bt['progress']==1 and bt['statistics']['Total Orders']=='0'
assert all(bt[k]==rc[k] for k in ['projectId','backtestId'])
rt=bt['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256')
if rt.get('digestMS'):assert rt['digestMS']=='m'+str(int(sig[:13],16))
def out(d,name):
    df=pd.DataFrame(d)
    df.to_csv(R/(name+'.csv'),index=False,float_format='%.10g')
    return df
lines=[x.split(',') for x in read(tag+'.datos').split('|')]
def group(k):return [l[1:] for l in lines if l[0]==k]
cover=out(pd.DataFrame([dict(year=int(y),symbol=s,**{k:int(v) for k,v in (a.split('=') for a in z)}) for y,s,*z in group('A')]).fillna(0),'cobertura')
f=np.array(group('F'),int)
assert f.shape==(20,8) and all((d//10000)*4+(d//100%100-1)//3<q for q,_,d,*v in f)
out(pd.DataFrame(f[:,[0,1,2,3,7]],columns=['q','general','ultimo','NVDA','ampliado']),'ajustes')
M=np.array(group('M'),float);T=np.array(group('R'),float);D=np.array(group('D'),float)
D=D[np.argsort(D[:,0])]
assert M.shape==(60,106) and T.shape==(20,55) and D.shape==(45,5)
assert np.array_equal(M[:,0],[y*100+m for y in range(2022,2027) for m in range(1,13)]) and np.array_equal(T[:,0],np.arange(20)) and np.array_equal(D[:,0],np.arange(45))
X=M[:,1:46].reshape(60,3,15)
P=M[:,46:].reshape(60,20,3)
U=T[:,1:37];by=T[:,37:46].reshape(20,3,3);sel=T[:,46:]
tags=['V3-D']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['V2','Malla','Proteccion','Extension']
old=pd.read_csv(prior/'resultado/mensual.csv')
op=pd.read_csv(prior/'resultado/prediccion_mensual.csv')
op=op[(op.simbolo=='NVDA')&(op.metodo=='Matrix')]
oldr=pd.read_csv(prior/'resultado/comparacion.csv')
keys=['Brier','signo','MAE_pb','MAE_min','Brier_cruce']
ver=[]
for j,tag0 in [(0,'D'),(16,'V2')]:
    v=old[old.modelo==tag0]
    assert np.array_equal(v.mes,M[:,0]) and np.array_equal(op.mes,M[:,0])
    prev=oldr[oldr.modelo==tag0].iloc[0]
    for z in range(60):
        a=X[z,0]
        ver.append(dict(control=tags[j],mes=int(M[z,0]),n=a[0]-op.n.iloc[z],ops=P[z,j,0]-v.ops.iloc[z],neto=P[z,j,1]-v.neto.iloc[z],estres=P[z,j,2]-v.estres.iloc[z],**dict(zip(keys,a[[4,5,8,9,10]]/a[0]-op[keys].iloc[z].values))))
    print(tags[j],U[j,4:7],U[j,14:16])
    assert np.allclose(U[j,[4,5,6,14,15]],prev[['ops','neto','estres','DD','peor']].to_numpy(float)/[1,1,1,100,1],atol=1e-6)
check=out(ver,'conciliacion')
print('Deltas',check.iloc[:,2:].abs().max().to_dict())
assert np.allclose(check.iloc[:,2:].values,0,atol=1e-6) and X[:,0,0].sum()==3730==int(rt['nObs'])
names=['Fijo','Malla','Ruptura']
def rate(a,b):return a/b if b else np.nan
def row(x):
    n,up,evt,tail,br,hit,bb,bhit,mag,dur,cross,bt,base,filt,tf=x
    return dict(n=int(n),subidas=up/n,Brier=br/n,signo=hit/n,Brier_B=bb/n,signo_B=bhit/n,MAE_pb=mag/n,MAE_min=dur/n,Brier_cruce=cross/n,extremos=int(tail),P_cola=tail/n,Brier_cola=bt/n,Brier_hora=base/n,pasan_A=int(filt),cola_pasa=rate(tf,filt),cola_fuera=rate(tail-tf,n-filt))
pred=out([dict(reloj=names[i],**row(x)) for i,x in enumerate(X.sum(0))],'prediccion')
out([dict(mes=int(M[z,0]),reloj=names[i],**row(x)) for z,y in enumerate(X) for i,x in enumerate(y) if x[0]>0],'prediccion_mensual')
print(pred.round(5).to_string(index=False))
veh=['call','put','strangle'];types=[];rows=[]
for j,z in enumerate(U):
    assert np.allclose(P[:,j,:].sum(0),z[4:7],atol=.001)
    assert np.allclose(by[j].sum(0),z[4:7],atol=.001)
    if rt.get('arm'+str(j)):assert np.allclose([z[4],z[5],z[15],z[6],z[14]],list(map(float,rt['arm'+str(j)].split(','))),atol=.001)
    assert z[0]==sum(z[1:5]) and int(z[35])==int(sel[j,0]) and sel[j,0]<=z[4]
    for k,(a,b,c) in enumerate(by[j]):types.append(dict(modelo=tags[j],vehiculo=veh[k],ops=int(a),neto=b,estres=c))
    nn=sel[j,0];a=z[4]
    rows.append(dict(modelo=tags[j],ops=int(a),extra=int(a-118),neto=z[5],vsV3=z[5]-4192,vsV2=z[5]-3248,peor=z[15],DD=100*z[14],estres=z[6],sinDia=z[5]-z[30],sinTres=z[5]-z[33],win=rate(z[7],a),por_op=rate(z[5],a),comision=z[9],spread=z[10],bruto=sum(z[[5,9,10]]),prima_media=rate(z[8],a),neto_prima=rate(z[5],z[8]),retrasos=int(z[11]),demora=int(z[12]),bloqueos=int(z[1]),sin_punta=int(z[2]),capital=int(z[3]),peor_dia=z[31],fecha=int(z[16]),minuto=int(z[17]),pata={0:'-',1:'call',2:'put',4:'strangle'}[int(z[18])],armadas=int(z[21]),stop=int(z[22]),extiende=int(z[23]),stop_perdida=int(z[24]),neto_stop=z[25],neto_ext=z[26],tiempo=rate(z[27],a),antes=int(z[28]),despues=int(z[29]),n_eval=int(nn),**dict(zip(keys,sel[j,1:6]/nn if nn else [None]*5)),extremos=int(sel[j,6]),Brier_cola=rate(sel[j,7],nn),cola_strangle=int(sel[j,8])))
results=out(rows,'comparacion');vehicles=out(types,'instrumentos')
monthly=out([dict(mes=int(M[m,0]),modelo=tags[j],ops=int(a),neto=b,estres=c) for m in range(60) for j,(a,b,c) in enumerate(P[m])],'mensual')
annual=out([dict(year=y,modelo=tags[j],ops=int(a),neto=b,estres=c) for y in range(2022,2027) for j,(a,b,c) in enumerate(P[M[:,0]//100==y].sum(0))],'anual')
print(results[['modelo','ops','neto','peor','DD','estres','sinDia','sinTres','win','n_eval','signo']].round(4).to_string(index=False))

terms=[];diffs=[]
def contrast(label,y,extra):
    for i,k in enumerate(['neto','estres']):
        terms.append((label,k,y[:,i],None))
        d=y[:,i].sum()
        diffs.append(dict(contraste=label,metrica=k,cambio=d,sinDia=d-extra[i],sinTres=d-extra[i+2],meses_gana=int((y[:,i]>0).sum()),meses_pierde=int((y[:,i]<0).sum())))
for j,key in enumerate(tags):
    for no,b in enumerate([0,16]):
        if j!=b:contrast(key+' vs '+tags[b],P[:,j,1:]-P[:,b,1:],D[j+20*no,1:])
    contrast(key+' vs Cash',P[:,j,1:],U[j,[30,32,33,34]])
for k,letter in enumerate('ABCD'):
    bit=1<<k
    z=np.stack([P[:,j+bit,1:]-P[:,j,1:] for j in range(16) if not j&bit],1)
    contrast('Efecto '+letter,z.mean(1),D[40+k,1:])
contrast('C vs Malla',P[:,4,1:]-P[:,17,1:],D[44,1:])
dfdiff=out(diffs,'diferencias')
for i,k in enumerate(names):
    for m,a,b in [('mejoraB',4,6),('mejoraCola',12,11)]:
        terms.append((k,m,X[:,i,a]-X[:,i,b],X[:,i,0]))
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000).astype(float)
z=np.array([a[2] for a in terms]).T
point=z.sum(0);boot=w@z
for i,(_,_,_,den) in enumerate(terms):
    if den is not None:
        point[i]/=den.sum()
        boot[:,i]/=w@den
sd=boot.std(0,ddof=1)
crit=np.quantile(np.max(abs(boot-point)/np.maximum(sd,1e-10),axis=1),.95)
iv=out([dict(contraste=k,metrica=m,cambio=point[i],inf95=point[i]-crit*sd[i],sup95=point[i]+crit*sd[i],critico=crit) for i,(k,m,_,_) in enumerate(terms)],'intervalos')
assert len(iv)==132 and np.isfinite(boot).all()
print('OK',len(iv),crit)

