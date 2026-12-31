from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
R=Path('resultado');R.mkdir(exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV9_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='8e27d6654d0cf0c156c1001d605367e244a2c431311a6d1bbbbe166a62f22aaa'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v10.py':assert v==js(prev/'V9.id.json')['modules'][k]
rt=qc['runtimeStatistics']
assert rt['predMS']==js(prev/'V9.qc.json')['runtimeStatistics']['predMS'] and int(rt['nObs'])==3730
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.10g')
    return d
def prior(k):return pd.read_csv(prev/'resultado'/(k+'.csv'))
train,counts,base_stats,records,stats=js(tag+'.datos')
# Early return in Ledger.decide when origin is None (k missing or no contemporaneous quotes after ATM check)
assert counts['origin']==int(rt['nObs'])
counts['sin_origen_por_diferencia']=counts['origin']-counts['priced']-sum(counts.get('reject'+str(k),0) for k in [1,2,3])
assert counts['sin_origen_por_diferencia']>=0
assert counts['union']==len(records)
assert counts['priced']==sum(counts.get(k,0) for k in ['labels','missing_bid','no_entry','late'])
assert len(train)==20 and all((day//10000)*4+(day//100%100-1)//3<q for q,n,b,day,l,m,nt,losses in train)
out(pd.DataFrame(train,columns=['trim','n','n_bid','ultima','no_positivas','EV_no_positivo','n_cola','colas']),'entrenamiento')
out([counts],'embudo')

prior_train,prior_counts,prior_stats,prior_records=js(prev/'V9.datos')
assert sha(prev/'V9.datos')==read(prev/'V9.sha256') and len(records)==len(prior_records)
assert [x[:6] for x in train]==prior_train
assert base_stats==prior_stats
suffix=[''.join(c for j,c in enumerate('ABCD') if k&(1<<j)) for k in range(16)]
names=['Amplio']+['U-'+c for c in suffix[1:]]+['V5-B']+['F-'+c for c in suffix[1:]]+['V9-AB','V9-ABCD','V8']
months=np.array([i*100+j for i in range(2022,2027) for j in range(1,13)])
rows=[];failures=[]
for r,old in zip(records,prior_records):
    date,t,i,dte,kk,a,bits,reg,flags,fore,entry,close,cover,veto,glog,pwin,gain,ploss,loss,prob,rate,nn=r
    assert r[:9]==old[:9] and r[10:12]==old[10:] and fore==[old[9][0],old[9][16]]
    assert flags&1 and flags&(3<<17) and (cover&veto)==veto and cover&1
    assert bool(cover&2)==bool(bits&2) and bool(cover&4)==(prob is not None) and bool(cover&8)==(nn is not None)
    if abs(glog)>.00001:assert bool(veto&1)==(glog<=0)
    if fore[1]:assert bool(veto&2)==(fore[1]<0)
    if prob is not None and abs(prob-.25)>.00001:assert bool(veto&4)==(prob>=.25)
    if nn is not None and abs(nn)>.00001:assert bool(veto&8)==(nn<0)
    assert abs(pwin*gain-ploss*loss-fore[0]/100)<.007+.000006*(gain+loss)
    typ={1:'call',2:'put',4:'strangle'}[i]
    idn=date*1000+t
    h=dict(id=idn,fecha=date,minuto=t,mes=date//100,tipo=typ,dte=dte,K='/'.join(map(str,kk)),origen=a/100,cobertura=cover,veto=veto,mascara=flags,V5=int(bool(flags&(1<<17))),EV=fore[0]/100,B=fore[1]/100 if cover&2 else np.nan,logUSD=glog,p_win=pwin,g_win=gain,p_loss=ploss,g_loss=loss,p_cola=prob,base_cola=rate,vecinos=nn)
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

tape['cola']=(tape.neto<=-.5*tape.desembolso).astype(int)
tape['win']=(tape.neto>0).astype(int)
out(tape.reset_index(),'cinta')
arms=[tape[((tape.veto&(j%16))==0)&((j<16)|(tape.V5==1))].copy() for j in range(32)]
old=prior('operaciones')
for k in ['AB','ABCD','V8']:arms.append(old[old.modelo==k].set_index('id').sort_index())
assert len(arms[0])==330 and len(arms[16])==103
recon=[]
for j,k in [(0,'Crudo'),(16,'V5-B'),(32,'AB'),(33,'ABCD')]:
    v=old[old.modelo==k].set_index('id').sort_index()
    u=arms[j] if j<32 else tape[(tape.mascara&(1<<(3 if j==32 else 15)))>0]
    assert u.index.equals(v.index)
    assert (u.tipo==v.tipo).all() and (u.K==v.K).all() and (u.dte==v.dte).all()
    cols=['neto','estres','desembolso','spread','salida']
    assert np.allclose(u[cols],v[cols])
    recon.append((u[cols]-v[cols]).assign(modelo=names[j]).reset_index())
out(pd.concat(recon),'conciliacion')
daily=np.union1d(tape.fecha,arms[-1].fecha)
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
        rows.append(dict(modelo=k,ops=n,neto=total,vsV5=total-4886,vsV9=total-2590,vsV8=total-3024,vsCrudo=total-1937,peor=u.neto.min() if n else 0.,DD=dd,estres=stress,win=(u.neto>0).mean()*100,media=u.neto.mean(),sinDia=total-day[:,0].max(),sinTres=total-np.sort(day[:,0])[-3:].sum(),bruto=u.bruto.sum(),spread=u.spread.sum(),comision=u.comision.sum(),prima=u.desembolso.mean(),minimo=eq.min(),retrasos=(u.salida>60).sum()))
    return pd.DataFrame(rows),np.stack(m,axis=1),np.stack(d,axis=1)
results,P,Y=summarize(arms)
for j in range(32):
    v=arms[j];r=results.iloc[j]
    a=[len(v),r.neto,r.estres,(v.neto>0).sum(),v.desembolso.sum(),r.DD/100,min(r.peor,0),r.retrasos]
    assert np.allclose(stats[j],a,atol=1e-5),(j,stats[j],a)
    if 'arm'+str(j) in rt:assert np.allclose(a,list(map(float,rt['arm'+str(j)].split(','))),atol=1e-5)

out(results,'comparacion')
annual=out([dict(year=y,modelo=names[j],ops=int(n),neto=z,estres=e) for y in range(2022,2027) for j,(n,z,e) in enumerate(P[months//100==y].sum(0))],'anual')
monthly=out([dict(mes=m,modelo=names[j],ops=int(n),neto=z,estres=e) for m,u in zip(months,P) for j,(n,z,e) in enumerate(u)],'mensual')
tr=out(pd.concat([u[['fecha','mes','minuto','K','tipo','dte','desembolso','neto','estres','comision','spread','bruto','salida']].assign(modelo=k).reset_index() for k,u in zip(names,arms)]),'operaciones')
out(tr.assign(ops=1).groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
print(results[['modelo','ops','neto','peor','DD','estres','win','sinDia']].round(3).to_string(index=False))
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
attrib=[];diagnostics=[];screen=[];parts=[]
for j in range(len(arms)):
    contrast(names[j]+' vs Cash',P[:,j,1:],Y[:,j])
    for k in [0,16,33]:compare(j,k)
for start in [0,16]:
    pool=arms[start];bname=names[start]
    for j in range(start,start+16):
        v=arms[j]
        miss=pool[~pool.index.isin(v.index)]
        assert np.isclose(v.neto.sum()-pool.neto.sum(),-miss.neto.sum())
        changed=pool[(pool.cobertura&(j%16))==(j%16)]
        keeps=changed[(changed.veto&(j%16))==0]
        attrib.append(dict(modelo=names[j],base=bname,ops=len(v),rechaza=len(miss),ganadoras=(miss.neto>0).sum(),perdedoras=(miss.neto<0).sum(),sacrifica=miss.neto.clip(lower=0).sum(),evita=-miss.neto.clip(upper=0).sum(),delta=-miss.neto.sum(),delta_x2=-miss.estres.sum(),colas=miss.cola.sum(),disponibles=len(changed),ops_activas=len(keeps),neto_activo=keeps.neto.sum(),delta_activo=keeps.neto.sum()-changed.neto.sum(),neto_parcial=v.neto.sum()-keeps.neto.sum()))
        for group,u in [('Originales',v[v.V5==1]),('Adicionales',v[v.V5==0]),('Cuatro disponibles',v[v.cobertura==15]),('Desde 2023',v[v.fecha>=20230101])]:
            parts.append(dict(modelo=names[j],grupo=group,ops=len(u),neto=u.neto.sum(),estres=u.estres.sum(),peor=u.neto.min(),ganadoras=(u.neto>0).sum()))
    for h,c in enumerate('ABCD'):
        bit=1<<h;ix=start+np.array([j for j in range(16) if not j&bit])
        for j in ix:compare(j+bit,j)
        contrast(bname+' efecto '+c,(P[:,ix+bit,1:]-P[:,ix,1:]).mean(1),(Y[:,ix+bit]-Y[:,ix]).mean(1))
        u=pool[(pool.cobertura&bit)>0];veto=(u.veto&bit)>0
        screen.append(dict(base=bname,factor=c,total=len(pool),cubiertos=len(u),vetados=veto.sum(),pnl_vetado=u.neto[veto].sum(),pnl_aceptado=u.neto[~veto].sum(),pnl_sin_cobertura=pool.neto.sum()-u.neto.sum(),cola_real=u.cola.sum(),detecta=u.cola[veto].sum(),precision=100*mean(u.cola[veto]),sensibilidad=100*ratio(u.cola[veto].sum(),u.cola.sum()),signo=100*mean((~veto)==(u.neto>0)),siempre_no=100*mean(u.neto<=0)))
        z=u[u.salida==60]
        if c=='C':
            score=(z.p_cola-z.cola)**2;control=(z.base_cola-z.cola)**2;metric='Brier cola'
        elif c in 'BD':
            score=abs((z.B if c=='B' else z.vecinos)-z.neto);control=abs(z.EV-z.neto);metric='MAE neto'
        else:
            score=(z.p_win-z.win)**2;control=None;metric='Brier signo'
        if control is not None:paired(bname+' '+c,metric,score-control,z)
        diagnostics.append(dict(base=bname,factor=c,metrica=metric,n=len(z),error=score.mean(),control=mean(control) if control is not None else np.nan,cambio=(score-control).mean() if control is not None else np.nan))
    def payrow(title,z):
        return dict(base=title,n=len(z),p_est=100*z.p_win.mean(),p_real=100*z.win.mean(),g_est=np.average(z.g_win,weights=z.p_win),g_real=z.neto[z.neto>0].mean(),l_est=-np.average(z.g_loss,weights=z.p_loss),l_real=z.neto[z.neto<0].mean(),EV=z.EV.mean(),neto=z.neto.mean(),penalizacion=(z.EV-z.logUSD).mean())
    if not start:pays=[]
    pays.append(payrow(bname,pool))
    cpool=pool[(pool.cobertura&4)>0]
    print(bname,'tail',len(cpool),cpool.p_cola.mean(),cpool.cola.mean())
pay=out(pays,'asimetria')
attr=out(attrib,'atribucion')
sub=out(parts,'subgrupos')
cover=out(screen,'cobertura')
pred=out(diagnostics,'prediccion')
dfdiff=out(diffs,'diferencias')
w=np.random.default_rng(301230).multinomial(60,[1/60]*60,50000).astype(float)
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

