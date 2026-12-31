from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV16_NVDA_20261230')
old={'V17':'V16','HIST':'HIST3','ANT':'ANT'}[tag]
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='30a35462f00dd4ec59d842acb0bf535217b9c0a09584ab53b60805ee5ff84378'
assert rid['modules']==js('V17.id.json')['modules']
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v17.py':assert v==js(prev/'V16.id.json')['modules'][k]
rt=qc['runtimeStatistics'];sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
assert rt['predMS']==js(prev/(old+'.qc.json'))['runtimeStatistics']['predMS']
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d
data=js(tag+'.datos');prior=js(prev/(old+'.datos'))
skips=[]
if tag=='HIST':
    skips,audit,miss,recov,blocked=data.pop()
    assert [skips,audit,miss,recov,blocked]==prior.pop()
    Path(R/'incidencias.json').write_text(json.dumps(dict(missing=miss,recovered=recov,blocked=blocked,skips=skips)),encoding='utf8')
rec,book,oldbook,num,tally,nb,train,counts=data
assert oldbook==prior[1][0] and num==prior[6] and counts==prior[-2]
assert [row[:8] for row in rec]==[row[:8] for row in prior[0]]
assert len(rec)==len(set((d,m) for d,m,*_ in rec))==num[0] and sum(num)==prior[-4]['priced']
first,last={'V17':(2022,2026),'ANT':(2019,2021),'HIST':(2015,2018)}[tag]
months=[i*100+j for i in range(first,last+1) for j in range(1,13) if i*4+(j-1)//3 not in {q for q,h,m in skips}]
assert all((day//10000)*4+(day//100%100-1)//3<q for q,ls in train for n,day,notes in ls)
names=['Comun']+[''.join(c for j,c in enumerate('ABCD') if 1<<j&i) for i in range(1,16)]
order=[2,4,6,1,8,0,3,5,7,9,10,11,12,13,14,15]
modes=['Compra16','Compra1','Compra6']
out([dict(trimestre=q,decision=k,n=n,ultimo=day,modelo=names[mask],validos=ng,positivos=w,dinamica=dyn) for q,ls in train for k,(n,day,notes) in zip((29,44),ls) for mask,ng,w,dyn in notes],'entrenamiento')
out([{**counts,'etiquetas':rt['nObs'],'admitidas':num[0],'resto':num[1]}],'embudo')
controls=['V13-A','Espera5','V16','Compra16_60']
ops=[];pred=[]
for dt,t,ty,dte,K,entries,prices,masks,alert,bits,probs in rec:
    h=dict(id=dt*1000+t,fecha=dt,mes=dt//100,t=t,tipo={1:'call',2:'put',4:'strangle'}[ty],dte=dte,K='/'.join('%g'%v for v in K),alerta=alert)
    f=len(K);w,x,y,z=[(k>>15)&1 for k in masks]
    assert alert==(29 if x else 44 if y else None)
    for j,p in zip((29,44),probs):
        yflag=None
        if any(entries) and prices[(j-29)//15][0]==j+1 and prices[2][0]==60:
            yflag=int(prices[(j-29)//15][1]>prices[2][1])
        for i,v in enumerate(p):
            if alert==j and v!=.5:assert bool(bits&(1<<i))==(v is not None and v>.5)
            pred.append({**h,'j':j,'primera':int(alert==j),'modelo':names[i],'prob':v,'mejora':yflag})
    for mode in range(3):
        for i in order+(list(range(16,20)) if not mode else []):
            if i<16:
                wait=(w,0,1)[mode];u=alert+1 if bits&(1<<i) else 60
                code=names[i];variant=modes[mode]
            else:
                wait=(0,1,w,w)[i-16];u=(30 if x else 45 if y else 75 if z else 60) if i==18 else 60
                code=controls[i-16];variant='Control'
            e=entries[wait]
            op={**h,'compra':variant,'modelo':code,'operada':int(bool(e)),'espera':wait,'objetivo':u,'neto':0.,'estres':0.,'debit':0.,'late':0,'comision':0,'spread':0}
            ops.append(op)
            if not e:continue
            a,sp=e;lag,b,l=prices[(u-30)//15]
            assert lag>=u and t+lag<960 and a/100+f<=1000
            net=(b-a)/100-2*f;cost=(sp+l)/200
            op.update(entrada=t+1+wait*5,salida=t+lag,ask=a/100,bid=b/100,debit=a/100+f,neto=net,estres=net-2*f-cost,late=int(lag>u),comision=2*f,spread=cost)
ops=out(ops,'operaciones')
out(pred,'votos')
def get(code,mode='Compra16'):return ops[(ops.compra==('Control' if code in controls else mode))&(ops.modelo==code)].set_index('id')
def pnl(a):
    eq=10000+np.r_[0,a.neto].cumsum()
    return np.array([a.operada.sum(),a.neto.sum(),a.estres.sum(),(a.neto>0).sum(),((a.objetivo<60)&(a.operada==1)).sum(),max(1-eq/np.maximum.accumulate(eq)),min([0]+list(a.neto)),a.late.sum(),len(a)-a.operada.sum()])
for i,mode in enumerate(modes):
    for k,code in enumerate(names):
        z=pnl(get(code,mode))
        assert np.allclose(z,book[i][k],rtol=0,atol=.000006)
        if i==0:assert np.allclose(z,np.fromstring(rt['arm'+str(k)],sep=','),rtol=0,atol=1.e-7)
for code,i in zip(controls,[16,17,15]):
    assert np.allclose(np.delete(pnl(get(code)),4),np.delete(oldbook[i],[4,9]),rtol=0,atol=.000006)
summary=[];attrib=[]
for mode in ['Control']+modes:
    hold={'Control':'Compra16_60','Compra16':'Compra16_60','Compra1':'V13-A','Compra6':'Espera5'}[mode]
    for code in (controls if mode=='Control' else [names[i] for i in order]):
        a=get(code,mode);n,z,stress,w,sold,dd,bad,late,miss=pnl(a)
        row=dict(compra=mode,modelo=code,n=n,acierto=100*w/n if n else None,neto=z,peor=bad if n else None,dd=dd*100,estres=stress,ganadoras=w,ventas=sold,fallos=miss,retraso=late,comision=a.comision.sum())
        for other in controls+['Comun']:
            b=get(other,mode if mode in modes else 'Compra16')
            d=a.neto-b.neto;ds=a.estres-b.estres
            row['vs_'+other]=d.sum()
            attrib.append(dict(compra=mode,modelo=code,vs=other,neto=d.sum(),estres=ds.sum(),sin_mejor_dia=ds.sum()-ds.groupby(a.fecha).sum().max(),beneficia=(d>0).sum(),perjudica=(d<0).sum(),suma=d[d>0].sum(),resta=d[d<0].sum(),recupera=((a.neto>0)&(b.neto<=0)).sum(),sacrifica=((a.neto<=0)&(b.neto>0)).sum(),dd_delta=100*(dd-pnl(b)[5]),peor_delta=bad-pnl(b)[6]))
        summary.append(row)
df=out(summary,'comparacion')
out(attrib,'atribucion')
m=ops[ops.compra.isin(['Compra16','Control'])].groupby(['mes','modelo'])[['neto','estres','operada']].sum().reindex(pd.MultiIndex.from_product([months,names+controls],names=['mes','modelo']),fill_value=0).astype(float)
out(m.reset_index(),'mensual')
out(m.groupby([m.index.get_level_values(0)//100,'modelo']).sum().reset_index(),'anual')
rng=np.random.default_rng(170001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
ci=[]
for key in ('neto','estres'):
    a=m[key].unstack().loc[:,names+controls].to_numpy()
    both=np.stack([a[:,:16]-a[:,[j]] for j in (16,17,18,19,0)],axis=2)
    sim=(w@both.reshape(len(months),-1)).reshape(len(w),16,5)
    diff=both.sum(0)
    width=np.quantile(abs(sim-diff).max(axis=(1,2)),.95)
    for i,code in enumerate(names):
        for k,ref in enumerate(controls+['Comun']):
            lo,hi=np.quantile(sim[:,i,k],[.025,.975])
            ci.append(dict(metrica=key,modelo=code,vs=ref,diferencia=diff[i,k],lo=lo,hi=hi,sim_lo=diff[i,k]-width,sim_hi=diff[i,k]+width))
out(ci,'intervalos')
meas=[];tally=np.array(tally);nb=np.array(nb)
for g,co in enumerate(('Admitidas','Resto')):
    for j,task in enumerate(('Venta30','Venta45','Total')):
        for sub,s in enumerate(('Todas','Alertas')):
            mat=tally[g,j,sub] if j<2 else tally[g,:,sub].sum(0)
            raw=nb[g,j,sub] if j<2 else nb[g,:,sub].sum()
            for i,(n,pos,acts,tp,brier,pr) in enumerate(mat):
                tn=n-pos-acts+tp
                assert 0<=n<=raw and tn>=0
                meas.append(dict(cohorte=co,pregunta=task,filtro=s,modelo=names[i],elegibles=raw,n=n,positivos=pos,actua=acts,tp=tp,tn=tn,acierto=100*(tp+tn)/n if n else None,equilibrado=50*(tp/pos+tn/(n-pos)) if 0<pos<n else None,brier=brier/n if n else None,pmedia=pr/n if n else None))
metrics=out(meas,'prediccion')
print('Matched',tag,num,'QC',rid['projectId'],rid['backtestId'])
print(df.head(10)[['modelo','n','acierto','neto','peor','dd','estres','ventas']].round(2).to_string(index=False))
print(metrics[(metrics.pregunta=='Total')&(metrics.modelo.isin(['Comun','BC']))][['cohorte','filtro','modelo','elegibles','n','actua','acierto','equilibrado','brier']].round(4).to_string(index=False))
