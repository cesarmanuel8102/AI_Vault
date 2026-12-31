from prep import *
import sys,pandas as pd,numpy as np
import mf_signals_v7 as J
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV6_NVDA_20261229')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='dbaf1b3593be22da023cb4ff45b906f3e6f088301c7ab58528609b2d439082cc'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in js(prior/'V6R.id.json')['modules'].items():
    if k!='mf_signals_v6.py':assert sha(k)==v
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
f,M,T,events=js(tag+'.datos')
if Path(tag+'.alt').exists():
    trace=js(tag+'.alt'); assert len(trace)==len(events)
    for x,y in zip(events,trace):x[12]=y
M=np.array(M);T=np.array(T)
f=np.array([z.split(',')[1:] for z in f],int)
assert f.shape==(20,8) and all((d//10000)*4+(d//100%100-1)//3<q for q,_,d,*v in f)
out(pd.DataFrame(f[:,[0,1,2,3,7]],columns=['q','general','ultimo','NVDA','IV']),'ajustes')
assert M.shape==(60,13) and T.shape==(22,9)
assert np.array_equal(M[:,0],[y*100+m for y in range(2022,2027) for m in range(1,13)])
tags=['V5-B']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['0DTE','1-3DTE','4-7DTE','8-14DTE','C_fijo','C_IV']
months=M[:,0].astype(int)
old=pd.read_csv(prior/'resultado/mensual.csv')
op=pd.read_csv(prior/'resultado/prediccion_mensual.csv')
oldr=pd.read_csv(prior/'resultado/comparacion.csv')
cohort=pd.read_csv(prior/'resultado/griegas.csv')
keys=['Brier','signo','MAE_pb','MAE_min','Brier_cruce']
X=M[:,1:]
assert X[:,0].sum()==3730==int(rt['nObs'])
assert np.array_equal(op.mes,months)
assert np.allclose(X[:,1:6]/X[:,0:1],op[keys].to_numpy(),atol=1e-6)
assert np.array_equal(X[:,8],op.iv_pares) and np.allclose(X[:,10]/X[:,8],op.MAE_IV)
audit=[];signals=[];candidates=[];entries=[];tests=[];extensions=[]
status={-1:'no listado',0:'valorable',1:'puntas',2:'capital',3:'IV ausente',4:'ATM cambio'}
def rate(x,y):return x/y if y else np.nan
def opt(i,j):
    return ['ATM','ITM','OTM'][j] if i!=4 else ['alas1','alas2'][j]
for r in events:
    day,t,i,s,ok,pu,mag,*_=r
    y,trace,which,check,ids,trades=r[11:]
    kind={1:'call',2:'put',4:'strangle'}[i]
    n=day*1000+t
    base=dict(id=n,fecha=day,mes=day//100,minuto=t,tipo=kind,spot=s,acelera=ok,p_alza=pu,prev_pb=mag)
    base.update(alza=y[0] if y else np.nan,mov_pb=y[1] if y else np.nan,duracion=y[2] if y else np.nan)
    signals.append(base)
    for b in range(4):audit.append(dict(**base,banda=tags[16+b],estado=status[r[7+b]]))
    for b,j,dte,state,*a in trace:
        k=2 if i==4 else 1
        candidates.append(dict(id=n,banda=tags[16+b],dte=dte,strike=opt(i,j),estado=status[state],prima=a[0] if a else None,K='/'.join(map(str,a[1:k+1])),ev=a[k+1] if state==0 else None,ev_iv=a[k+2] if state==0 else None,gamma_neta=a[k+3] if state==0 else None))
    for j,code in enumerate(ids):
        pick=which[j]
        tests.append(dict(id=n,modelo=tags[j],t=t,eleccion=pick,estado={-1:'sin seleccion',-2:'puntas',-3:'presupuesto',-4:'solapamiento'}.get(code,'ejecutada')))
        if code<0:continue
        ext=code>=100;idx=code%100
        band,k,dte,strikes,a,f0,h,stat,end60,end90=trades[idx]
        assert pick==10*band+k
        lag,val,l=end90 if ext else end60
        assert lag>=(90 if ext else 60) and a+f0<=1000
        if ext:
            assert 8<=j<16 and check[4] and check[5] and check[-1][str(idx)]>0 and end60 is not None
            sign=1 if i==1 else -1 if i==2 else np.sign(check[3]-s)
            h1,h2,h3=np.diff(np.log(check[:4]))*sign
            assert 0<h1<h2<h3
            extensions.append(dict(id=n,modelo=tags[j],r1=h1,r2=h2,r3=h3,neto59=check[-1][str(idx)],neto60=end60[1]-a-2*f0,neto90=val-a-2*f0,cambio=val-end60[1]))
        u,z,score,g,theta,delta,vega=stat if stat else [np.nan]*7
        net=round(val-a-2*f0,8)
        entries.append(dict(**base,modelo=tags[j],banda=tags[16+band],dte=dte,strike=opt(i,k),K='/'.join(map(str,strikes)),desembolso=a+f0,neto=net,estres=net-2*f0-h-l,comision=2*f0,spread=h+l,bruto=net+2*f0+h+l,extension=int(ext),salida=lag,retraso=lag-(90 if ext else 60),EV=u,EV_IV=z,score=score,gamma=g,theta=theta,delta=delta,vega=vega))

signals=out(signals,'senales');audit=out(audit,'cobertura');tests=out(tests,'elegibilidad')
if candidates:out(candidates,'candidatos')
tr=out(entries,'operaciones')
extdf=out(pd.DataFrame(extensions,columns=['id','modelo','r1','r2','r3','neto59','neto60','neto90','cambio']),'extensiones')
assert len(signals)==signals.id.nunique() and tr.groupby(['modelo','id']).size().max()==1
sample=[tr[tr.modelo==k].set_index('id').sort_index() for k in tags]
v0=sample[0]
assert len(v0)==len(cohort)==103
verify=out(pd.DataFrame(dict(id=v0.index,fecha=v0.fecha.values-cohort.fecha,minuto=v0.minuto.values-cohort.minuto,tipo=v0.tipo.map({'call':1,'put':2,'strangle':4}).values-cohort.tipo,neto=v0.neto.values-cohort.neto,estres=v0.estres.values-cohort.estres)),'conciliacion')
assert np.allclose(verify.iloc[:,1:].to_numpy(),0,atol=1.e-6)
def group(df,c):
    return df.groupby(c)[['ops','neto','estres']].sum()
tr['ops']=1
P=np.stack([group(tr[tr.modelo==k],'mes').reindex(months,fill_value=0.).values for k in tags],axis=1)
days=np.sort(signals.fecha.unique())
Y=np.stack([group(tr[tr.modelo==k],'fecha').reindex(days,fill_value=0.).values[:,1:] for k in tags],axis=1)
assert np.allclose(Y.sum(0),P.sum(0)[:,1:])
assert np.allclose(P[:,0],old[old.modelo=='V5-B'][['ops','neto','estres']].to_numpy())
monthly=out([dict(mes=int(months[m]),modelo=tags[j],ops=int(a),neto=b,estres=c) for m in range(60) for j,(a,b,c) in enumerate(P[m])],'mensual')
annual=out([dict(year=y,modelo=tags[j],ops=int(a),neto=b,estres=c) for y in range(2022,2027) for j,(a,b,c) in enumerate(P[months//100==y].sum(0))],'anual')
rows=[]
for j,k in enumerate(tags):
    u=sample[j];n=len(u);z=u.neto.sum();e=u.estres.sum();amt=u.desembolso.sum()
    eq=np.r_[10000.,10000.+u.neto.cumsum().values]
    dd=(1.-eq/np.maximum.accumulate(eq)).max()
    M0=[n,z,e,(u.neto>0).sum(),u.extension.sum(),dd,min(0.,u.neto.min()),(u.retraso>0).sum(),amt]
    assert np.allclose(T[j],M0,atol=.0001),(T[j],M0)
    if 'arm'+str(j) in rt:assert np.allclose(M0,list(map(float,rt['arm'+str(j)].split(','))),atol=.001)
    rows.append(dict(modelo=k,ops=n,neto=z,vsV5=z-4886,vsV3=z-4192,vsV2=z-3248,peor=u.neto.min(),DD=dd*100,estres=e,win=100*rate((u.neto>0).sum(),n),por_op=rate(z,n),sinDia=z-Y[:,j,0].max(),sinTres=z-np.sort(Y[:,j,0])[-3:].sum(),bruto=u.bruto.sum(),comision=u.comision.sum(),spread=u.spread.sum(),prima_media=u.desembolso.mean(),por_prima=100*rate(z,amt),delta_abs=u.delta.abs().mean(),gamma=u.gamma.mean(),theta=u.theta.mean(),vega=u.vega.mean(),extension=u.extension.sum(),demora=(u.retraso>0).sum(),signo=100*((u.p_alza>.5)==(u.alza==1)).mean(),MAE_pb=(u.prev_pb-u.mov_pb).abs().mean(),Brier=((u.p_alza-u.alza)**2).mean(),top3=u.neto.nlargest(3).sum()))
results=out(rows,'comparacion')
out(tr.groupby(['modelo','tipo','banda','strike'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'instrumentos')
print(results[['modelo','ops','neto','peor','DD','estres','win','extension','sinDia']].round(3).to_string(index=False))
print('Entradas V5-B conciliadas',len(v0))
terms=[];diffs=[];changes=[];unique=set()
def contrast(label,p,y):
    for i,k in enumerate(['neto','estres']):
        terms.append((label,k,p[:,i],None))
        d=p[:,i].sum()
        diffs.append(dict(contraste=label,metrica=k,cambio=d,sinDia=d-y[:,i].max(),sinTres=d-np.sort(y[:,i])[-3:].sum(),meses_gana=int((p[:,i]>0).sum()),meses_pierde=int((p[:,i]<0).sum())))
def add(a,b):
    key=tags[b]+' vs '+tags[a]
    if key in unique:return
    unique.add(key)
    contrast(key,P[:,b,1:]-P[:,a,1:],Y[:,b]-Y[:,a])
    x=sample[a];y=sample[b]
    missing=x.loc[x.index.difference(y.index)];extra=y.loc[y.index.difference(x.index)]
    common=x.index.intersection(y.index)
    c=x.loc[common];d=y.loc[common]
    switch=(c.K!=d.K)|(c.dte!=d.dte)
    diff=d.neto-c.neto
    assert abs(extra.neto.sum()-missing.neto.sum()+diff.sum()-y.neto.sum()+x.neto.sum())<.001
    changes.append(dict(contraste=key,n_par=len(common),cambian=int(switch.sum()),neto_par_base=c.neto.sum(),neto_par_nuevo=d.neto.sum(),delta_par=diff.sum(),delta_cambio=diff[switch].sum(),ganan=(diff>0).sum(),pierden=(diff<0).sum(),extra=len(extra),neto_extra=extra.neto.sum(),excluidas=len(missing),neto_excluido=missing.neto.sum(),ganadoras_excluidas=(missing.neto>0).sum(),perdedoras_excluidas=(missing.neto<0).sum(),ganancia_sacrificada=missing.loc[missing.neto>0,'neto'].sum(),perdida_evitada=-missing.loc[missing.neto<0,'neto'].sum()))
for j,k in enumerate(tags):
    if j:add(0,j)
    contrast(k+' vs Cash',P[:,j,1:],Y[:,j])
for h,c in enumerate('ABCD'):
    bit=1<<h
    idx=np.array([j for j in range(16) if not j&bit])
    for j in idx:add(j,j+bit)
    contrast('Efecto '+c,(P[:,idx+bit,1:]-P[:,idx,1:]).mean(1),(Y[:,idx+bit]-Y[:,idx]).mean(1))
for j in range(16,22):add(j,4)
for j in range(16,20):
    for k in range(j+1,20):add(j,k)
ch=out(changes,'cambios');dfdiff=out(diffs,'diferencias')
flags=(v0.acelera==1)
stats=[]
for k,z in [('Todas',v0),('Confirma',v0[flags]),('Rechaza',v0[~flags])]:
    stats.append(dict(grupo=k,n=len(z),signo=100*((z.p_alza>.5)==(z.alza==1)).mean(),mov_pb=z.mov_pb.mean(),cola_pct=100*(z.mov_pb>=150).mean(),neto=z.neto.sum(),acierto_op=100*(z.neto>0).mean()))
pred=out(stats,'prediccion')
def bymonth(x):return x.groupby(v0.mes).sum().reindex(months,fill_value=0).values.astype(float)
ratios=[]
for k,x in [('signo',((v0.p_alza>.5)==(v0.alza==1)).astype(float)),('magnitud',v0.mov_pb),('cola',(v0.mov_pb>=150).astype(float))]:
    ratios.append((len(terms),bymonth(x*(~flags)),bymonth(~flags)))
    terms.append(('B confirma vs rechaza',k,bymonth(x*flags),bymonth(flags)))
w=np.random.default_rng(291226).multinomial(60,[1/60]*60,50000).astype(float)
z=np.array([a[2] for a in terms]).T
point=z.sum(0);boot=w@z
for i,(_,_,_,den) in enumerate(terms):
    if den is not None:
        point[i]/=den.sum()
        
        assert (w@den).min()>0
        boot[:,i]/=w@den
for j,a,b in ratios:
    assert (w@b).min()>0
    point[j]-=a.sum()/b.sum()
    boot[:,j]-=(w@a)/(w@b)
sd=boot.std(0,ddof=1)
crit=np.quantile(np.max(abs(boot-point)/np.maximum(sd,1e-10),axis=1),.95)
iv=out([dict(contraste=k,metrica=m,cambio=point[i],inf95=point[i]-crit*sd[i],sup95=point[i]+crit*sd[i],critico=crit) for i,(k,m,_,_) in enumerate(terms)],'intervalos')
assert len(iv)>140 and np.isfinite(boot).all()
print('OK',len(iv),crit)

