from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV18_NVDA_20261230')
old={'V19':'V18','HIST':'HIST','ANT':'ANT'}[tag]
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='11fc2a274798f19c820608ae85d064fb00d3a4d3f096f6c5f0a895b796a7c627'
assert rid['modules']==js('V19.id.json')['modules']
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v19.py':assert v==js(prev/'V18.id.json')['modules'][k]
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
assert len(rec)==len(set((d,m) for d,m,*_ in rec))==num[0] and sum(num)==flow[0][0]
first,last={'V19':(2022,2026),'ANT':(2019,2021),'HIST':(2015,2018)}[tag]
months=[i*100+j for i in range(first,last+1) for j in range(1,13) if i*4+(j-1)//3 not in {q for q,h,m in skips}]
assert all((day//10000)*4+(day//100%100-1)//3<q for q,ls in train for note in ls for n,day in note[0])
names=['Nucleo']+['+'.join('H'+str(j+1) for j in range(4) if 1<<j&i) for i in range(1,16)]+['H1externa','Fija60','G75','G90','G120']
order=[17,1,4,5,2,8,15,0,3,6,7,9,10,11,12,13,14,16,18,19,20]
modes=['Compra1','Compra6']
out([dict(trimestre=q,compra=modes[j//3],horizonte=(75,90,120)[j%3],modelo=names[stats[0]],nv=stats[1],amd=stats[2] if len(stats)>2 else None,avgo=stats[3] if len(stats)>3 else None,ultimo=max(z[1] for z in details)) for q,ls in train for j,(details,notes) in enumerate(ls) for stats in notes],'entrenamiento')
out([dict(simbolo=s,**dict(zip(['nvda','cadena','mismo_dte','atm','origen','compra'],row))) for s,row in zip(('NVDA','AMD','AVGO'),flow)],'embudo')
ops=[];pred=[];free=np.zeros((2,21))
goals=[60,75,90,120]
for dt,t,ty,dte,K,entries,prices,masks,px,mark,traces in rec:
    h=dict(id=dt*1000+t,fecha=dt,mes=dt//100,t=t,tipo={1:'call',2:'put',4:'strangle'}[ty],dte=dte,K='/'.join('%g'%v for v in K))
    f=len(K)
    assert prices[2:]==px[:2]
    for i,mode in enumerate(modes):
        e=entries[i];entry=1+5*i;flags,forecasts=traces[i]
        marked=(mark[0]-e[0])/100-2*f if e and mark else None
        eligible=marked is not None and marked>0
        for idx,proba in enumerate(forecasts,1):
            delta=None
            if px[0] and px[0][0]==60 and px[idx] and px[idx][0]==goals[idx]:
                delta=(px[idx][1]-px[0][1])/100
            pred.append({**h,'compra':mode,'horizonte':goals[idx],'ganadora59':int(eligible),'neto59':marked,'incremento_rel_predicho':proba,'ventaja_usd':delta})
        for k in order:
            target=(flags>>(k*2))&3;u=goals[target]
            assert not target or eligible
            blocked=bool(e and h['id']+entry<=free[i,k])
            op={**h,'compra':mode,'modelo':names[k],'operada':int(bool(e) and not blocked),'bloqueada':int(blocked),'ausente':int(not e),'objetivo':u,'neto59':marked,'ganadora59':int(eligible),'neto':0.,'estres':0.,'late':0,'comision':0,'spread':0}
            ops.append(op)
            if not e or blocked:continue
            a,sp=e;lag,b,l=px[target]
            assert lag>=u and t+lag<960 and a/100+f<=1000
            free[i,k]=h['id']+lag
            net=(b-a)/100-2*f;cost=(sp+l)/200
            op.update(entrada=t+entry,salida=t+lag,ask=a/100,bid=b/100,neto=net,estres=net-2*f-cost,late=int(lag>u),comision=2*f,spread=cost)
ops=out(ops,'operaciones')
out(pred,'pronostico13')
def get(mode,k):return ops[(ops.compra==mode)&(ops.modelo==names[k])].set_index('id')
summary=[];attrib=[];marginal=[];series=[]
for i,mode in enumerate(modes):
    for k in order:
        a=get(mode,k);eq=10000+np.r_[0,a.neto].cumsum()
        extended=(a.objetivo>60)&(a.operada==1)
        z=[a.operada.sum(),a.neto.sum(),a.estres.sum(),(a.neto>0).sum(),extended.sum(),max(1-eq/np.maximum.accumulate(eq)),min([0]+list(a.neto)),a.late.sum(),a.ausente.sum(),a.bloqueada.sum(),(extended&(a.neto<=0)).sum()]
        assert np.allclose(z,book[i][k],rtol=0,atol=.000006),(mode,k,z,book[i][k])
        if i==1:assert np.allclose(z,np.fromstring(rt['arm'+str(k)],sep=','),rtol=0,atol=1.e-7)
        if k==17:
            assert np.allclose(np.array(z)[[0,1,2,3,5,6,7,8]],np.array(oldbook[16+i])[[0,1,2,3,5,6,7,8]],rtol=0,atol=.000006)
        n,net,stress,w,ext,dd,bad,late,miss,blocked,lost=z
        row=dict(compra=mode,modelo=names[k],n=n,acierto=100*w/n if n else None,neto=net,peor=bad if n else None,dd=dd*100,estres=stress,ganadoras=w,ganadoras59=a.ganadora59.sum(),extendidas=ext,devueltas=lost,fallos=miss,bloqueos=blocked,retraso=late,comision=a.comision.sum(),vs13=net-oldbook[16][1],vs5=net-oldbook[17][1])
        for other in [17,0,1,4,16,18,19,20]:
            b=get(mode,other)
            d=a.neto-b.neto;ds=a.estres-b.estres
            row['vs_'+names[other]]=d.sum()
            attrib.append(dict(compra=mode,modelo=names[k],vs=names[other],neto=d.sum(),estres=ds.sum(),sin_mejor_dia=ds.sum()-ds.groupby(a.fecha).sum().max(),beneficia=(d>0).sum(),perjudica=(d<0).sum(),suma=d[d>0].sum(),resta=d[d<0].sum(),recupera=((a.neto>0)&(b.neto<=0)).sum(),sacrifica=((a.neto<=0)&(b.neto>0)).sum()))
        if k<16:
            for j in range(4):
                if k&(1<<j):
                    b=get(mode,k^(1<<j))
                    marginal.append(dict(compra=mode,factor='H'+str(j+1),con=names[k],sin=names[k^(1<<j)],cambios=((a.objetivo!=b.objetivo)&(a.operada==1)).sum(),neto=(a.neto-b.neto).sum(),estres=(a.estres-b.estres).sum()))
        summary.append(row)
    m=ops[ops.compra==mode].groupby(['mes','modelo'])[['neto','estres','operada']].sum().reindex(pd.MultiIndex.from_product([months,names],names=['mes','modelo']),fill_value=0).astype(float)
    series.append(m.reset_index().assign(compra=mode))
df=out(summary,'comparacion')
out(attrib,'atribucion');out(marginal,'marginal')
ci=[];rng=np.random.default_rng(190001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
monthly=out(pd.concat(series,ignore_index=True),'mensual')
out(monthly.assign(year=monthly.mes//100).groupby(['year','modelo','compra'])[['neto','estres','operada']].sum().reset_index(),'anual')
for key in ('neto','estres'):
    arrays=[]
    for rows in series[:2]:
        a=rows.pivot(index='mes',columns='modelo',values=key).loc[:,names].to_numpy()
        arrays.append(np.stack([a[:,:16]-a[:,[j]] for j in (17,18,19,20)],axis=2))
    both=np.stack(arrays,axis=1)
    sim=(w@both.reshape(len(months),-1)).reshape(len(w),2,16,4)
    diff=both.sum(0);width=np.quantile(abs(sim-diff).max(axis=(1,2,3)),.95)
    for r in range(2):
        for i,code in enumerate(names[:16]):
            for k,ref in enumerate(names[17:21]):
                lo,hi=np.quantile(sim[:,r,i,k],[.025,.975])
                ci.append(dict(metrica=key,compra=modes[r],modelo=code,vs=ref,diferencia=diff[r,i,k],lo=lo,hi=hi,sim_lo=diff[r,i,k]-width,sim_hi=diff[r,i,k]+width))
out(ci,'intervalos')
tally=np.array(tally);nb=np.array(nb);meas=[];caps=[]
for g,co in enumerate(('Admitidas','Resto','AMD','AVGO')):
    for i,mode in enumerate(modes):
        for j,step in enumerate(('75','90','120','Total')):
            cnt=nb[g,i,j] if j<3 else nb[g,i].sum(0)
            caps.append(dict(cohorte=co,compra=mode,pregunta=step,**dict(zip(['horario','compra_valida','ganadora59','etiqueta','comun_nvda'],cnt))))
            if g>=2:continue
            mat=tally[g,i,j] if j<3 else tally[g,i].sum(0)
            for k,(n,pos,acts,tp,se,ae) in enumerate(mat):
                tn=n-pos-acts+tp
                assert n<=cnt[-1] and tn>=0
                meas.append(dict(cohorte=co,compra=mode,pregunta=step,modelo=names[k],n=n,positivos=pos,actua=acts,tp=tp,tn=tn,acierto=100*(tp+tn)/n if n else None,equilibrado=50*(tp/pos+tn/(n-pos)) if 0<pos<n else None,mse=se/n if n else None,mae=ae/n if n else None))
metrics=out(meas,'prediccion');out(caps,'cobertura')
print('Matched',tag,num,'QC',rid['projectId'],rid['backtestId'],'AMD, AVGO',flow[1][-1],flow[2][-1])
print(df[df.modelo.isin(['Fija60','H1','H3','H1+H3','H2','H4','H1+H2+H3+H4','G75','G90','G120'])][['compra','modelo','n','acierto','neto','peor','dd','estres','extendidas','devueltas']].round(2).to_string(index=False))
print('Max blocked, late',df.bloqueos.max(),df.retraso.max())

