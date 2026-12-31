from prep import *
import numpy as np,pandas as pd,sys
tag='V12'
R=Path('resultado');R.mkdir(exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV11_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='aed965f68c6399383fdc2c6560722621a15e55c6bfde275ea7dcd27e2a04ad17'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v12.py':assert v==js(prev/'V11R.id.json')['modules'][k]
rt=qc['runtimeStatistics']
assert rt['predMS']==js(prev/'V11R.qc.json')['runtimeStatistics']['predMS'] and int(rt['nObs'])==3730
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d
def prior(k):return pd.read_csv(prev/'resultado'/(k+'.csv'))

records,book,train,counts,tr_old,count_old,controls=js(tag+'.datos')
assert sha(prev/'V11R.datos')==read(prev/'V11R.sha256')
old,_,hist,emb,baseline=js(prev/'V11R.datos')
assert hist==tr_old and emb==count_old and controls==baseline
assert len(records)==len(old)==103
assert counts['priced']==counts['labels']+counts['no_entry']+counts['incomplete']==emb['priced']
assert len(train)==20 and all((day//10000)*4+(day//100%100-1)//3<q and nb<=n for q,n,nb,day in train)
out([counts],'embudo')
out(pd.DataFrame(train,columns=['trimestre','ejemplos','con_noticias','ultima_fecha']),'entrenamiento')
suffix=[''.join(c for j,c in enumerate('ABCD') if k&(1<<j)) or 'Base' for k in range(16)]+['Directo','Directo4','16','60','90']
names=[p+'-'+k for p in ['F','T'] for k in suffix]
names[19]='V5-B';names[40]='V10-C'
months=np.array([i*100+j for i in range(2022,2027) for j in range(1,13)])
times=[16,60,90]
rows=[];forecasts=[]
for r,previous in zip(records,old):
    day,m,kind,dte,K,enter,veto,ev,news,choices,score,exits=r
    assert r[:7]==previous[:7] and exits==previous[-1]
    q=(day//10000)*4+(day//100%100-1)//3
    q,n,nb,last=train[q-8088]
    assert (score is not None)==(n>=100) and last<day
    assert choices[18:]==[16,60,90] and all(exits)
    fee=2 if kind==4 else 1
    a,h=enter
    assert a/100+fee<=1000 and m in (615,735,855)
    row=dict(id=day*1000+m,fecha=day,minuto=m,mes=day//100,tipo={1:'call',2:'put',4:'strangle'}[kind],dte=dte,K='/'.join(map(str,K)),T=int(not veto&4),ask=a/100,desembolso=a/100+fee,comision=2*fee,EV=ev/100,entrenado=int(n>=100),noticias=news,usa_B=int(news and nb>=100))
    for u,(lag,bid,sp) in zip(times,exits):
        assert lag>=u and lag+m<960 and bid>0
        z=(bid-a)/100-2*fee;spread=(h+sp)/200
        for k,val in dict(salida=lag,bid=bid/100,neto=z,bruto=z+spread+2*fee,spread=spread,estres=z-spread-2*fee).items():
            row[k+str(u)]=val
    for j,s in enumerate(suffix):
        hzn=choices[j];assert hzn in [0]+times
        row['h'+str(j)]=hzn
        if j>=18:continue
        if score is None:
            assert hzn==60
            continue
        vals=score[j]
        if j<16 and j&2 and not row['usa_B']:assert vals==score[j-2]
        assert (hzn==0 and max(vals)<=0) or (hzn!=0 and vals[times.index(hzn)]==max(vals) and max(vals)>=0)
        for u,price in zip(times,vals):row['p'+str(j)+'_'+str(u)]=price/100
        forecasts.append(dict(id=row['id'],modelo=s,accion=hzn,prev16=vals[0]/100,prev60=vals[1]/100,prev90=vals[2]/100,
             real16=row['neto16'],real60=row['neto60'],real90=row['neto90']))
    rows.append(row)
tape=out(rows,'cinta').set_index('id')
out(forecasts,'pronosticos')
assert tape.index.is_unique and tape.index.is_monotonic_increasing and tape['T'].sum()==101
daily=np.unique(tape.fecha)
def make(j):
    v=tape if j<21 else tape[tape['T']==1]
    z=v[['fecha','mes','minuto','tipo','dte','K','ask','desembolso','comision','entrenado']].copy()
    t=v['h'+str(j%21)].values
    z['objetivo']=t
    for k in ['salida','bid','neto','bruto','spread','estres']:
        z[k]=np.select([t==u for u in times],[v[k+str(u)] for u in times],default=0)
    z.loc[t==0,['ask','desembolso','comision']]=0
    assert not z.isna().any().any()
    assert (z.groupby('fecha').minuto.diff().fillna(999)>z.salida.shift(1).fillna(0)).all()
    return z
arms=[make(j) for j in range(42)]
recon=[]
o=prior('operaciones')
for j,k in [(18,'F-16'),(19,'V5-B'),(20,'F-90'),(39,'T-16'),(40,'V10-C'),(41,'T-90')]:
    u=arms[j];v=o[o.modelo==k].set_index('id')
    assert u.index.equals(v.index) and (u.tipo==v.tipo).all() and (u.K==v.K).all() and (u.dte==v.dte).all()
    cols=['neto','estres','desembolso','comision','bruto','spread','salida']
    assert np.allclose(u[cols],v[cols])
    recon.append((u[cols]-v[cols]).assign(modelo=names[j]).reset_index())
out(pd.concat(recon),'conciliacion')
def summarize():
    M=[];D=[];rows=[]
    for j,(allrows,k) in enumerate(zip(arms,names)):
        u=allrows[allrows.objetivo>0]
        r=u.assign(ops=1)
        mon=r.groupby('mes')[['ops','neto','estres']].sum().reindex(months,fill_value=0).to_numpy()
        day=r.groupby('fecha')[['neto','estres']].sum().reindex(daily,fill_value=0).to_numpy()
        n=len(u);total=u.neto.sum();stress=u.estres.sum()
        eq=np.r_[10000,10000+u.neto.cumsum().values]
        assert all(eq[:-1]>=u.desembolso)
        dd=100*(1-eq/np.maximum.accumulate(eq)).max()
        M.append(mon);D.append(day)
        late=(u.salida>u.objetivo).sum()
        a=[n,total,stress,(u.neto>0).sum(),u.desembolso.sum(),dd/100,min(u.neto.min(),0),late]
        assert np.allclose(a,book[j],atol=1e-5),(j,a,book[j])
        if 'arm'+str(j) in rt:assert np.allclose(a,list(map(float,rt['arm'+str(j)].split(','))),atol=1e-5)
        rows.append(dict(modelo=k,ops=n,neto=total,vsV5=total-4886,vsV10=total-4986,peor=u.neto.min(),DD=dd,estres=stress,win=(u.neto>0).mean()*100,media=u.neto.mean(),sinDia=total-day[:,0].max(),sinTres=total-np.sort(day[:,0])[-3:].sum(),bruto=u.bruto.sum(),spread=u.spread.sum(),comision=u.comision.sum(),minimo=eq.min(),retrasos=late,antes=(u.objetivo==16).sum(),extiende=(u.objetivo==90).sum(),caja=len(allrows)-n))
    return pd.DataFrame(rows),np.stack(M,axis=1),np.stack(D,axis=1)
results,P,Y=summarize()
assert results.iloc[19].neto==4886 and results.iloc[40].neto==4986
out(results,'comparacion')
out([dict(year=y,modelo=names[j],ops=int(n),neto=z,estres=e) for y in range(2022,2027) for j,(n,z,e) in enumerate(P[months//100==y].sum(0))],'anual')
out([dict(mes=m,modelo=names[j],ops=int(n),neto=z,estres=e) for m,u in zip(months,P) for j,(n,z,e) in enumerate(u)],'mensual')
tr=out(pd.concat([u.assign(modelo=k).reset_index() for k,u in zip(names,arms)]),'decisiones')
ops=out(tr[tr.objetivo>0],'operaciones')
out(ops.assign(ops=1).groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
print(results[['modelo','ops','neto','peor','DD','estres','win','antes','extiende']].round(3).to_string(index=False))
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


attrib=[];diag=[];parts=[];stages=[]
for j in range(42):
    contrast(names[j]+' vs Cash',P[:,j,1:],Y[:,j])
    for k in [19,40,j//21*21,17+j//21*21]:compare(j,k)
for start in (0,21):
    ref=start+19;b=names[ref];pool=arms[ref];u=tape.loc[pool.index]
    x=u[u.entrenado==1]
    actual=x[['neto16','neto60','neto90']].values
    best=actual.max(axis=1)
    best4=np.maximum(best,0)
    for j in range(start,start+21):
        i=j-start;v=arms[j]
        change=v.neto-pool.neto
        e=pool.neto
        discard=v.objetivo==0
        wins=e>0;down=e<0
        attrib.append(dict(modelo=names[j],base=b,descarta=discard.sum(),ganadoras_excluidas=(discard&wins).sum(),perdedoras_excluidas=(discard&down).sum(),
            evita=-e[discard&down].sum(),sacrifica=e[discard&wins].sum(),delta_caja=change[discard].sum(),delta_plazo=change[~discard].sum(),
            rescata=((~wins)&(v.neto>0)).sum(),pierde=(wins&(v.neto<=0)&(~discard)).sum(),delta=change.sum(),delta_x2=(v.estres-pool.estres).sum()))
        for t in [0]+times:
            sel=v.objetivo==t
            parts.append(dict(modelo=names[j],minuto=t,n=sel.sum(),neto=v.neto[sel].sum(),original=e[sel].sum(),delta=change[sel].sum(),
                estres=v.estres[sel].sum(),ganadoras=(v.neto[sel]>0).sum(),peor=v.neto[sel].min()))
        for label,sl in [('Con ajuste',v.entrenado==1),('Sin ajuste',v.entrenado==0)]:
            active=sl&(~discard)
            stages.append(dict(modelo=names[j],fase=label,n=sl.sum(),ops=active.sum(),neto=v.neto[sl].sum(),delta=change[sl].sum(),estres=v.estres[sl].sum(),peor=v.neto[active].min()))
        if i>=18:continue
        errors=[];sign=[]
        for t in times:
            real=x['neto'+str(t)]
            prevx=x['p'+str(i)+'_'+str(t)]
            err=abs(prevx-real)
            errors.append(err.mean());sign.append(100*((prevx>0)==(real>0)).mean())
            for control in ([0,17] if i==15 else [0]):
                if i==control:continue
                paired(names[j]+' vs '+names[start+control],'MAE '+str(t),err-abs(x['p'+str(control)+'_'+str(t)]-real),x)
        a=v.loc[x.index]
        hit=(a.neto==best4).astype(int)
        hit0=(x.neto60==best4).astype(int)
        paired(names[j]+' vs '+names[ref],'accion pp',100*(hit-hit0),x)
        fc=x[['p'+str(i)+'_'+str(t) for t in times]].to_numpy()
        # When cash is chosen, use the rounded indicative ranking only to describe the best noncash horizon.
        ord0=np.array([1,0,2]);idx=ord0[np.argmax(fc[:,ord0],axis=1)]
        chosen=np.where(a.objetivo==0,actual[np.arange(len(x)),idx],a.neto)
        diag.append(dict(modelo=names[j],n=len(x),MAE16=errors[0],MAE60=errors[1],MAE90=errors[2],MAE=np.mean(errors),signo16=sign[0],signo60=sign[1],signo90=sign[2],
            plazo=100*(chosen==best).mean(),plazo60=100*(x.neto60==best).mean(),accion=100*hit.mean(),accion60=100*hit0.mean(),delta_pp=100*(hit-hit0).mean(),
            correctas=hit.sum(),referencia=hit0.sum(),empates_redondeo=(((fc==fc.max(axis=1)[:,None]).sum(axis=1)>1)&(a.objetivo==0)).sum()))
    for h,c in enumerate('ABCD'):
        bit=1<<h;ix=start+np.array([j for j in range(16) if not j&bit])
        for j in ix:compare(j+bit,j)
        contrast(b+' efecto '+c,(P[:,ix+bit,1:]-P[:,ix,1:]).mean(1),(Y[:,ix+bit]-Y[:,ix]).mean(1))
attr=out(attrib,'atribucion')
sub=out(parts,'horizontes')
stages=out(stages,'etapas')
pred=out(diag,'prediccion')
dfdiff=out(diffs,'diferencias')
w=np.random.default_rng(301232).multinomial(60,[1/60]*60,50000).astype(float)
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
for idx in range(42):
    if idx%21==19:continue
    row=results.iloc[idx]
    for base in [19,40]:
        b=results.iloc[base];k=row.modelo+' vs '+b.modelo
        r=intervals[(intervals.contraste==k)&(intervals.metrica=='estres')].iloc[0]
        passes=r.inf95>0 and r.sinDia>0 and row.DD<=b.DD+1e-8 and row.peor>=b.peor
        checks.append(dict(modelo=row.modelo,base=b.modelo,delta_x2=r.cambio,inferior=r.inf95,sinDia=r.sinDia,delta_DD=row.DD-b.DD,delta_peor=row.peor-b.peor,cumple=passes))
gate=out(checks,'puerta')
print('Gate',gate.groupby('modelo').cumple.all().loc[lambda x:x].index.tolist())
