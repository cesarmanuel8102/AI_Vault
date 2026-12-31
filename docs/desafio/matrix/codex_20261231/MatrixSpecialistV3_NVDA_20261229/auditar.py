from prep import *
import sys,numpy as np,pandas as pd
import mf_signals_v3 as V
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV2_NVDA_20261229')
ref=js(prior/'Y.id.json')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='1183e626d20d8756bbbe4cccdbdd0e385a6ced318395eae1b614f84cab2f5eb4'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in ref['modules'].items():assert sha(k)==v
assert bt['completed'] and bt['progress']==1 and bt['statistics']['Total Orders']=='0'
assert all(bt[k]==rc[k] for k in ['backtestId','projectId'])
rt=bt['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256')
if rt.get('digestMS'):assert rt['digestMS']=='m'+str(int(sig[:13],16))
events=list(csv.DictReader(read('eventos.csv').splitlines()))
for s in V.SYMS:
    rows=[r for r in events if r['simbolo']==s and r['aceptacion']]
    assert V.FILINGS[s]==[int(r['fecha']) for r in rows]
    assert all(r['aceptacion'][:8]<=r['fecha'] and len(r['aceptacion'])==14 for r in rows)
def out(data,name):
    a=pd.DataFrame(data);a.to_csv(R/(name+'.csv'),index=False,float_format='%.10g')
    return a
