from prep import *
import numpy as np,pandas as pd,sys
import mf_signals_v5 as W
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV4_NVDA_20261229')
ref=js(prior/'V4R.id.json')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='48279d568f733a5eabf517d56e858f60f081b2a2149a4da2c2ac4a0d99ac6925'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in ref['modules'].items():
    if k!='mf_signals_v4.py':assert sha(k)==v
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
def group(k):return np.array([l[1:] for l in lines if l[0]==k],float)
f=group('F').astype(int)
assert f.shape==(20,8) and all((d//10000)*4+(d//100%100-1)//3<q for q,_,d,*v in f)
out(pd.DataFrame(f[:,[0,1,2,3,7]],columns=['q','general','ultimo','NVDA','IV']),'ajustes')
M,T,d,S,H=[group(k) for k in 'MRDSL']
assert M.shape==(60,73) and T.shape==(19,62) and d.shape==(98,5) and S.shape==(37,10)
D={int(z[0]):z[1:] for z in d}
assert np.array_equal(M[:,0],[y*100+m for y in range(2022,2027) for m in range(1,13)]) and np.array_equal(T[:,0],np.arange(19))
X=M[:,1:16];P=M[:,16:].reshape(60,19,3);U=T[:,1:26];veh=T[:,26:56].reshape(19,10,3);sel=T[:,56:]
tags=['V3-D']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['V2','V4-A','U']
old=pd.read_csv(prior/'resultado/mensual.csv')
op=pd.read_csv(prior/'resultado/prediccion_mensual.csv')
op=op[op.reloj=='Fijo']
oldr=pd.read_csv(prior/'resultado/comparacion.csv')
keys=['Brier','signo','MAE_pb','MAE_min','Brier_cruce']
ver=[]
for j,tag0 in [(0,'V3-D'),(16,'V2'),(17,'A')]:
    v=old[old.modelo==tag0]
    assert np.array_equal(v.mes,M[:,0]) and np.array_equal(op.mes,M[:,0])
    prev=oldr[oldr.modelo==tag0].iloc[0]
    for z in range(60):
        a=X[z]
        ver.append(dict(control=tags[j],mes=int(M[z,0]),n=a[0]-op.n.iloc[z],ops=P[z,j,0]-v.ops.iloc[z],neto=P[z,j,1]-v.neto.iloc[z],estres=P[z,j,2]-v.estres.iloc[z],**dict(zip(keys,a[1:6]/a[0]-op[keys].iloc[z].values))))
    print(tags[j],U[j,4:7],U[j,14:16])
    assert np.allclose(U[j,[4,5,6,14,15]],prev[['ops','neto','estres','DD','peor']].to_numpy(float)/[1,1,1,100,1],atol=1e-6)
check=out(ver,'conciliacion')
print('Deltas',check.iloc[:,2:].abs().max().to_dict())
assert np.allclose(check.iloc[:,2:].values,0,atol=1e-6) and X[:,0].sum()==3730==int(rt['nObs'])
assert H.shape==(41,11)
h=out(pd.DataFrame(H,columns=['fecha','minuto','call','put','pase','empirico_x2','EV','EV_IV','prima','neto','estres']).assign(rescate=lambda v: (v.pase==0)&(v.empirico_x2>0)),'strangles')
lost=h[h.pase==0]
assert len(lost)==21 and lost.neto.sum()==1319 and h.neto.sum()==944
assert np.allclose(U[8,4:7]-U[17,4:7],[h.rescate.sum(),h[h.rescate].neto.sum(),h[h.rescate].estres.sum()])
def rate(x,n):return x/n if n else np.nan
def row(x):
    n,br,hit,mag,dur,cross,orig,ix,iv,err,err2,dir0,obs,p1,p2=x
    return dict(n=n,Brier=br/n,signo=hit/n,MAE_pb=mag/n,MAE_min=dur/n,Brier_cruce=cross/n,origen=orig,iv_t=ix,iv_pares=iv,MAE_const=rate(err,iv),MAE_IV=rate(err2,iv),signo_IV=rate(dir0,iv),pares_pnl=obs,error_usd_const=rate(p1,obs),error_usd_IV=rate(p2,obs))
pred=out([row(X.sum(0))],'prediccion')
out([dict(mes=int(M[z,0]),**row(x)) for z,x in enumerate(X)],'prediccion_mensual')
print(pred.round(5).to_string(index=False))
types=['-','call','put','straddle','strangle','verticalC','verticalP','accion','ITMcall','ITMput']
rows=[];alltypes=[]
for j,z in enumerate(U):
    assert np.allclose(P[:,j,:].sum(0),z[4:7],atol=.001)
    assert np.allclose(veh[j].sum(0),z[4:7],atol=.001)
    if rt.get('arm'+str(j)):assert np.allclose([z[4],z[5],z[15],z[6],z[14]],list(map(float,rt['arm'+str(j)].split(','))),atol=.001)
    assert z[0]==sum(z[1:5]) and sel[j,0]<=z[4]
    for k in W.TYPES:
        a,b,c=veh[j,k];alltypes.append(dict(modelo=tags[j],vehiculo=types[k],ops=int(a),neto=b,estres=c))
    nn=sel[j,0];a=z[4]
    rows.append(dict(modelo=tags[j],ops=int(a),extra=int(a-118),neto=z[5],vsV3=z[5]-4192,vsV2=z[5]-3248,peor=z[15],DD=100*z[14],estres=z[6],sinDia=z[5]-D[40+j][0],sinTres=z[5]-D[40+j][2],win=rate(z[7],a)*100,por_op=rate(z[5],a),comision=z[9],spread=z[10],bruto=sum(z[[5,9,10]]),prima_media=rate(z[8],a),neto_prima=100*rate(z[5],z[8]),retrasos=int(z[11]),demora=int(z[12]),bloqueos=int(z[1]),sin_punta=int(z[2]),capital=int(z[3]),mejor_dia=D[40+j][0],fecha=int(z[16]),minuto=int(z[17]),pata=types[int(z[18])],EV_n=z[19],EV_media=rate(z[20],z[19]),real_media=rate(z[21],z[19]),error_EV=rate(z[22],z[19]),acierto_EV=rate(z[23],z[19]),peor_x2=z[24],n_eval=int(nn),**dict(zip(keys,sel[j,1:6]/nn if nn else [None]*5))))
results=out(rows,'comparacion');vehicles=out(alltypes,'instrumentos')
monthly=out([dict(mes=int(M[m,0]),modelo=tags[j],ops=int(a),neto=b,estres=c) for m in range(60) for j,(a,b,c) in enumerate(P[m])],'mensual')
annual=out([dict(year=y,modelo=tags[j],ops=int(a),neto=b,estres=c) for y in range(2022,2027) for j,(a,b,c) in enumerate(P[M[:,0]//100==y].sum(0))],'anual')
print(results[['modelo','ops','neto','peor','DD','estres','sinDia','sinTres','win','n_eval','signo']].round(4).to_string(index=False))

terms=[];diffs=[]
def contrast(label,y,extra):
    for i,k in enumerate(['neto','estres']):
        terms.append((label,k,y[:,i],None))
        d=y[:,i].sum()
        diffs.append(dict(contraste=label,metrica=k,cambio=d,sinDia=d-extra[i],sinTres=d-extra[i+2],meses_gana=int((y[:,i]>0).sum()),meses_pierde=int((y[:,i]<0).sum())))
unique=set()
def add(j,b,i):
    label=tags[j]+' vs '+tags[b]
    if label in unique:return
    unique.add(label)
    contrast(label,P[:,j,1:]-P[:,b,1:],D[i])
for j,key in enumerate(tags):
    for no,b in enumerate([0,16]):
        if j!=b:add(j,b,j+no*20)
    contrast(key+' vs Cash',P[:,j,1:],D[j+40])
for k,letter in enumerate('ABCD'):
    bit=1<<k
    z=np.stack([P[:,j+bit,1:]-P[:,j,1:] for j in range(16) if not j&bit],1)
    contrast('Efecto '+letter,z.mean(1),D[100+k])
changes=[]
for p,(a,b) in enumerate(W.pairs()):
    add(b,a,60+p)
    u,v,*m=S[p]
    assert u==a and v==b
    assert abs(m[1]-m[3]+m[5]+m[7]-U[b,5]+U[a,5])<1.e-4
    changes.append(dict(factor='ABCD'[p//8] if p<32 else 'control',de=tags[a],hasta=tags[b],adicionales=m[0],neto_extra=m[1],excluidas=m[2],neto_excluido=m[3],sustituye=m[4],cambio_neto=m[5],iguales=m[6],delta_iguales=m[7]))
ch=out(changes,'cambios')
dfdiff=out(diffs,'diferencias')
terms.extend([('Ratio vs constante','mejora_MAE_log',X[:,9]-X[:,10],X[:,8]),('Ratio vs constante','mejora_MAE_USD',X[:,13]-X[:,14],X[:,12])])
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000).astype(float)
z=np.array([a[2] for a in terms]).T
point=z.sum(0);boot=w@z
for i,(_,_,_,den) in enumerate(terms):
    if den is not None:
        point[i]/=den.sum()
        
        assert (w@den).min()>0
        boot[:,i]/=w@den
sd=boot.std(0,ddof=1)
crit=np.quantile(np.max(abs(boot-point)/np.maximum(sd,1e-10),axis=1),.95)
iv=out([dict(contraste=k,metrica=m,cambio=point[i],inf95=point[i]-crit*sd[i],sup95=point[i]+crit*sd[i],critico=crit) for i,(k,m,_,_) in enumerate(terms)],'intervalos')
assert len(iv)>150 and np.isfinite(boot).all()
print('OK',len(iv),crit)

