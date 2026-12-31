from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
assert tag in ['V14','ANT']
main=tag=='V14'
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV13_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='b3d7b3980c9106f8106ca50aef10c883d3624e2d64726b13b07a32cfbd521a35'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v14.py':assert v==js(prev/'V13.id.json')['modules'][k]
rt=qc['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d

rec,book,train,*old=js(tag+'.datos')
p='V13' if main else 'ANT'
assert sha(prev/(p+'.datos'))==read(prev/(p+'.sha256'))
olddata=js(prev/(p+'.datos'))
assert old==olddata[4:]
assert rt['predMS']==js(prev/(p+'.qc.json'))['runtimeStatistics']['predMS']
ref0=pd.read_csv(prev/'resultado'/p/'operaciones.csv')
ref=ref0[ref0.modelo=='T-A'].set_index('id')
c12=old[2];c10=old[4]
first,last=(2022,2026) if main else (2019,2021)
months=np.array([i*100+j for i in range(first,last+1) for j in range(1,13)])
assert len(train)==len(months)//3 and len(rec)==len(set((d,m) for d,m,*_ in rec))
assert all((day//10000)*4+(day//100%100-1)//3<q and nb<=n for q,day,n,nb,*_ in train)
out(pd.DataFrame(train,columns=['trimestre','ultimo','ventanas','ventanasD','minutos','minutosD']),'entrenamiento')
names=['V13-A']+[''.join(c for j,c in enumerate('ABCD') if 1<<j&i) for i in range(1,16)]
arms=names+['Ridge_t','Espera15','A_fija','ABC_fija','Base75','ABC75','Cash']
total=[];entries=[];late=[]
def keyval(k):return '/'.join('%g'%v for v in k)
for dt,t,ty,dte,K,ch,v13,info in rec:
    assert len(ch)==8 and ch[0]==0 and all(-1<=j<=15 for j in ch)
    assert all(ch[i]<=0 for i in [2,4,6])
    dia=dt*1000+t;f=len(K)
    quotes={z[0]:z for z in info}
    _,e0,p0,_,_,b0,_,_,_,_=quotes[0]
    if e0 and p0 and v13 is not None:
        entries.append(dict(id=dia,fecha=dt,mes=dt//100,neto=(b0[1]-e0[0])/100-2*f,
                 V13=v13/100,Ridge=p0[0]/100,B=p0[1]/100,C=p0[2]/100,BC=p0[3]/100))
    for k,arm in enumerate(arms):
        j=ch[k%8] if k<16 else dict(Ridge_t=int(not p0 or p0[4]&1!=0)-1,Espera15=15 if quotes[15][8] else -1,A_fija=ch[1],ABC_fija=ch[7],Base75=0,ABC75=ch[7],Cash=-1)[arm]
        op=dict(modelo=arm,id=dia,fecha=dt,mes=dt//100,t=t,tipo={1:'call',2:'put',4:'strangle'}[ty],K=keyval(K),dte=dte,j=j,
                estado='veto' if j<0 else 'sin_fill',neto=0.,estres=0.,operada=0,retraso=0,extiende=0,desembolso=0.,bruto=0.,spread=0.,comision=0.)
        total.append(op)
        if j<0:continue
        z,e,pred,dv,extend,b60,b75,ok,liq,dx=quotes[j]
        if not e:continue
        if j and arm!='Espera15':assert pred and ok
        a,h,n=e;assert n==f and a/100+f<=1000
        prolonga=(8<=k<16 and extend) or arm in ['Base75','ABC75']
        fija=arm in ['A_fija','ABC_fija']
        due=60 if fija else j+(75 if prolonga else 60)
        v=b0 if fija else b75 if prolonga else b60
        if k in (0,7):
            late.append(dict(id=dia,fecha=dt,mes=dt//100,origen=arm,datos=dx,cobertura=int(dv is not None),
                pred=None if dv is None else dv/100,extiende=extend,real=None if b75 is None else (b75[1]-b60[1])/100))
        if v is None:
            assert k>=16
            op.update(estado='sin_valor',neto=np.nan,estres=np.nan)
            continue
        lag,b,sp=v
        assert lag>=due and t+lag<960
        cost=(h+sp)/200
        net=(b-a)/100-2*n
        op.update(estado='operada',operada=1,ask=a/100,bid=b/100,desembolso=a/100+n,entrada=t+j+1,salida=t+lag,
            retraso=int(lag>due),extiende=int(prolonga),neto=net,bruto=net+2*n+cost,spread=cost,comision=2*n,estres=net-2*n-cost)
ops=out(total,'operaciones')
pred=out(entries,'prevision')
dlate=out(late,'extension')
base=ops[ops.modelo=='V13-A'].set_index('id')
test=base[base.operada==1]
assert list(test.index)==list(ref.index)
for c in ['ask','bid','neto','estres','dte','desembolso']:
    assert np.allclose(test[c],ref[c]),c
assert (test.tipo==ref.tipo).all() and all(np.allclose([float(u) for u in str(x).split('/')],[float(u) for u in str(y).split('/')]) for x,y in zip(test.K,ref.K))
assert np.allclose(test.salida-test.t,ref.salida)
assert not ops.neto.isna().any()
print(tag,len(rec),len(test),len(pred),len(train),'control OK')
out([dict(origen=c10['origin'],etiquetas=int(rt['nObs']),precio=c12['priced'],sin_compra=c12['no_entry'],elegible=len(rec),referencia=len(test),comparables=len(pred))],'embudo')
def stats(g,k):
    a=g.neto.to_numpy();b=g.estres.to_numpy()
    n=int(g.operada.sum());nw=int((a>0).sum())
    eq=10000+np.r_[0,a].cumsum()
    dd=(1-eq/np.maximum.accumulate(eq)).max()
    if k<16:
        assert np.allclose([n,sum(a),sum(b),nw,g.desembolso.sum(),dd,min(a),g.retraso.sum()],book[k],rtol=0,atol=.000006),(k,book[k])
        assert np.allclose(np.fromstring(rt['arm'+str(k)],sep=','),book[k],rtol=0,atol=6e-6)
    g=g.set_index('id')
    d=g.neto-base.neto
    day=d.groupby(g.fecha).sum()
    diff=g.estres-base.estres
    sd=diff.groupby(g.fecha).sum()
    return dict(modelo=arms[k],n=n,ganadoras=nw,acierto=100*nw/n if n else None,neto=sum(a),vs13=d.sum(),peor=min(a) if n else None,dd=dd*100,estres=sum(b),deltaX2=diff.sum(),
        mejor=max(a) if n else None,sin_mejor_dia=d.sum()-day.max(),estres_sin_mejor=diff.sum()-sd.max(),espera=((g.operada>0)&(g.j>0)).sum(),extendidas=g.extiende.sum(),
        excluidas_gan=((base.neto>0)&(g.operada==0)).sum(),excluidas_per=((base.neto<0)&(g.operada==0)).sum(),salvadas=((base.neto<0)&(g.neto>0)).sum(),invertidas=((base.neto>0)&(g.neto<0)).sum(),
        fallos=(g.estado=='sin_fill').sum(),retraso=g.retraso.sum(),bruto=g.bruto.sum(),spread=g.spread.sum(),fees=g.comision.sum())
df=pd.DataFrame([stats(ops[ops.modelo==a],k) for k,a in enumerate(arms)])
m=ops.groupby(['mes','modelo'])[['neto','estres','operada']].sum().reindex(pd.MultiIndex.from_product([months,arms],names=['mes','modelo']),fill_value=0)
out(m.reset_index(),'mensual')
out(m.groupby([m.index.get_level_values(0)//100,'modelo']).sum().reset_index(),'anual')
rng=np.random.default_rng(140001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
for key in ('neto','estres'):
    z=m[key].unstack().loc[:,arms].to_numpy()
    delta=z-z[:,[0]];diff=delta.sum(axis=0)
    sim=w@delta
    width=np.quantile(abs(sim[:,1:16]-diff[1:16]).max(axis=1),.95)
    df[key+'_lo'],df[key+'_hi']=np.quantile(sim,[.025,.975],axis=0)
    df[key+'_aj_lo']=np.where(df.index.isin(range(1,16)),diff-width,np.nan)
    df[key+'_aj_hi']=np.where(df.index.isin(range(1,16)),diff+width,np.nan)
out(df,'comparacion')
def metrics(x,y,name):
    x=np.array(x,dtype=float);y=np.array(y,dtype=float)
    good=x[y>0];bad=x[y<=0]
    sc=good[:,None]-bad
    return dict(modelo=name,n=len(y),positivos=int((x>0).sum()),real=int((y>0).sum()),
        signo=np.mean((x>0)==(y>0))*100 if len(y) else None,mae=np.mean(abs(x-y)) if len(y) else None,
        auc=np.mean((sc>0)+.5*(sc==0)) if sc.size else None,media=x.mean() if len(x) else None)
met=[]
for name in ['V13','Ridge','B','C','BC']:
    h=metrics(pred[name],pred.neto,name)
    l=abs(pred[name]-pred.neto)-abs(pred.V13-pred.neto)
    u=w@l.groupby(pred.mes).sum().reindex(months,fill_value=0).to_numpy()
    v=w@pred.groupby('mes').size().reindex(months,fill_value=0).to_numpy()
    h['mae_lo'],h['mae_hi']=np.quantile(u[v>0]/v[v>0],[.025,.975])
    met.append(h)
for name in ['V13-A','ABC']:
    h=dlate[dlate.origen==name].dropna()
    met.append(metrics(h.pred,h.real,'D_'+name))
met=out(met,'prediccion')
print(df[['modelo','n','ganadoras','neto','peor','dd','estres','espera','extendidas','fallos']].round(3).to_string(index=False))
print(met.round(3).to_string(index=False))

