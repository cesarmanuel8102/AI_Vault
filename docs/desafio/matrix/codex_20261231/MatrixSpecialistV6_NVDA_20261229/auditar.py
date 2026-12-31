from prep import *
import numpy as np,pandas as pd,sys
import mf_signals_v6 as W
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV5_NVDA_20261229')
ref=js(prior/'V5.id.json')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='74c497e777e6888af5cd741f1f19128ee6f96f68be4c5fae62ade27db0371661'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in ref['modules'].items():
    assert sha(k)==v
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
assert f.shape==(20,13) and all((d//10000)*4+(d//100%100-1)//3<q for q,_,d,*v in f)
out(pd.DataFrame(f[:,[0,1,2,3,7,8,9,10,11,12]],columns=['q','general','ultimo','NVDA','IV','tendencia','rango','shock','vol','resultados']),'ajustes')
M,T,d,S,H=[group(k) for k in 'MRDSL']
assert M.shape==(60,106) and T.shape==(21,60) and d.shape==(125,5) and S.shape==(37,14)
D={int(z[0]):z[1:] for z in d}
assert np.array_equal(M[:,0],[y*100+m for y in range(2022,2027) for m in range(1,13)]) and np.array_equal(T[:,0],np.arange(21))
X=M[:,1:43];P=M[:,43:].reshape(60,21,3);U=T[:,1:27];veh=T[:,27:54].reshape(21,9,3);sel=T[:,54:]
tags=['V5-B']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['V2','V3-D','Reval','Credito','Debito']
old=pd.read_csv(prior/'resultado/mensual.csv')
op=pd.read_csv(prior/'resultado/prediccion_mensual.csv')

oldr=pd.read_csv(prior/'resultado/comparacion.csv')
keys=['Brier','signo','MAE_pb','MAE_min','Brier_cruce']
ver=[]
for j,tag0 in [(0,'B'),(16,'V2'),(17,'V3-D')]:
    v=old[old.modelo==tag0]
    assert np.array_equal(v.mes,M[:,0]) and np.array_equal(op.mes,M[:,0])
    prev=oldr[oldr.modelo==tag0].iloc[0]
    for z in range(60):
        a=X[z]
        ver.append(dict(control=tags[j],mes=int(M[z,0]),iv_n=a[8]-op.iv_pares.iloc[z],iv_err=a[10]/a[8]-op.MAE_IV.iloc[z],n=a[0]-op.n.iloc[z],ops=P[z,j,0]-v.ops.iloc[z],neto=P[z,j,1]-v.neto.iloc[z],estres=P[z,j,2]-v.estres.iloc[z],**dict(zip(keys,a[1:6]/a[0]-op[keys].iloc[z].values))))
    print(tags[j],U[j,4:7],U[j,14:16])
    assert np.allclose(U[j,[4,5,6,14,15]],prev[['ops','neto','estres','DD','peor']].to_numpy(float)/[1,1,1,100,1],atol=1e-6)
check=out(ver,'conciliacion')
print('Deltas',check.iloc[:,2:].abs().max().to_dict())
assert np.allclose(check.iloc[:,2:].values,0,atol=1e-6) and X[:,0].sum()==3730==int(rt['nObs'])
assert np.allclose(U[19:21,4],U[19,4]) and min(U[0,4:5])==103
assert H.shape==(103-int(U[0,11]),17)
h=pd.DataFrame(H,columns=['fecha','minuto','tipo','neto','estres','Pexp','EV','Perd_full','Perd_g','valido','delta','gamma','theta','vega','costes','vetoA','vetoB'])
greeks=['delta','gamma','theta','vega']
h.loc[h.valido==0,greeks]=np.nan
h.loc[h.Pexp<0,'Pexp']=np.nan
h['residuo']=h.neto+h.costes-h[greeks].sum(axis=1,min_count=4)
h=out(h,'griegas');ha=h[h.valido==1]
assert len(h)==X[:,39].sum()
if not U[0,11]:assert abs(h.neto.sum()-4886)<.01
def rate(x,n):return x/n if n else np.nan
def row(x):
    return dict(n=x[0],Brier=x[1]/x[0],signo=x[2]/x[0],MAE_pb=x[3]/x[0],MAE_min=x[4]/x[0],Brier_cruce=x[5]/x[0],origen=x[6],iv_t=x[7],iv_pares=x[8],MAE_IV=x[10]/x[8],Pexp_real=x[12]/x[8],signo_IV=x[11]/x[8],signo_A=(x[8]-x[12]-x[15]+2*x[16])/x[8],D_Brier=x[23]/x[0],D_signo=x[24]/x[0],D_MAE_pb=x[25]/x[0],D_MAE_min=x[26]/x[0],D_Brier_cruce=x[27]/x[0],Brier_A=x[19]/x[8],Brier_hora=x[20]/x[8],Brier_full=rate(x[40],x[39]),Brier_G=rate(x[41],x[39]))
pred=out([row(X.sum(0))],'prediccion')
out([dict(mes=int(M[z,0]),**row(x)) for z,x in enumerate(X)],'prediccion_mensual')
print(pred.round(5).to_string(index=False))
r=X.sum(0);n=r[8];up=r[12]
ivp=out([dict(modelo=label,acierto=(n-up-y+2*tp)/n,sensibilidad=tp/up,especificidad=(n-up-y+tp)/(n-up),exp_pred=y/n,exp_real=up/n,Brier=e/n) for label,y,tp,e in [('Siempre baja',0,0,up),('V5-B signo',r[13],r[14],up+r[13]-2*r[14]),('Frecuencia',r[17],r[18],r[20]),('A',r[15],r[16],r[19])]],'volatilidad')
reg=out([dict(regimen=k,observaciones=int(r[28+i]),trimestres=int(f[:,8+i].sum())) for i,k in enumerate(['Tendencia','Consolidacion','Shock SMH','Alta volatilidad','Resultados'])],'regimen')
types=['-','call','put','-','strangle','bull put','bear call','bull call','bear put']
rows=[];alltypes=[]
for j,z in enumerate(U):
    assert np.allclose(P[:,j,:].sum(0),z[4:7],atol=.001)
    assert np.allclose(veh[j].sum(0),z[4:7],atol=.001)
    if rt.get('arm'+str(j)):assert np.allclose([z[4],z[5],z[15],z[6],z[14]],list(map(float,rt['arm'+str(j)].split(','))),atol=.001)
    assert z[0]==sum(z[1:5]) and sel[j,0]<=z[4]
    for k in W.TYPES:
        a,b,c=veh[j,k];alltypes.append(dict(modelo=tags[j],vehiculo=types[k],ops=int(a),neto=b,estres=c))
    nn=sel[j,0];a=z[4]
    rows.append(dict(modelo=tags[j],ops=int(a),extra=int(a-103),vsV5=z[5]-4886,neto=z[5],vsV3=z[5]-4192,vsV2=z[5]-3248,peor=z[15],DD=100*z[14],estres=z[6],sinDia=z[5]-D[75+j][0],sinTres=z[5]-D[75+j][2],win=rate(z[7],a)*100,por_op=rate(z[5],a),comision=z[9],spread=z[10],bruto=sum(z[[5,9,10]]),riesgo_medio=rate(z[8],a),neto_riesgo=100*rate(z[5],z[8]),retrasos=int(z[11]),demora=int(z[12]),bloqueos=int(z[1]),sin_punta=int(z[2]),capital=int(z[3]),mejor_dia=D[75+j][0],fecha=int(z[16]),minuto=int(z[17]),pata=types[int(z[18])],EV_n=z[19],EV_media=rate(z[20],z[19]),real_media=rate(z[21],z[19]),error_EV=rate(z[22],z[19]),acierto_EV=rate(z[23],z[19]),peor_x2=z[24],fuera=int(z[25]),n_eval=int(nn),**dict(zip(keys,sel[j,1:6]/nn if nn else [None]*5))))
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
    for no,b in enumerate([0,16,17]):
        if j!=b:add(j,b,j+no*25)
    contrast(key+' vs Cash',P[:,j,1:],D[j+75])
for k,letter in enumerate('ABCD'):
    bit=1<<k
    z=np.stack([P[:,j+bit,1:]-P[:,j,1:] for j in range(16) if not j&bit],1)
    contrast('Efecto '+letter,z.mean(1),D[140+k])
changes=[]
for p,(a,b) in enumerate(W.pairs()):
    add(b,a,100+p)
    u,v,*m=S[p]
    assert u==a and v==b
    assert abs(m[1]-m[3]+m[5]+m[7]-U[b,5]+U[a,5])<1.e-4
    changes.append(dict(factor='ABCD'[p//8] if p<32 else 'control',de=tags[a],hasta=tags[b],adicionales=m[0],neto_extra=m[1],excluidas=m[2],neto_excluido=m[3],sustituye=m[4],cambio_neto=m[5],iguales=m[6],delta_iguales=m[7],ganadoras_excluidas=m[8],perdedoras_excluidas=m[9],ganancia_sacrificada=m[10],perdida_evitada=-m[11]))
ch=out(changes,'cambios')
dfdiff=out(diffs,'diferencias')
for key,m,num,den in [('A','Brier_hora',X[:,20]-X[:,19],8),('A','acierto_vs_caida',2*X[:,16]-X[:,15],8),('A','acierto_vs_V5',X[:,8]-X[:,12]-X[:,15]+2*X[:,16]-X[:,11],8),('B','Brier_perdida',X[:,40]-X[:,41],39),('D','Brier',X[:,1]-X[:,23],0),('D','signo',X[:,24]-X[:,2],0),('D','MAE_pb',X[:,3]-X[:,25],0),('D','MAE_min',X[:,4]-X[:,26],0),('D','Brier_cruce',X[:,5]-X[:,27],0)]:
    terms.append((key,m,num,X[:,den]))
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

def verify_rerun():
    original=Path('inicial')
    prev=js(original/'V6.id.json')
    assert prev['sha256']==rc['sha256'] and prev['protocol']==rc['protocol']
    for k,v in prev['modules'].items():
        assert sha(original/k)==v
        if k!='mf_signals_v6.py':assert v==rc['modules'][k]
    assert read('mf_signals_v6.py')==read(original/'mf_signals_v6.py').replace('for j,r in picks.items():','for j in sorted(picks):\n            r=picks[j]')
    first=[l.split(',') for l in read(original/'V6.datos').split('|')]
    def g(key):return np.array([a[1:] for a in first if a[0]==key],float)
    assert np.array_equal(g('R')[:19],T[:19])
    assert np.array_equal(g('M')[:,:43+19*3],M[:,:43+19*3])
    assert np.array_equal(g('L'),H) and np.array_equal(g('F'),f)
    assert np.array_equal(g('S')[:32],S[:32])
    assert U[19,4]>0 and U[19,4]==U[20,4] and U[19,11]==U[20,11]
    assert S[33,2]==S[33,4]==0 and S[33,6]==U[19,4]
    assert np.isclose(h[h.vetoA==0].neto.sum(),U[1,5]) and np.isclose(h[h.vetoB==0].neto.sum(),U[2,5])
    assert np.allclose(ha[greeks].sum(axis=1)+ha.residuo-ha.costes,ha.neto)
    assert np.allclose(U[:,4],sel[:,0])
    print('Réplica controles y demás carteras OK. Pares',U[19,4])
if tag=='V6R':verify_rerun()
def annual_iv(x):
    n=x[8]
    return dict(pares=n,siempre_baja=1-x[12]/n,siempre_sube=x[12]/n,V5B=x[11]/n,hora=1-(x[12]+x[17]-2*x[18])/n,A=1-(x[12]+x[15]-2*x[16])/n,Brier_hora=x[20]/n,Brier_A=x[19]/n)
annual_iv_df=out([dict(anio=y,**annual_iv(X[M[:,0]//100==y].sum(0))) for y in range(2022,2027)],'volatilidad_anual')

