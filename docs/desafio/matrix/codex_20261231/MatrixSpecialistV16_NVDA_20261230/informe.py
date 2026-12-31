from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV15_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='0f3924fcd4f217f90f36b52371574be8c75ba2c12b3142099a331517a78390a1'
assert rid['modules']==js('V16.id.json')['modules']
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v16.py':assert v==js(prev/'V15.id.json')['modules'][k]
rt=qc['runtimeStatistics'];sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d
data=js(tag+'.datos')
skips=[];audit=[]
if tag=='HIST3':
    skips,audit,missing,recovered,blocked=data.pop()
    print('Missing counterfactuals / recovered / blocked',missing,recovered,blocked)
    Path(R/'incidencias.json').write_text(json.dumps(dict(missing=missing,recovered=recovered,blocked=blocked)),encoding='utf8')
    print('Incomplete',skips)
    out([dict(q=q,year=q//4,quarter=q%4+1,missing=','.join(map(str,h)),partial=','.join(m)) for q,h,m in skips],'huecos')
    out([dict(q=q,year=q//4,quarter=q%4+1,**dict(zip(['times','NVDA','SPY','QQQ','SMH','all'],ls))) for q,ls in audit],'disponibilidad')
rec,book,tally,cv,train,mdata,num,ctrl,tr12,c12,tr10,c10,b10=data
c12.setdefault('priced',0)
c10.setdefault('origin',0)
first,last={'V16':(2022,2026),'ANT':(2019,2021),'HIST3':(2015,2018)}[tag]
months=[i*100+j for i in range(first,last+1) for j in range(1,13)]
assert len(train)==len(months)//3 and len(rec)==len(set((d,m) for d,m,*_ in rec))==num[0]
assert num[0]+num[1]==c12['priced']
assert all((day//10000)*4+(day//100%100-1)//3<q and nb<=n for q,ls in train for n,nb,day,nmods in ls)
out([dict(trimestre=q,decision=k,n=n,positivos=nb,ultimo=day,ajustes=nn) for q,ls in train for k,(n,nb,day,nn) in enumerate(ls)],'entrenamiento')
out([{**c10,'etiquetas':rt['nObs'],'admitidas':num[0],'resto':num[1]}],'embudo')
labels=['Delta','Gamma','Vega','Theta','Spread','Desplazamiento','PendNVDA','TramosNVDA','PendPrima','TramosPrima']
names=['Comun']+[''.join(c for j,c in enumerate('ABCD') if 1<<j&i) for i in range(1,16)]+['V13-A','Espera5']+['AB_sin_'+k for k in labels]+['Contexto','AB_Contexto']
steps=['Compra','Venta30','Venta45','Venta75']
ops=[];wide=[];nlog=[]
for dt,t,ty,dte,K,entries,prices,masks,truth,near in rec:
    h=dict(id=dt*1000+t,fecha=dt,mes=dt//100,t=t,tipo={1:'call',2:'put',4:'strangle'}[ty],dte=dte,K='/'.join('%g'%v for v in K))
    f=len(K)
    for j,ds in enumerate(near):
        if ds:nlog.append({**h,'pregunta':steps[j],'d0':ds[0],'d1':ds[1],'y':truth[j]})
    for i,code in enumerate(names):
        wait,x,y,z=[(k>>i)&1 for k in masks]
        if i in (16,17):assert wait==i-16 and x==y==z==0
        k=0 if x else 1 if y else 3 if z else 2
        u=[30,45,60,75][k]
        e=entries[wait]
        op={**h,'modelo':code,'operada':int(bool(e)),'espera':wait,'objetivo':u,'neto':0.,'estres':0.,'debit':0.,'late':0,'comision':0,'spread':0}
        ops.append(op)
        if not e:continue
        a,sp=e;lag,b,l=prices[k]
        assert lag>=u and t+lag<960 and a/100+f<=1000
        net=(b-a)/100-2*f;cost=(sp+l)/200
        op.update(entrada=t+1+wait*5,salida=t+lag,ask=a/100,bid=b/100,debit=a/100+f,neto=net,estres=net-2*f-cost,late=int(lag>u),comision=2*f,spread=cost)
out(pd.DataFrame(nlog,columns=['id','fecha','mes','t','tipo','dte','K','pregunta','d0','d1','y']),'vecinos')
ops=out(pd.DataFrame(ops,columns=['id','fecha','mes','t','tipo','dte','K','modelo','operada','espera','objetivo','neto','estres','debit','late','comision','spread','entrada','salida','ask','bid']),'operaciones')
def get(i):return ops[ops.modelo==names[i]].set_index('id').astype({c:float for c in ['neto','estres','debit','operada','late','espera']})
base=get(16);delay=get(17)
if tag!='HIST3':
    prevtag='V15' if tag=='V16' else 'ANT'
    prior=pd.read_csv(prev/'resultado'/prevtag/'operaciones.csv')
    priorraw=js(prev/(prevtag+'.datos'))
    print('Previous parent',priorraw[-6:]==[ctrl,tr12,c12,tr10,c10,b10])
    assert rt['predMS']==js(prev/(prevtag+'.qc.json'))['runtimeStatistics']['predMS']
    for i in (16,17):
        a=prior[prior.modelo==names[i]].set_index('id');z=get(i)
        assert list(a.index)==list(z.index) and list(a.tipo)==list(z.tipo)
        for c in ['ask','bid','neto','estres','entrada','salida','operada','dte']:
            assert np.allclose(a[c],z[c],equal_nan=True),c
        assert all(np.allclose([float(u) for u in str(x).split('/')],[float(u) for u in str(y).split('/')]) for x,y in zip(a.K,z.K))
print('Controls OK',tag,num)
table=[];book=np.array(book)
for g in (0,1):
    for i,code in enumerate(names):
        n,z,stress,w,debit,dd,bad,late,miss,wait=book[g,i]
        if g==0:
            a=get(i);eq=10000+np.r_[0,a.neto].cumsum()
            assert np.allclose([a.operada.sum(),a.neto.sum(),a.estres.sum(),(a.neto>0).sum(),a.debit.sum(),max(1-eq/np.maximum.accumulate(eq)),min([0]+list(a.neto)),a.late.sum(),len(a)-a.operada.sum(),(a.operada*a.espera).sum()],book[g,i],rtol=0,atol=.000006)
            assert np.allclose(np.fromstring(rt['arm'+str(i)],sep=','),book[g,i],rtol=0,atol=6e-6)
        row=dict(modelo=code,n=n,acierto=100*w/n if n else None,neto=z,vs13=z-book[g,16,1],vs5=z-book[g,17,1],peor=bad if n else None,dd=dd*100 if not g else None,estres=stress,ganadoras=w,espera=wait,fallos=miss,retraso=late)
        if not g:
            for j,h in enumerate((base,delay)):
                d=a.neto-h.neto
                x=a.estres-h.estres
                row['sin_dia'+str(j)]=x.sum()-x.groupby(h.fecha).sum().max() if len(a) else None
                row['pierde_gan'+str(j)]=((a.neto<=0)&(h.neto>0)).sum()
                row['recupera'+str(j)]=((a.neto>0)&(h.neto<=0)).sum()
                row['beneficia'+str(j)]=(d>0).sum()
                row['dana'+str(j)]=(d<0).sum()
        (wide if g else table).append(row)
for j,i in enumerate((0,15,16,17)):
    for g in (0,1):assert np.allclose(np.sum([v[g][j] for _,v in mdata],axis=0),book[g,i,1:3])
if tag=='HIST3':
    for r in wide:r['sin_valorar']=len(missing);r['fallos']-=len(missing)
out(wide,'descartadas')
df=pd.DataFrame(table)
months=[v for v in months if (v//100)*4+(v%100-1)//3 not in {q for q,h,m in skips}]
assert len(months)>0
m=ops.groupby(['mes','modelo'])[['neto','estres','operada']].sum().reindex(pd.MultiIndex.from_product([months,names],names=['mes','modelo']),fill_value=0).astype(float)
out(m.reset_index(),'mensual')
out(m.groupby([m.index.get_level_values(0)//100,'modelo']).sum().reset_index(),'anual')
rng=np.random.default_rng(160001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
for key in ('neto','estres'):
    a=m[key].unstack().loc[:,names].to_numpy()
    both=np.stack([a-a[:,[16]],a-a[:,[17]]],axis=2)
    sim=(w@both.reshape(len(months),-1)).reshape(len(w),len(names),2)
    diff=both.sum(0)
    width=np.quantile(abs(sim[:,:16]-diff[:16]).max(axis=(1,2)),.95)
    for k,post in enumerate(('13','5')):
        u=key+'_'+post
        df[u+'_lo'],df[u+'_hi']=np.quantile(sim[:,:,k],[.025,.975],axis=0)
        df[u+'_aj_lo']=np.where(df.index<16,diff[:,k]-width,np.nan)
        df[u+'_aj_hi']=np.where(df.index<16,diff[:,k]+width,np.nan)
out(df,'comparacion')
meas=[];caps=[];tally=np.array(tally)
for g,co in enumerate(('V13','Resto')):
    for j,task in enumerate(steps):
        assert cv[g][j][0]==num[g]-(len(missing) if g==1 and tag=='HIST3' else 0)
        caps.append(dict(cohorte=co,pregunta=task,**dict(zip(['ventanas','etiqueta','comun','A','B','AB','vecinos'],cv[g][j])),completas=tally[g,j,0,0]))
    for j,task in enumerate(steps+['TOTAL']):
        mat=tally[g,j] if j<4 else tally[g].sum(0)
        for i,(n,pos,acts,tp,ok,brier,pr) in enumerate(mat):
            tn=n-pos-acts+tp
            assert ok==tp+tn
            meas.append(dict(cohorte=co,pregunta=task,modelo=names[i],n=n,positivos=pos,actua=acts,tp=tp,tn=tn,acierto=100*ok/n if n else None,
                equilibrado=50*(tp/pos+tn/(n-pos)) if 0<pos<n else None,brier=brier/n if n else None,pmedia=pr/n if n else None))
cov=out(caps,'cobertura')
metrics=out(meas,'prediccion')
print(df.head(18)[['modelo','n','acierto','neto','vs13','vs5','peor','dd','estres','espera']].round(2).to_string(index=False))
print(cov.to_string(index=False))
print(metrics[(metrics.pregunta=='TOTAL')&(metrics.modelo.isin(['Comun','A','B','AB','ABC','ABCD','V13-A','Espera5','AB_Contexto','Contexto']))][['cohorte','modelo','n','actua','acierto','equilibrado','brier']].round(4).to_string(index=False))

