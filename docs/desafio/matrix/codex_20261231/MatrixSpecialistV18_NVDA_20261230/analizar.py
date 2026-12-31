from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV17_NVDA_20261230')
old={'V18':'V17','HIST':'HIST','ANT':'ANT'}[tag]
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='ca46fa72af7aceda1c10bd9e0a96e1b8572b82d6a16ec616d7a869520bb49c1e'
assert rid['modules']==js('V18.id.json')['modules']
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v18.py':assert v==js(prev/'V17.id.json')['modules'][k]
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
rec,book,oldbook,num,tally,nb,train,flow,counts=data
assert oldbook==prior[2] and num==prior[3] and counts==prior[-1]
assert [row[:8] for row in rec]==[row[:8] for row in prior[0]]
assert len(rec)==len(set((d,m) for d,m,*_ in rec))==num[0] and sum(num)==flow[0]
first,last={'V18':(2022,2026),'ANT':(2019,2021),'HIST':(2015,2018)}[tag]
months=[i*100+j for i in range(first,last+1) for j in range(1,13) if i*4+(j-1)//3 not in {q for q,h,m in skips}]
assert all((day//10000)*4+(day//100%100-1)//3<q for q,ls in train for note in ls for n,day in note[:2])
names=['Nucleo']+['+'.join('H'+str(j+1) for j in range(4) if 1<<j&i) for i in range(1,16)]+['Directa12']
order=[1,2,3,0,4,8,5,6,7,9,10,11,12,13,14,15,16]
modes=['Compra1','Compra6','Compra16']
out([dict(trimestre=q,decision=k,modelo=names[mask],validos_nv=n,positivos_nv=w,negativos_nv=l,validos_amd=an,positivos_amd=aw,negativos_amd=al,transferencia=int(min(n,an)>=100 and min(w,l,aw,al)>=20),ultimo_nv=note[0][1],ultimo_amd=note[1][1]) for q,ls in train for k,note in zip((29,44),ls) for mask,n,w,l,an,aw,al in note[2]],'entrenamiento')
out([{**counts,'etiquetas':rt['nObs'],'admitidas':num[0],'resto':num[1],**dict(zip(['candidatas','cadena_amd','mismos_minutos','atm','origen_amd','compra_amd'],flow))}],'embudo')
controls=['V13-A','Espera5','V16','Compra16_60']
ops=[];pred=[]
for dt,t,ty,dte,K,entries,prices,masks,flags,probs in rec:
    h=dict(id=dt*1000+t,fecha=dt,mes=dt//100,t=t,tipo={1:'call',2:'put',4:'strangle'}[ty],dte=dte,K='/'.join('%g'%v for v in K))
    f=len(K);w,x,y,z=[(k>>15)&1 for k in masks]
    h.update(alerta16=29 if x else 44 if y else None)
    for j,mask,values in zip((29,44),flags,probs):
        delta=None
        if any(entries) and prices[(j-29)//15][0]==j+1 and prices[2][0]==60:
            delta=(prices[(j-29)//15][1]-prices[2][1])/100
        for i,v in zip((0,1,2,3,4,8,15,16),values):
            cut=0 if i&2 or i==16 else .5
            vote=int(bool(mask&(1<<i)))
            if v!=cut:assert vote==(v is not None and v>cut)
            pred.append({**h,'j':j,'modelo':names[i],'pred':v,'metrica':'diferencial' if cut==0 else 'probabilidad','voto':vote,'ventaja_usd':delta})
    for mode in range(3):
        for i in order+(list(range(17,21)) if not mode else []):
            if i<17:
                wait=(0,1,w)[mode];u=30 if flags[0]&(1<<i) else 45 if flags[1]&(1<<i) else 60
                code=names[i];variant=modes[mode]
            else:
                wait=(0,1,w,w)[i-17];u=(30 if x else 45 if y else 75 if z else 60) if i==19 else 60
                code=controls[i-17];variant='Control'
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
        if i==1:assert np.allclose(z,np.fromstring(rt['arm'+str(k)],sep=','),rtol=0,atol=1.e-7)
for code,i in zip(controls,[16,17,15]):
    assert np.allclose(np.delete(pnl(get(code)),4),np.delete(oldbook[i],[4,9]),rtol=0,atol=.000006)
summary=[];attrib=[]
for mode in ['Control']+modes:
    hold={'Control':'Compra16_60','Compra16':'Compra16_60','Compra1':'V13-A','Compra6':'Espera5'}[mode]
    for code in (controls if mode=='Control' else [names[i] for i in order]):
        a=get(code,mode);n,z,stress,w,sold,dd,bad,late,miss=pnl(a)
        row=dict(compra=mode,modelo=code,n=n,acierto=100*w/n if n else None,neto=z,peor=bad if n else None,dd=dd*100,estres=stress,ganadoras=w,ventas=sold,fallos=miss,retraso=late,comision=a.comision.sum())
        for other in controls+['Nucleo','H2']:
            b=get(other,mode if mode in modes else 'Compra16')
            d=a.neto-b.neto;ds=a.estres-b.estres
            row['vs_'+other]=d.sum()
            attrib.append(dict(compra=mode,modelo=code,vs=other,neto=d.sum(),estres=ds.sum(),sin_mejor_dia=ds.sum()-ds.groupby(a.fecha).sum().max(),beneficia=(d>0).sum(),perjudica=(d<0).sum(),suma=d[d>0].sum(),resta=d[d<0].sum(),recupera=((a.neto>0)&(b.neto<=0)).sum(),sacrifica=((a.neto<=0)&(b.neto>0)).sum(),dd_delta=100*(dd-pnl(b)[5]),peor_delta=bad-pnl(b)[6]))
        summary.append(row)
df=out(summary,'comparacion')
out(attrib,'atribucion')
series=[];ci=[]
rng=np.random.default_rng(180001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
for mode,ref in zip(modes,('V13-A','Espera5','Compra16_60')):
    m=ops[ops.compra.isin([mode,'Control'])].groupby(['mes','modelo'])[['neto','estres','operada']].sum().reindex(pd.MultiIndex.from_product([months,names+controls],names=['mes','modelo']),fill_value=0).astype(float)
    series.append(m.reset_index().assign(compra=mode))
monthly=out(pd.concat(series,ignore_index=True),'mensual')
out(monthly.assign(year=monthly.mes//100).groupby(['year','modelo','compra'])[['neto','estres','operada']].sum().reset_index(),'anual')
for key in ('neto','estres'):
    arrays=[]
    for rows in series[:2]:
        a=rows.pivot(index='mes',columns='modelo',values=key).loc[:,names+controls].to_numpy()
        arrays.append(np.stack([a[:,:16]-a[:,[j]] for j in (17+len(arrays),0,2)],axis=2))
    both=np.stack(arrays,axis=1)
    sim=(w@both.reshape(len(months),-1)).reshape(len(w),2,16,3)
    diff=both.sum(0);width=np.quantile(abs(sim-diff).max(axis=(1,2,3)),.95)
    for r in range(2):
        for i,code in enumerate(names[:16]):
            for k,ref in enumerate((controls[r],'Nucleo','H2')):
                lo,hi=np.quantile(sim[:,r,i,k],[.025,.975])
                ci.append(dict(metrica=key,compra=modes[r],modelo=code,vs=ref,diferencia=diff[r,i,k],lo=lo,hi=hi,sim_lo=diff[r,i,k]-width,sim_hi=diff[r,i,k]+width))
out(ci,'intervalos')
meas=[];tally=np.array(tally);nb=np.array(nb)
caps=[]
for g,co in enumerate(('Admitidas','Resto','AMD')):
    for j,task in enumerate(('Venta30','Venta45','Total')):
        mat=tally[g,j] if j<2 else tally[g].sum(0)
        total,raw,path,pressure,common=nb[g,j] if j<2 else nb[g].sum(0)
        caps.append(dict(cohorte=co,pregunta=task,ventanas=total,etiquetas=raw,trayectoria=path,presion=pressure,ambas=common))
        for i,(n,pos,acts,tp,se,ae,gain,pr) in enumerate(mat):
            if g==2 and 8<=i<=16:continue
            k=i if i<=16 else i-17
            tn=n-pos-acts+tp
            assert 0<=n<=common<=raw and tn>=0
            meas.append(dict(cohorte=co,pregunta=task,modelo=names[k],origen=('cruzado' if i>=17 else 'mixto' if 8<=i<16 else 'propio'),metrica='MSE' if k&2 or k==16 else 'Brier',elegibles=raw,n=n,positivos=pos,actua=acts,tp=tp,tn=tn,acierto=100*(tp+tn)/n if n else None,equilibrado=50*(tp/pos+tn/(n-pos)) if 0<pos<n else None,error=se/n if n else None,mae=ae/n if n else None,pmedia=pr/n if n else None,suma_diagnostica=gain))
metrics=out(meas,'prediccion')
out(caps,'cobertura')
print('Matched',tag,num,'QC',rid['projectId'],rid['backtestId'],'AMD',flow)
print(df[(df.modelo.isin(controls+['Nucleo','H1','H2','H1+H2','H3','H4','H1+H2+H3+H4','Directa12']))&(df.compra!='Compra16')][['compra','modelo','n','acierto','neto','peor','dd','estres','ventas']].round(2).to_string(index=False))
print(metrics[(metrics.pregunta=='Total')&(metrics.cohorte=='Admitidas')&(metrics.origen!='cruzado')&(metrics.modelo.isin(['Nucleo','H1','H2','H1+H2','H3','H4','H1+H2+H3+H4']))][['modelo','n','actua','acierto','equilibrado','error']].round(4).to_string(index=False))

