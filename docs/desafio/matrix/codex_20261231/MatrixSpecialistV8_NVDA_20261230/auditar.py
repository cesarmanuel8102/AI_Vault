from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path("resultado");R.mkdir(exist_ok=True)
prior=Path(r'D:\MatrixSpecialistV7_NVDA_20261229')
rc=js(tag+'.id.json');bt=js(tag+'.qc.json')
assert rc['sha256']==sha(tag+'.py') and rc['protocol']==sha('PROTOCOLO.md')=='3d5876e2f230423a4a996bfb352638b3fdd8bd7f6235388f6565e341950023b8'
for k,v in rc['modules'].items():assert sha(k)==v
for k,v in js(prior/'V7R.id.json')['modules'].items():assert sha(k)==v
assert bt['completed'] and bt['progress']==1 and bt['statistics']['Total Orders']=='0'
assert all(bt[k]==rc[k] for k in ['projectId','backtestId'])
rt=bt['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256')
assert rt['digestMS']=='m'+str(int(sig[:13],16))
def out(d,name):
    df=pd.DataFrame(d)
    df.to_csv(R/(name+'.csv'),index=False,float_format='%.10g')
    return df
f,T,events=js(tag+'.datos')
assert f==js(prior/'V7R.datos')[0]
assert rt['predMS']==js(prior/'V7R.qc.json')['runtimeStatistics']['predMS']
assert all(int(k.split(',')[3])//10000*4+(int(k.split(',')[3])//100%100-1)//3<int(k.split(',')[1]) for k in f)
T=np.array(T)
tags=['V5-B']+[''.join(k for a,k in enumerate('ABCD') if j&(1<<a)) for j in range(1,16)]+['C_media','D_ratio','D_pareado']
months=np.array([y*100+m for y in range(2022,2027) for m in range(1,13)])
check=js('V8Check.id.json')
copy=js('V8Check.qc.json')
assert check['modules']==rc['modules'] and check['protocol']==rc['protocol']
assert check['sha256']==sha('V8Check.py') and copy['completed'] and copy['progress']==1
assert copy['backtestId']==check['backtestId'] and copy['runtimeStatistics']['predMS']==rt['predMS']
assert sha('V8Check.datos')==read('V8Check.sha256')
assert copy['runtimeStatistics']['digestMS']=='m'+str(int(sha('V8Check.datos')[:13],16))
match,records=js('V8Check.datos')
assert match==sig
assert read('V8Check.py').split('def on_end_of_algorithm')[0]==read(tag+'.py').split('def on_end_of_algorithm')[0]
assert len(records)==60
M=[]
for m,row in zip(months,records):
    day,sep,stat=row.partition(',')
    assert int(day)==m
    if 'pred'+day in rt:assert stat[:200]==rt['pred'+day] and len(rt['pred'+day])==200
    M.append(np.array(list(map(float,stat.split(',')))))
M=np.array(M)
print('Coincidencia SHA-256 y predicciones comunes',sum(k.startswith('pred2') for k in rt))
assert M.shape==(60,33) and T.shape==(19,9)
keys=['n','Brier','signo','MAE_pb','Brier4','MAE_media','lado_cambia']
X=M[:,5:].reshape(60,4,7)
assert (X[:,:,0].sum(0)==3730).all() and int(rt['nObs'])==3730
x=X.sum(0)
assert np.allclose(x[0,1:4]/3730,pd.read_csv(prior/'resultado/prediccion_global.csv')[['Brier','signo','MAE_pb']].values,atol=1e-7)
def stats(m,j):
    vals=m.copy();vals[1:6]/=vals[0];vals[2]*=100
    return dict(modelo=tags[j],**dict(zip(keys,vals)))
pred=out([stats(v,j) for j,v in enumerate(x)],'prediccion')
out([dict(mes=m,**stats(v,j)) for m,u in zip(months,X) for j,v in enumerate(u)],'prediccion_mensual')
ready=out(pd.DataFrame(M[:,:5],columns=['vecinos','ridge','straddle','supera','direccional']).assign(mes=months),'disponibilidad')
entries=[];er=[];sigrows=[];proposed=[]
errors={1:'puntas',2:'referencia sin puntas',3:'presupuesto',4:'solapamiento'}
for day,t,choices,rows,fail,truth,aux in events:
    idn=day*1000+t
    y,a,mid=truth if truth else [np.nan]*3
    ask,mean=aux
    meta={int(u[0]):u for u in choices}
    assert len(meta)==len(choices)
    def info(j,i,b,k,m):
        v=meta[j%4 if j<16 else 0]
        assert v[1]==i
        return dict(id=idn,fecha=day,mes=day//100,minuto=t,modelo=tags[j],tipo={1:'call',2:'put',4:'strangle'}[i],banda=['0','1-3','4-7','8-14'][b],strike=(['ATM','ITM','OTM'] if i!=4 else ['alas1','alas2'])[k],dte=m,p=v[2],mediana=v[3],pool=v[4],ev_ref=v[5],ev_max=v[6],alza=y,mov_pb=a,medio=mid,ask=ask,media_orig=mean)
    codes=[]
    for mask,i,b,k,m,K,cost,sp,delta,gamma,vega,exitdata in rows:
        lag,value,se=exitdata
        fee=2 if i==4 else 1
        assert lag>=60 and 0<cost+fee<=1000.0001
        net=value-cost-2*fee
        for j in range(19):
            if not (mask>>j)&1:continue
            codes.append(j)
            entries.append(dict(**info(j,i,b,k,m),K='/'.join(map(str,K)),neto=net,estres=net-2*fee-sp-se,bruto=value-cost+sp+se,comision=2*fee,spread=sp+se,desembolso=cost+fee,delta=delta,gamma=gamma,vega=vega,salida=lag,retraso=lag-60))
    for mask,bad,i,b,k,m in fail:
        for j in range(19):
            if (mask>>j)&1:
                codes.append(j)
                er.append(dict(**info(j,i,b,k,m),causa=errors[bad]))
    assert len(codes)==len(set(codes))
    for l,i,p,mag,n,ev,best in choices:
        yes=l in codes
        assert (l+8 in codes)==yes and ((l+12 in codes)==(l+4 in codes))
        if mid>=0 and abs(mag-mid)>0.00051:assert yes==(mag>mid)
        if ask>=0 and abs(mag-ask)>0.00001:assert (l+4 in codes)==(mag>ask)
        if not l and mid>=0 and abs(mean-mid)>.00052:assert (16 in codes)==(mean>mid)
        if not l:assert yes==(17 in codes)==(18 in codes)
        sigrows.append(dict(id=idn,predictor=tags[l],tipo=i,p=p,mediana=mag,medio=mid,ask=ask,media_orig=mean,ref=ev,maximo=best,n=n,base=yes,estricto=l+4 in codes))
    proposed.append((idn,codes))
out(sigrows,'senales')
tr=out(entries,'operaciones')
failures=out(pd.DataFrame(er,columns=list(info(choices[0][0],choices[0][1],0,0,0))+['causa']),'exclusiones')
assert not tr.duplicated(['id','modelo']).any() and tr.id.is_monotonic_increasing
assert tr.alza.notna().all()
sample=[tr[tr.modelo==k].set_index('id').sort_index() for k in tags]
v0=sample[0]
orig=pd.read_csv(prior/'resultado/operaciones.csv')
base=orig[orig.modelo=='V5-B'].set_index('id').sort_index()
assert len(v0)==len(base)==103 and v0.index.equals(base.index)
assert v0[['tipo','K','dte','strike']].equals(base[['tipo','K','dte','strike']])
vs=['neto','estres','desembolso','spread','comision','salida']
out((v0[vs]-base[vs]).reset_index(),'conciliacion')
assert np.allclose(v0[vs],base[vs])
tr['ops']=1
def group(df,c):return df.groupby(c)[['ops','neto','estres']].sum()
P=np.stack([group(tr[tr.modelo==k],'mes').reindex(months,fill_value=0.).values for k in tags],axis=1)
days=np.sort(tr.fecha.unique())
Y=np.stack([group(tr[tr.modelo==k],'fecha').reindex(days,fill_value=0.).values[:,1:] for k in tags],axis=1)
assert np.allclose(Y.sum(0),P.sum(0)[:,1:])
monthly=out([dict(mes=int(months[m]),modelo=tags[j],ops=int(a),neto=b,estres=c) for m in range(60) for j,(a,b,c) in enumerate(P[m])],'mensual')
annual=out([dict(year=y,modelo=tags[j],ops=int(a),neto=b,estres=c) for y in range(2022,2027) for j,(a,b,c) in enumerate(P[months//100==y].sum(0))],'anual')

rows=[]
for j,k in enumerate(tags):
    u=sample[j];n=len(u);z=u.neto.sum();e=u.estres.sum()
    eq=np.r_[10000.,10000.+u.neto.cumsum().values]
    dd=(1.-eq/np.maximum.accumulate(eq)).max()
    M0=[n,z,e,(u.neto>0).sum(),u.desembolso.sum(),dd,min(0.,u.neto.min()),(u.retraso>0).sum(),u.spread.sum()]
    assert np.allclose(T[j],M0,atol=.0001),(T[j],M0)
    for record in [rt,copy['runtimeStatistics']]:
        if 'arm'+str(j) in record:assert np.allclose(M0,list(map(float,record['arm'+str(j)].split(','))),atol=.001)
    assert eq.min()>1000
    rows.append(dict(modelo=k,ops=n,neto=z,vsV5=z-4886,vsV7=z-301,vsV3=z-4192,vsV2=z-3248,peor=u.neto.min(),DD=dd*100,estres=e,win=100*(u.neto>0).mean(),por_op=z/n,sinDia=z-Y[:,j,0].max(),sinTres=z-np.sort(Y[:,j,0])[-3:].sum(),bruto=u.bruto.sum(),comision=u.comision.sum(),spread=u.spread.sum(),prima_media=u.desembolso.mean(),delta_abs=u.delta.abs().mean(),gamma=u.gamma.mean(),vega=u.vega.mean(),demora=(u.retraso>0).sum(),signo=100*((u.p>.5)==(u.alza==1)).mean(),MAE_pb=(u.mediana-u.mov_pb).abs().mean(),Brier=((u.p-u.alza)**2).mean(),minimo=eq.min(),fallan=(failures.modelo==k).sum()))
results=out(rows,'comparacion')
print(results[['modelo','ops','neto','peor','DD','estres','win','signo','fallan']].round(3).to_string(index=False))
out(tr.groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
out(tr.groupby(['modelo','banda','strike'],as_index=False)[['ops','neto','estres']].sum(),'seleccion')
print(pred.round(6).to_string(index=False))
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
    switch=(c.K!=d.K)|(c.dte!=d.dte)|(c.tipo!=d.tipo)
    diff=d.neto-c.neto
    assert abs(extra.neto.sum()-missing.neto.sum()+diff.sum()-y.neto.sum()+x.neto.sum())<.001
    changes.append(dict(contraste=key,n_par=len(common),lado=(c.tipo!=d.tipo).sum(),prima_extra=(d.desembolso-c.desembolso).sum(),cambian=int(switch.sum()),neto_par_base=c.neto.sum(),neto_par_nuevo=d.neto.sum(),delta_par=diff.sum(),delta_cambio=diff[switch].sum(),ganan=(diff>0).sum(),pierden=(diff<0).sum(),extra=len(extra),neto_extra=extra.neto.sum(),excluidas=len(missing),neto_excluido=missing.neto.sum(),ganadoras_excluidas=(missing.neto>0).sum(),perdedoras_excluidas=(missing.neto<0).sum(),ganancia_sacrificada=missing.loc[missing.neto>0,'neto'].sum(),perdida_evitada=-missing.loc[missing.neto<0,'neto'].sum()))
for j,k in enumerate(tags):
    if j:add(0,j)
    contrast(k+' vs Cash',P[:,j,1:],Y[:,j])
for h,c in enumerate('ABCD'):
    bit=1<<h
    idx=np.array([j for j in range(16) if not j&bit])
    for j in idx:add(j,j+bit)
    contrast('Efecto '+c,(P[:,idx+bit,1:]-P[:,idx,1:]).mean(1),(Y[:,idx+bit]-Y[:,idx]).mean(1))

add(16,4);add(17,8);add(18,8)
ch=out(changes,'cambios');dfdiff=out(diffs,'diferencias')
ratios=[]
for j in (1,2,3):
    for col in range(1,6):
        terms.append((tags[j]+' vs V5-B',keys[col],X[:,j,col]-X[:,0,col],X[:,0,0]))
for j in range(8):
    a=sample[j];b=sample[j+8]
    ids=a.index.intersection(b.index)
    assert b.index.isin(a.index).all() and (b.loc[ids].desembolso<=a.loc[ids].desembolso+.0001).all()
w=np.random.default_rng(301226).multinomial(60,[1/60]*60,50000).astype(float)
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
assert len(iv)>115 and np.isfinite(boot).all()
print('OK',len(iv),crit)

