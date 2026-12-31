from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
assert tag in ['V13','ANT']
main=tag=='V13'
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV12_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='bc1513da50d7bea5f46a2498bbe30c30f5010b6a2cc50060d15d524c97fc04cc'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v13.py':assert v==js(prev/'V12.id.json')['modules'][k]
rt=qc['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d
def prior(k):return pd.read_csv(prev/'resultado'/(k+'.csv'))
records,book,train,counts,control12,tr12,c12,tr10,c10,control10=js(tag+'.datos')
if main:
    assert sha(prev/'V12.datos')==read(prev/'V12.sha256')
    old,baseline,*other=js(prev/'V12.datos')
    assert old and len(records)==len(old)==103
    assert baseline==control12 and other==[tr12,c12,tr10,c10,control10]
    assert rt['predMS']==js(prev/'V12.qc.json')['runtimeStatistics']['predMS'] and int(rt['nObs'])==3730
else:
    assert js('V13.id.json')['modules']==rid['modules']
gap=c10['origin']-int(rt['nObs'])
assert gap>=0 and (not main or gap==0)
if gap:print('ALERTA: subyacente sin etiqueta completa',gap)
assert counts['entered']==c12['priced']-c12['no_entry'] and counts['punctual']==c10['labels']
first,last=(2022,2026) if main else (2019,2021)
months=np.array([i*100+j for i in range(first,last+1) for j in range(1,13)])
assert len(train)==len(months)//3
assert all((day//10000)*4+(day//100%100-1)//3<q and nb<=n for q,n,day,nb,*_ in train)
out([dict(**counts,origen=c10['origin'],etiquetas_NVDA=int(rt['nObs']),sin_etiqueta_NVDA=gap,precio=c12['priced'],sin_compra=c12['no_entry'])],'embudo')
out(pd.DataFrame(train,columns=['trimestre','ejemplos','ultima_fecha','nB','eventosC','callD','callS','putD','putS','strangleD','strangleS']),'entrenamiento')
suffix=[''.join(c for j,c in enumerate('ABCD') if k&(1<<j)) for k in range(16)]
names=['V5-B']+['F-'+s for s in suffix[1:]]+['V10-C']+['T-'+s for s in suffix[1:]]
market='retNVDA retSPY retQQQ retSMH rv15 volumen5_15'.split()
xdkeys='put strangle prima IV minutos retroceso ineficiencia razonVol noticias1 noticias24 resultados sector relativo persistencia presion aceleracion extrinseco vega friccion deterioro'.split()+market
xskeys='pnl15 pnl30 pnl45 pnl59 spread59'.split()+market
rows=[];grids=[];feat=[]
for i,r in enumerate(records):
    day,m,kind,dte,K,enter,veto,close,decision,shadow,ne,ns,xd,xs=r
    if main:
        o=old[i]
        assert r[:7]==o[:7] and close==o[-1][1] and decision[1][0]==(None if o[10] is None else int(o[9][15]==0))
    bits,vs,pb,pc,rc,nd,rd=decision
    nS,rS=shadow
    assert first<=day//10000<=last and m in (615,735,855)
    fee=2 if kind==4 else 1
    a,h=enter;lag,bid,sp=close
    z=(bid-a)/100-2*fee;spread=(sp+h)/200
    assert lag>=60 and m+lag<960 and 0<a/100+fee<=1000 and bid>0
    if lag==60:assert ne[0]==ns[0]==round(z*100)
    assert (vs[1] is None)==(pb is None)
    if pb is not None and abs(pb-.5)>1e-5:assert vs[1]==int(pb<.5)
    if pc is not None and rc is not None and abs(pc-rc)>1e-5:assert vs[2]==int(pc<=rc)
    assert vs[3]==(None if nd is None else int(nd<15))
    coverage=sum(1<<j for j,b in enumerate(vs) if b is not None)
    reject=sum(1<<j for j,b in enumerate(vs) if b)
    for j in range(16):
        core=j&11
        skip=(coverage&j)==j and (not core or 2*(core&reject).bit_count()>core.bit_count()) and (not (j&4) or vs[2])
        if not j:skip=False
        assert bool(bits&(1<<j))==bool(not skip)
    row=dict(id=day*1000+m,fecha=day,minuto=m,mes=day//100,tipo={1:'call',2:'put',4:'strangle'}[kind],dte=dte,K='/'.join(map(str,K)),T=int(not veto&4),ask=a/100,bid=bid/100,desembolso=a/100+fee,comision=2*fee,salida=lag,neto=z,estres=z-spread-2*fee,bruto=z+spread+2*fee,spread=spread,acepta=bits,cobertura=coverage,veto=reject,B=pb,pC=pc,refC=rc,yC=int(z>a/100+fee),pD=nd/30 if nd is not None else None,refD=rd,pS=nS/30 if nS is not None else None,refS=rS)
    for lab,path,vec,cols in [('D',ne,xd,xdkeys),('S',ns,xs,xskeys)]:
        assert len(path)==16
        hrow=dict(id=row['id'],tipo=row['tipo'],T=row['T'],instante=lab)
        if vec is not None:
            assert len(vec)==len(cols)
            feat.append(dict(**hrow,**dict(zip(cols,vec))))
        grids.append(dict(**hrow,**{'m'+str(t):(v/100 if v is not None else None) for t,v in enumerate(path)}))
        row['y'+lab]=np.nan
        if None not in path:
            x=np.array(path)/100;res=x[0];ref=x[1:]
            row['y'+lab]=int(res>np.median(ref) and (res>0 or lab=='S'))
            row[lab+'top']=int(sum(x>res)<=3)
            row[lab+'max']=int(x.max()==res)
            row[lab+'delta_media']=res-ref.mean()
            row[lab+'delta_mediana']=res-np.median(ref)
            row[lab+'distancia']=x.max()-res
            row[lab+'argmax']=int(np.argmax(x))
            row[lab+'rango']=1+int(sum(x>res))
    rows.append(row)
tape=out(rows,'cinta').set_index('id')
out(grids,'rejillas');features=out(feat,'variables')
assert tape.index.is_unique and tape.index.is_monotonic_increasing
assert (tape.groupby('fecha').minuto.diff().fillna(999)>tape.salida.shift(1).fillna(0)).all()
daily=np.unique(tape.fecha)
arms=[tape[((tape.acepta&(1<<(j%16)))!=0)&((j<16)|(tape['T']==1))].copy() for j in range(32)]
assert len(arms[0]) and len(arms[16])
recon=[]
if main:
    o=prior('operaciones')
    for j,k in [(0,'V5-B'),(16,'V10-C')]:
        u=arms[j];v=o[o.modelo==k].set_index('id')
        assert u.index.equals(v.index) and (u.tipo==v.tipo).all() and (u.K==v.K).all() and (u.dte==v.dte).all()
        cols=['neto','estres','desembolso','comision','bruto','spread','salida']
        assert np.allclose(u[cols],v[cols])
        recon.append((u[cols]-v[cols]).assign(modelo=names[j]).reset_index())
    out(pd.concat(recon),'conciliacion')
def summarize():
    M=[];D=[];rows=[]
    for j,(u,k) in enumerate(zip(arms,names)):
        r=u.assign(ops=1)
        mon=r.groupby('mes')[['ops','neto','estres']].sum().reindex(months,fill_value=0).to_numpy()
        day=r.groupby('fecha')[['neto','estres']].sum().reindex(daily,fill_value=0).to_numpy()
        n=len(u);total=u.neto.sum();stress=u.estres.sum()
        eq=np.r_[10000,10000+u.neto.cumsum().values]
        assert all(eq[:-1]>=u.desembolso)
        dd=100*(1-eq/np.maximum.accumulate(eq)).max()
        M.append(mon);D.append(day)
        late=(u.salida>60).sum()
        a=[n,total,stress,(u.neto>0).sum(),u.desembolso.sum(),dd/100,min(u.neto.min(),0) if n else 0,late]
        assert np.allclose(a,book[j],atol=1e-5),(j,a,book[j])
        if 'arm'+str(j) in rt:assert np.allclose(a,list(map(float,rt['arm'+str(j)].split(','))),atol=1e-5)
        if j in [0,16]:assert np.allclose(a,control12[19 if j==0 else 40],atol=1e-5)
        rows.append(dict(modelo=k,ops=n,neto=total,vsV5=total-arms[0].neto.sum(),vsV10=total-arms[16].neto.sum(),peor=u.neto.min() if n else 0,DD=dd,estres=stress,win=(u.neto>0).mean()*100,media=u.neto.mean(),sinDia=total-day[:,0].max(),sinTres=total-np.sort(day[:,0])[-3:].sum(),bruto=u.bruto.sum(),spread=u.spread.sum(),comision=u.comision.sum(),minimo=eq.min(),retrasos=late,ganadoras=(u.neto>0).sum(),dobles=u.yC.sum()))
    return pd.DataFrame(rows),np.stack(M,axis=1),np.stack(D,axis=1)
results,P,Y=summarize()
out(results,'comparacion')
out([dict(year=y,modelo=names[j],ops=int(n),neto=z,estres=e) for y in range(first,last+1) for j,(n,z,e) in enumerate(P[months//100==y].sum(0))],'anual')
out([dict(mes=m,modelo=names[j],ops=int(n),neto=z,estres=e) for m,u in zip(months,P) for j,(n,z,e) in enumerate(u)],'mensual')
tr=out(pd.concat([u.assign(modelo=k).reset_index() for k,u in zip(names,arms)]),'operaciones')
out(tr.assign(ops=1).groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
print(results[['modelo','ops','neto','peor','DD','estres','win','sinDia','dobles']].round(3).to_string(index=False))
terms=[];diffs=[];ratios=[]
def contrast(k,p,y):
    for j,z in enumerate(['neto','estres']):
        q=p[:,j];v=y[:,j]
        assert np.isclose(q.sum(),v.sum())
        terms.append((k,z,q,None))
        diffs.append(dict(contraste=k,metrica=z,sinDia=q.sum()-v.max(),sinTres=q.sum()-np.sort(v)[-3:].sum(),meses_gana=(q>0).sum(),meses_pierde=(q<0).sum()))

computed=set()
def compare(j,k):
    if j==k or (j,k) in computed:return
    computed.add((j,k))
    contrast(names[j]+' vs '+names[k],P[:,j,1:]-P[:,k,1:],Y[:,j]-Y[:,k])
def paired(name,metric,z,u):
    e=z.groupby(u.mes).sum().reindex(months,fill_value=0).to_numpy()
    den=u.groupby('mes').size().reindex(months,fill_value=0).to_numpy()
    if np.count_nonzero(den)>=15:terms.append((name,metric,e,den))
def ratio(a,b):return a/b if b else np.nan
def mean(x):return x.mean() if len(x) else np.nan


attrib=[];diag=[];parts=[];stages=[];profiles=[];rescue=[]
for j in range(32):
    contrast(names[j]+' vs Cash',P[:,j,1:],Y[:,j])
    for k in [0,16]:compare(j,k)
for start in (0,16):
    b=names[start];u=arms[start]
    for j in range(start,start+16):
        x=arms[j];i=j%16
        live=(u.cobertura&i)==i
        miss=u.loc[~u.index.isin(x.index)]
        assert (live.loc[miss.index]).all()
        loss=-miss.neto.clip(upper=0).sum();sac=miss.neto.clip(lower=0).sum()
        delta=x.neto.sum()-u.neto.sum()
        assert np.isclose(delta,loss-sac)
        attrib.append(dict(modelo=names[j],base=b,cubiertas=live.sum(),descarta=len(miss),ganadoras_excluidas=(miss.neto>0).sum(),perdedoras_excluidas=(miss.neto<0).sum(),
            evita=loss,sacrifica=sac,delta=delta,delta_x2=x.estres.sum()-u.estres.sum(),excluye_dobles=miss.yC.sum(),precision_veto=100*mean(miss.neto<0)))
        for label,sl in [('Con cobertura',live),('Sin cobertura',~live),('Cuatro disponibles',u.cobertura==15),('Sin los cuatro',u.cobertura!=15)]:
            active=x.loc[x.index.intersection(u[sl].index)]
            stages.append(dict(modelo=names[j],fase=label,n=sl.sum(),ops=len(active),neto=active.neto.sum(),delta=active.neto.sum()-u.neto[sl].sum(),estres=active.estres.sum(),peor=active.neto.min()))
    for h,c in enumerate('ABCD'):
        bit=1<<h;ix=start+np.array([j for j in range(16) if not j&bit])
        for j in ix:compare(j+bit,j)
        contrast(b+' efecto '+c,(P[:,ix+bit,1:]-P[:,ix,1:]).mean(1),(Y[:,ix+bit]-Y[:,ix]).mean(1))
    for label in ['C','D','S']:
        p='p'+label;y='y'+label;f='ref'+label
        avail=u[p].notna()&u[f].notna()
        z=u[avail&u[y].notna()]
        actual=z[y]==1
        target=(z.veto&4)==0 if label=='C' else (z[p]>=.5 if label=='D' else z[p]>.5)
        bs=(z[p]-z[y])**2;bs0=(z[f]-z[y])**2
        paired(b+' '+label,'Brier',bs-bs0,z)
        diag.append(dict(base=b,factor=label,n=len(u),pronosticos=avail.sum(),etiquetas=u[y].notna().sum(),pares=len(z),alertas=target.sum(),aciertos=actual[target].sum(),positivos=actual.sum(),
                         frecuencia=100*mean(actual),precision=100*mean(actual[target]),sensibilidad=100*ratio(actual[target].sum(),actual.sum()),tasa=100*mean(actual==target),
                         brier=bs.mean(),referencia=bs0.mean(),delta=(bs-bs0).mean()))
        if label=='C':continue
        for reason,mask in [('Cubiertas',np.ones(len(z),bool)),('Recomienda',target),('No recomienda',~target)]:
            g=z.loc[mask]
            parts.append(dict(base=b,factor=label,grupo=reason,n=len(g),positivo=g[y].sum(),efectividad=100*g[y].mean(),
                              maximo=g[label+'max'].sum(),top4=g[label+'top'].sum(),pct_top4=100*g[label+'top'].mean(),rango=g[label+'rango'].mean(),
                              versus_media=g[label+'delta_media'].mean(),versus_mediana=g[label+'delta_mediana'].mean(),hasta_max=g[label+'distancia'].mean()))
    for why,mask in [('Rescate probabilistico',(u.cobertura&4)!=0),('Falta C',(u.cobertura&4)==0)]:
        z=u[(~u.index.isin(arms[start+11].index))&u.index.isin(arms[start+15].index)&mask]
        rescue.append(dict(base=b,causa=why,n=len(z),neto=z.neto.sum(),ganadoras=(z.neto>0).sum(),dobles=z.yC.sum()))
    for lab,cols in [('D',xdkeys),('S',xskeys)]:
        z=features[features.instante==lab].set_index('id')
        z=z.loc[z.index.intersection(u.index)]
        for key,flag in [('todas',u['y'+lab].notna()),('favorables',u['y'+lab]==1),('resto',u['y'+lab]==0),('mejores4',u[lab+'top']==1)]:
            g=z.loc[z.index.intersection(u[flag].index)]
            for col in cols:
                a=g[col]
                profiles.append(dict(base=b,instante=lab,grupo=key,variable=col,n=a.count(),p25=a.quantile(.25),mediana=a.median(),p75=a.quantile(.75),media=a.mean(),desv=a.std()))
attr=out(attrib,'atribucion')
sub=out(parts,'momentos')
stages=out(stages,'etapas')
pred=out(diag,'prediccion')
out(profiles,'distribuciones');out(rescue,'rescates')
dfdiff=out(diffs,'diferencias')
w=np.random.default_rng(301233 if main else 301234).multinomial(len(months),[1/len(months)]*len(months),50000).astype(float)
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
assert not iv.duplicated(['contraste','metrica']).any()
print('OK',len(iv),crit)

intervals=iv.merge(dfdiff,on=['contraste','metrica'],how='left')
checks=[]
for idx in range(32):
    if idx%16==0:continue
    row=results.iloc[idx]
    for base in [0,16]:
        b=results.iloc[base];k=row.modelo+' vs '+b.modelo
        r=intervals[(intervals.contraste==k)&(intervals.metrica=='estres')].iloc[0]
        passes=r.inf95>0 and r.sinDia>0 and row.DD<=b.DD+1e-8 and row.peor>=b.peor
        checks.append(dict(modelo=row.modelo,base=b.modelo,delta_x2=r.cambio,inferior=r.inf95,sinDia=r.sinDia,delta_DD=row.DD-b.DD,delta_peor=row.peor-b.peor,cumple=passes))
gate=out(checks,'puerta')
print('Gate',gate.groupby('modelo').cumple.all().loc[lambda x:x].index.tolist())
