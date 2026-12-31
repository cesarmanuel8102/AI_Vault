from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV8_NVDA_20261230')
id9=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==id9[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==id9['sha256'] and sha('PROTOCOLO.md')==id9['protocol']=='373dd1d23ebfa27bae6df37557e3b683f25162a4fb7c3786c6a1b9b6a0787943'
for k,v in id9['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v9.py':assert v==js(prev/'V8R.id.json')['modules'][k]
rt=qc['runtimeStatistics']
assert rt['predMS']==js(prev/'V8R.qc.json')['runtimeStatistics']['predMS'] and int(rt['nObs'])==3730
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.10g')
    return d
def prior(k):return pd.read_csv(prev/'resultado'/(k+'.csv'))
train,counts,stats,records=js(tag+'.datos')
# Early return in Ledger.decide when origin is None (k missing or no contemporaneous quotes after ATM check)
assert counts['origin']==int(rt['nObs'])
counts['sin_origen_por_diferencia']=counts['origin']-counts['priced']-sum(counts.get('reject'+str(k),0) for k in [1,2,3])
assert counts['sin_origen_por_diferencia']>=0
assert counts['union']==len(records)
assert counts['priced']==sum(counts.get(k,0) for k in ['labels','missing_bid','no_entry','late'])
assert len(train)==20 and all((day//10000)*4+(day//100%100-1)//3<q for q,n,b,day,l,m in train)
out(pd.DataFrame(train,columns=['trim','n','n_bid','ultima','no_positivas','EV_no_positivo']),'entrenamiento')
out([counts],'embudo')
names=['Crudo']+[''.join(c for j,c in enumerate('ABCD') if k&(1<<j)) for k in range(1,16)]+['B_puro','V5-B','C_media','V8']
months=np.array([i*100+j for i in range(2022,2027) for j in range(1,13)])
rows=[];failures=[]
for date,t,i,dte,kk,a,bits,reg,flags,fore,entry,close in records:
    typ={1:'call',2:'put',4:'strangle'}[i]
    idn=date*1000+t
    assert flags&1 and flags&(3<<17) and len(fore)==17
    h=dict(id=idn,fecha=date,minuto=t,mes=date//100,tipo=typ,dte=dte,K='/'.join(map(str,kk)),origen=a/100,cobertura=bits,regimen=reg,mascara=flags)
    for j,v in enumerate(fore):
        assert not v or (v>0)==bool(flags&(1<<j))
        h['ev_'+names[j]]=v/100
    if isinstance(entry,int):
        failures.append(dict(**h,motivo={-1:'puntas',-2:'presupuesto'}[entry]));continue
    lag,bid,l=close
    ask,sp=entry
    fee=2 if i==4 else 1
    assert lag>=60 and 0<ask/100+fee<=1000.0001
    net=(bid-ask)/100-2*fee;spread=(l+sp)/200
    rows.append(dict(**h,ask=ask/100,bid=bid/100,neto=net,estres=net-2*fee-spread,spread=spread,comision=2*fee,bruto=net+2*fee+spread,desembolso=ask/100+fee,salida=lag))
out(failures,'no_ejecutadas')
tape=out(rows,'cinta').set_index('id')
assert tape.index.is_monotonic_increasing and tape.index.is_unique
assert all(tape.minuto.isin([615,735,855])) and all(tape.fecha.between(20220101,20261228))
assert (tape.minuto+tape.salida<960).all()
assert (tape.groupby('fecha').minuto.diff().fillna(999)>tape.salida.shift(1).fillna(0)).all()
old=prior('operaciones');oldr=prior('comparacion').set_index('modelo')
def original(k):return old[old.modelo==k].set_index('id').sort_index()
def mask(k):return (tape.mascara & (1<<k))>0
arms=[tape[mask(j)].copy() for j in range(19)]+[original('ABCD')]
assert len(arms[17])==103 and len(arms[18])==330 and len(arms[19])==108
recon=[]
for j in [17,18]:
    u=arms[j];v=original(names[j])
    assert u.index.equals(v.index)
    assert (u.tipo==v.tipo).all() and (u.K==v.K).all() and (u.dte==v.dte).all()
    cols=['neto','estres','desembolso','spread','salida']
    assert np.allclose(u[cols],v[cols]) and abs(u.ev_Crudo-v.ev_ref).max()<.006
    recon.append((u[cols]-v[cols]).assign(modelo=names[j]).reset_index())
out(pd.concat(recon),'conciliacion')
assert arms[0].index.equals(arms[18].index)
daily=np.union1d(tape.fecha,arms[19].fecha)
def summarize(arms):
    m=[];d=[];rows=[]
    for j,(u,k) in enumerate(zip(arms,names)):
        r=u.assign(ops=1)
        mon=r.groupby('mes')[['ops','neto','estres']].sum().reindex(months,fill_value=0).to_numpy()
        day=r.groupby('fecha')[['neto','estres']].sum().reindex(daily,fill_value=0).to_numpy()
        n=len(u);total=u.neto.sum();stress=u.estres.sum()
        eq=np.r_[10000,10000+u.neto.cumsum().values]
        assert eq.min()>=1000
        dd=100*(1-eq/np.maximum.accumulate(eq)).max()
        m.append(mon);d.append(day)
        rows.append(dict(modelo=k,ops=n,neto=total,vsV5=total-4886,vsV8=total-3024,vsCrudo=total-1937,peor=u.neto.min(),DD=dd,estres=stress,win=(u.neto>0).mean()*100,media=u.neto.mean(),sinDia=total-day[:,0].max(),sinTres=total-np.sort(day[:,0])[-3:].sum(),bruto=u.bruto.sum(),spread=u.spread.sum(),comision=u.comision.sum(),prima=u.desembolso.mean(),minimo=eq.min(),retrasos=(u.salida>60).sum()))
    return pd.DataFrame(rows),np.stack(m,axis=1),np.stack(d,axis=1)
results,P,Y=summarize(arms)
for j in range(19):
    v=arms[j];r=results.iloc[j]
    a=[len(v),r.neto,r.estres,(v.neto>0).sum(),v.desembolso.sum(),r.DD/100,min(r.peor,0),r.retrasos]
    assert np.allclose(stats[j],a,atol=1e-5),(j,stats[j],a)
    if 'arm'+str(j) in rt:assert np.allclose(a,list(map(float,rt['arm'+str(j)].split(','))),atol=1e-5)
for k,j in [('V5-B',17),('C_media',18),('ABCD',19)]:
    cols=['ops','neto','peor','DD','estres']
    assert np.allclose(oldr.loc[k,cols].to_numpy(float),results.loc[j,cols].to_numpy(float))
out(results,'comparacion')
limited=[u.loc[u.index.intersection(arms[17].index)] for u in arms[:17]]
limit=out(summarize(limited)[0],'soloV5')
annual=out([dict(year=y,modelo=names[j],ops=int(n),neto=z,estres=e) for y in range(2022,2027) for j,(n,z,e) in enumerate(P[months//100==y].sum(0))],'anual')
monthly=out([dict(mes=m,modelo=names[j],ops=int(n),neto=z,estres=e) for m,u in zip(months,P) for j,(n,z,e) in enumerate(u)],'mensual')
tr=out(pd.concat([u[['fecha','mes','minuto','K','tipo','dte','desembolso','neto','estres','comision','spread','bruto','salida']].assign(modelo=k).reset_index() for k,u in zip(names,arms)]),'operaciones')
out(tr.assign(ops=1).groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
print(results[['modelo','ops','neto','peor','DD','estres','win','sinDia']].round(3).to_string(index=False))
# Falta de etiqueta a 60 excluye del error predictivo, no de caja.
ev=tape[tape.salida==60].copy()
v=arms[19];common=ev.index.intersection(v.index)
f=ev.loc[common];g=v.loc[common]
equal=(f.tipo==g.tipo)&(f.K==g.K)&(f.dte==g.dte)&(g.salida==60)
paired=common[equal]
assert np.allclose(ev.loc[paired].neto,v.loc[paired].neto)
ev['ev_V8']=v.ev_max.reindex(ev.index)
out(ev.loc[paired,['fecha','tipo','K','dte','ev_Crudo','ev_ABCD','ev_V8','neto']].reset_index(),'pareadasV8')
def assess(u,k,z):
    j=names.index(k)
    forecast=u['ev_'+k]
    err=forecast-u.neto
    decision=(u.mascara&(1<<j))>0 if j<17 else forecast>0
    return dict(muestra=z,modelo=k,n=len(u),MAE=err.abs().mean(),RMSE=np.sqrt((err**2).mean()),sesgo=err.mean(),acierto=100*(decision==(u.neto>0)).mean(),previsto=forecast.sum(),real=u.neto.sum(),positivas=decision.sum(),neto_positivas=u.neto[decision].sum(),bid_MAE=(forecast+u.origen+u.comision-u.bid).abs().mean())
pr=[]
for title,z in [('Union',ev),('V5-B',ev[mask(17).reindex(ev.index)]),('Extras',ev[~mask(17).reindex(ev.index)]),('V8_comun',ev.loc[paired]),('B_activo',ev[(ev.cobertura&2)>0])]+list(ev.groupby('tipo')):
    for k in names[:17]+(['V8'] if title=='V8_comun' else []):pr.append(assess(z,k,title))
pred=out(pr,'prediccion')
print(pred[(pred.muestra=='Union') & pred.modelo.isin(['Crudo','A','B','C','D','ABCD','B_puro'])].round(4).to_string(index=False))
coverage=out([dict(factor=k,n=int(((ev.cobertura&(1<<j))>0).sum()),total=len(ev)) for j,k in enumerate('ABCD')],'cobertura')
changes=[]
for j in range(17):
    for i in [17,0,19]:
        if i==j:continue
        u,v=arms[i],arms[j]
        removed=u[~u.index.isin(v.index)];added=v[~v.index.isin(u.index)]
        c=u.index.intersection(v.index)
        delta=v.loc[c].neto.sum()-u.loc[c].neto.sum()
        assert np.isclose(v.neto.sum()-u.neto.sum(),added.neto.sum()-removed.neto.sum()+delta)
        changes.append(dict(contraste=names[j]+' vs '+names[i],comunes=len(c),delta_comun=delta,nuevas=len(added),ganan=(added.neto>0).sum(),neto_nuevas=added.neto.sum(),eliminadas=len(removed),ganadoras=(removed.neto>0).sum(),perdedoras=(removed.neto<0).sum(),sacrifica=removed.neto.clip(lower=0).sum(),evita=-removed.neto.clip(upper=0).sum()))
ch=out(changes,'cambios')
terms=[];diffs=[];ratios=[]
def contrast(k,p,y):
    for j,z in enumerate(['neto','estres']):
        q=p[:,j];v=y[:,j]
        assert np.isclose(q.sum(),v.sum())
        terms.append((k,z,q,None))
        diffs.append(dict(contraste=k,metrica=z,sinDia=q.sum()-v.max(),sinTres=q.sum()-np.sort(v)[-3:].sum(),meses_gana=(q>0).sum(),meses_pierde=(q<0).sum()))
def mae(k,z,u):
    e=z.groupby(u.mes).sum().reindex(months,fill_value=0).to_numpy()
    n=u.groupby('mes').size().reindex(months,fill_value=0).to_numpy()
    if np.count_nonzero(n)>=15:terms.append((k,'MAE',e,n))
errors=pd.DataFrame({k:(ev['ev_'+k]-ev.neto).abs() for k in names[:17]+['V8']})
for j in list(range(18))+[19]:
    k=names[j];contrast(k+' vs Cash',P[:,j,1:],Y[:,j])
    for i in [0,17,19]:
        if i==j:continue
        contrast(k+' vs '+names[i],P[:,j,1:]-P[:,i,1:],Y[:,j]-Y[:,i])
    if j<17:
        if j:
            z=errors[k]-errors.Crudo
            mae(k+' vs Crudo',z,ev)
            i0=ev.index.intersection(arms[17].index)
            mae(k+' vs V5-B',z.loc[i0],ev.loc[i0])
        mae(k+' vs V8',(errors[k]-errors.V8).loc[paired],ev.loc[paired])
for h,c in enumerate('ABCD'):
    bit=1<<h;ix=np.array([j for j in range(16) if not j&bit])
    for j in ix:
        if j:contrast(names[j+bit]+' vs '+names[j],P[:,j+bit,1:]-P[:,j,1:],Y[:,j+bit]-Y[:,j])
    key='Efecto '+c
    contrast(key,(P[:,ix+bit,1:]-P[:,ix,1:]).mean(1),(Y[:,ix+bit]-Y[:,ix]).mean(1))
    mae(key,errors.iloc[:,ix+bit].mean(axis=1)-errors.iloc[:,ix].mean(axis=1),ev)
dfdiff=out(diffs,'diferencias')
w=np.random.default_rng(301229).multinomial(60,[1/60]*60,50000).astype(float)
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