lines=[s.split(',') for s in read(tag+'.datos').split('|')]
def group(k):return [s[1:] for s in lines if s[0]==k]
cover=out(pd.DataFrame([dict(year=int(y),symbol=s,**{k:int(v) for k,v in (a.split('=') for a in z)}) for y,s,*z in group('A')]).fillna(0),'cobertura')
fit=np.array(group('F'),int)
assert fit.shape==(20,7) and all((d//10000)*4+(d//100%100-1)//3<q for q,_,d,*rest in fit)
out(pd.DataFrame(fit,columns=['q','general','ultimo',*V.SYMS]),'ajustes')
M=np.array(group('M'),float);T=np.array(group('R'),float)
assert M.shape==(60,110) and T.shape==(19,56) and np.array_equal(T[:,0],np.arange(19))
assert np.array_equal(M[:,0],[y*100+i for y in range(2022,2027) for i in range(1,13)])
X=M[:,1:53].reshape(60,4,13)
P=M[:,53:].reshape(60,19,3)
assert np.all(X[:,:,0]>0)
assert np.all(cover.groupby('symbol')['H1'].sum()>0)
assert cover[cover.symbol=='META'].orig.sum()>5000
if tag!='V3':
    baseline=[l.split(',') for l in read('V3.datos').split('|')]
    orig_m=np.array([l[1:] for l in baseline if l[0]=='M'],float)
    orig_r=np.array([l[1:] for l in baseline if l[0]=='R'],float)
    ix=[0,1,2,3,8,9,10,11,16,17]
    print('DeltaMax without C or META:',abs(orig_r[ix,:]-T[ix,:]).max())
    assert np.allclose(orig_m[:,1:40],M[:,1:40],atol=1e-5)
    assert np.allclose(orig_r[ix,:],T[ix,:],atol=1e-5)
    assert np.allclose(orig_m[:,53:].reshape(60,19,3)[:,ix],M[:,53:].reshape(60,19,3)[:,ix],atol=1e-5)
n=X[:,:,0].sum(0)
U=T[:,1:28];by=T[:,28:49].reshape(19,7,3);sel=T[:,49:]
tags=['V2']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+list(V.SYMS[1:])
names=['Brier','signo','MAE_pb','MAE_min','Brier_cruce']
old=pd.read_csv(prior/'resultado/mensual.csv')
old=old[old.modelo=='1+2+3'].rename(columns={'acierto':'signo'})
assert np.array_equal(old.mes.values,M[:,0])
ver=out([dict(mes=int(M[i,0]),n=int(v[0]),dif_n=int(v[0]-old.n.iloc[i]),dif_ops=P[i,0,0]-old.ops.iloc[i],dif_neto=P[i,0,1]-old.neto.iloc[i],dif_estres=P[i,0,2]-old.estres.iloc[i],**dict(zip(names,v[3:8]/v[0]-old[names].iloc[i].values))) for i,v in enumerate(X[:,0])],'conciliacion')
print('MaxDeltas',ver.drop(columns=['mes','n']).abs().max().round(8).to_dict())
assert n[0]==int(rt['nObs'])==3730 and np.allclose(ver.iloc[:,2:].values,0,atol=1.e-6)
assert U[0,4]==77 and abs(U[0,5]-3248)<.001 and U[0,15]==-352 and abs(U[0,14]-.0339093)<1.e-5
metric=[]
for i,s in enumerate(V.SYMS):
    for j,l in [(3,'Matrix'),(8,'hora')]:
        v=X[:,i].sum(0)
        metric.append(dict(simbolo=s,metodo=l,n=int(v[0]),subidas=v[1]/v[0],cruces=int(v[2]),**dict(zip(names,v[j:j+5]/v[0]))))
pred=out(metric,'prediccion')
print(pred.round(5).to_string(index=False))
mpred=out([dict(mes=int(M[i,0]),simbolo=s,n=v[0],metodo=l,**dict(zip(names,v[j:j+5]/v[0]))) for i,xx in enumerate(X) for s,v in zip(V.SYMS,xx) for j,l in [(3,'Matrix'),(8,'hora')]],'prediccion_mensual')
rows=[];veh=[];slabels=['call','put','strangle']
for j,z in enumerate(U):
    assert np.allclose(P[:,j,:].sum(0),z[4:7],atol=1.e-4)
    for a in [by[j,:4],by[j,4:]]:assert np.allclose(a.sum(0),z[4:7],atol=1e-4)
    if rt.get('arm'+str(j)):assert np.allclose([z[4],z[5],z[15],z[6],z[14]],list(map(float,rt['arm'+str(j)].split(','))),atol=1e-6)
    assert z[0]==sum(z[1:5]) and int(z[26])==int(sel[j,0])
    if j<16 and j&2:assert by[j,4,0]==0
    if j<16 and not j&4:assert by[j,0,0]==z[4]
    if j<16 and not j&8:assert by[j,6,0]==0
    if j>=16:assert by[j,j-15,0]==z[4]
    for i,k in enumerate(V.SYMS+tuple(slabels)):
        a,b,c=by[j,i]
        veh.append(dict(modelo=tags[j],tipo='simbolo' if i<4 else 'estructura',clave=k,ops=int(a),neto=b,estres=c))
    nn=sel[j,0];a=z[4]
    rows.append(dict(modelo=tags[j],ops=int(a),extra=int(a-77),neto=z[5],dif=z[5]-3248,peor=z[15],DD=100*z[14],estres=z[6],exMejor=z[5]-z[23],exMejorX2=z[6]-z[25],positivo=z[7]/a if a else None,neto_op=z[5]/a if a else None,comision=z[9],spread=z[10],bruto=sum(z[[5,9,10]]),capital_op=z[8]/a if a else None,cierres_tarde=int(z[11]),max_min=int(z[21]),solapamiento=int(z[1]),cotizacion=int(z[2]),capital=int(z[3]),dia_peor=z[24],fecha=int(z[16]),minuto=int(z[17]),simbolo=V.SYMS[int(z[18])] if z[15] else '-',pata={0:'-',1:'call',2:'put',4:'strangle'}[int(z[19])],n_eval=int(nn),**dict(zip(names,sel[j,1:6]/nn if nn else [None]*5))))
results=out(rows,'comparacion')
vehicle=out(veh,'desglose')
monthly=out([dict(mes=int(M[m,0]),modelo=tags[j],ops=int(a),neto=b,estres=c) for m in range(60) for j,(a,b,c) in enumerate(P[m])],'mensual')
annual=out([dict(year=y,modelo=tags[j],ops=int(a),neto=b,estres=c) for y in range(2022,2027) for j,(a,b,c) in enumerate(P[M[:,0]//100==y].sum(0))],'anual')
print(results[['modelo','ops','neto','peor','DD','estres','exMejor','positivo','n_eval','signo']].round(4).to_string(index=False))
# One common family across return, stress and prediction.
terms=[]
def add(k,kind,x,den=None):
    if np.max(abs(x))>1.e-10:terms.append((k,kind,x,den))
margins=[];pair_rows=[]
# Upper bound on best incremental day = best day treatment minus worst day reference.
# Tighten with each month's count and extreme possible single results.
def limits(j):
    z=U[j];nj=P[:,j,0];mj=P[:,j,1];sj=P[:,j,2];nz=nj>0
    high=np.where(nz,np.minimum(z[23],np.maximum(0,mj-np.maximum(nj-1,0)*z[15])),0)
    low=np.where(nz,np.maximum(z[24],np.minimum(0,mj-np.maximum(nj-1,0)*z[20])),0)
    up=np.where(nz,np.minimum(z[25],np.maximum(0,sj-np.maximum(nj-1,0)*z[22])),0)
    down=np.where(nz,np.maximum(np.minimum(3,nj)*z[22],np.minimum(0,sj-np.maximum(nj-1,0)*z[20])),0)
    return np.stack((high,up),1),np.stack((low,down),1)
def lv(j,i):return limits(j)[0]-limits(i)[1]
def gain(k,change,bound):
    for h,field in enumerate(('neto','estres')):add(k,field,change[:,h])
    net,st=change.sum(0);dn,ds=change.sum(0)-bound.max(0)
    return dict(contraste=k,neto=net,estres=st,piso_sin_mejor=dn,piso_estres_sin_mejor=ds)
for j in range(16):
    if j:margins.append(gain(tags[j]+' vs V2',P[:,j,1:]-P[:,0,1:],lv(j,0)))
    for k in range(2):add(tags[j]+' vs efectivo',('neto','estres')[k],P[:,j,k+1])
for i in range(4):
    comp=[];bound=[]
    for j in range(16):
        if j&(1<<i):continue
        k=j+(1<<i)
        a=P[:,k,1:]-P[:,j,1:]
        b=lv(k,j)
        comp.append(a);bound.append(b)
        pair_rows.append(dict(factor='ABCD'[i],control=tags[j],cambio=tags[k],**gain('par '+tags[k]+' vs '+tags[j],a,b)))
    margins.append(gain('efecto '+'ABCD'[i],np.mean(comp,axis=0),np.mean(bound,axis=0)))
daily=np.array(group('D'),float)
assert daily.shape==(19,3) and np.array_equal(daily[:,0],np.arange(1,20))
for i,k in enumerate(margins):
    k['sin_mejor']=k['neto']-daily[i,1]
    k['sin_mejor_x2']=k['estres']-daily[i,2]
    assert k['sin_mejor']>=k['piso_sin_mejor']-.001 and k['sin_mejor_x2']>=k['piso_estres_sin_mejor']-.001
bounds=out(margins,'diferencia')
pairs=out(pair_rows,'pares')
for j,s in enumerate(V.SYMS):
    for k in [0,2,3,4]:add(s+' vs hora',names[k],X[:,j,8+k]-X[:,j,3+k],X[:,j,0])
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000).astype(float)
z=np.array([a[2] for a in terms]).T
point=z.sum(0);boot=w@z
for i,(_,_,_,den) in enumerate(terms):
    if den is not None:
        point[i]/=den.sum()
        boot[:,i]/=w@den
sd=boot.std(0,ddof=1)
crit=np.quantile(np.max(abs(boot-point)/np.maximum(sd,1e-10),1),.95)
iv=out([dict(contraste=k,metrica=m,cambio=point[i],inf95=point[i]-crit*sd[i],sup95=point[i]+crit*sd[i],critico=crit) for i,(k,m,_,_) in enumerate(terms)],'intervalos')
print(iv[iv.contraste.str.startswith(('efecto','ABCD vs'))].round(3).to_string(index=False))

