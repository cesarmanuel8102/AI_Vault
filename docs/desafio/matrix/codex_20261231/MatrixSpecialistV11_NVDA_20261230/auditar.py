from prep import *
import numpy as np,pandas as pd,sys
tag='V11R'
R=Path('resultado');R.mkdir(exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV10_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='3cc3b6bd703338d3195b11c4c1e750b57fe2f82f2dc1b2e7bcd4ea142dae9742'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v11.py':assert v==js(prev/'V10.id.json')['modules'][k]
rt=qc['runtimeStatistics']
assert rt['predMS']==js(prev/'V10.qc.json')['runtimeStatistics']['predMS'] and int(rt['nObs'])==3730
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d
def prior(k):return pd.read_csv(prev/'resultado'/(k+'.csv'))
records,book,train,counts,controls=js(tag+'.datos')
assert sha(prev/'V10.datos')==read(prev/'V10.sha256')
hist,emb,_,old,baseline=js(prev/'V10.datos')
assert train==hist and counts==emb and controls==baseline
out([counts],'embudo')
suffix=[''.join(c for j,c in enumerate('ABCD') if k&(1<<j)) for k in range(16)]+['16','90']
names=['V5-B']+['F-'+c for c in suffix[1:]]+['V10-C']+['T-'+c for c in suffix[1:]]
months=np.array([i*100+j for i in range(2022,2027) for j in range(1,13)])
expected=[r for r in old if r[8]&(1<<17) and isinstance(r[10],list)]
assert len(records)==len(expected)==103
rows=[]
for r,old in zip(records,expected):
    day,m,kind,dte,K,enter,veto,mag,mv,vol,pnl,path,signals,exits=r
    assert r[:5]==old[:5] and enter==old[10] and veto==old[13] and exits[1]==old[11]
    fee=2 if kind==4 else 1
    a,h=enter
    assert a/100+fee<=1000 and m in (615,735,855)
    assert len(path)==30 and len(pnl)==3
    aa=None if None in pnl else int(0>pnl[0]>pnl[1]>pnl[2])
    b=None if mv is None else int(mv<=0 if kind==1 else mv>=0 if kind==2 else abs(mv)<mag/2)
    c=None if None in vol else int(vol[1]<vol[0] and vol[3]<vol[2])
    d=None if None in path or exits[2] is None else int(path[-1]>np.median(path[15:])>np.median(path[:15])>0)
    assert signals[0]==aa and signals[3]==d
    if mv is None or abs(abs(mv)-(mag/2 if kind==4 else 0))>1e-5:assert b==signals[1]
    if c is None or min(abs(vol[0]-vol[1]),abs(vol[2]-vol[3]))>1e-5:assert c==signals[2]
    row=dict(id=day*1000+m,fecha=day,minuto=m,mes=day//100,tipo={1:'call',2:'put',4:'strangle'}[kind],dte=dte,K='/'.join(map(str,K)),T=int(not veto&4),ask=a/100,desembolso=a/100+fee,comision=2*fee,mediana_pb=mag,mov_pb=mv,RV0=vol[0],RV15=vol[1],IV0=vol[2],IV15=vol[3])
    row.update(zip('ABCD',signals))
    for t,v in zip([5,10,15]+list(range(30,60)),pnl+path):row['p'+str(t)]=None if v is None else v/100
    row['mascara']=sum(1<<i for i,x in enumerate(signals) if x)
    for u,x in zip([16,60,90],exits):
        if x is None:
            assert u==90 and signals[3] is None
            continue
        lag,bid,sp=x
        assert lag>=u and lag+m<960 and bid>0
        z=(bid-a)/100-2*fee;spread=(h+sp)/200
        for k,val in dict(salida=lag,bid=bid/100,neto=z,bruto=z+spread+2*fee,spread=spread,estres=z-spread-2*fee).items():
            row[k+str(u)]=val
    rows.append(row)
tape=out(rows,'cinta').set_index('id')
assert tape.index.is_unique and tape.index.is_monotonic_increasing
assert tape.T.shape[1]==103 and tape['T'].sum()==101
daily=np.unique(tape.fecha)
def make(j):
    v=tape if j<18 else tape[tape['T']==1]
    z=v[['fecha','mes','minuto','tipo','dte','K','ask','desembolso','comision']].copy()
    mask=j%18;bits=v.mascara.to_numpy()
    t=np.full(len(z),60)
    if mask==16:t[:]=16
    elif mask==17:t[v.salida90.notna()]=90
    else:
        t[(bits&mask&8)!=0]=90
        t[(bits&mask&7)!=0]=16
    z['objetivo']=t
    for k in ['salida','bid','neto','bruto','spread','estres']:
        z[k]=np.where(t==16,v[k+'16'],np.where(t==90,v[k+'90'],v[k+'60']))
    assert not z.isna().any().any()
    assert (z.groupby('fecha').minuto.diff().fillna(999)>z.salida.shift(1).fillna(0)).all()
    return z
arms=[make(j) for j in range(36)]
recon=[]
o=prior('operaciones')
for j,k in [(0,'V5-B'),(18,'F-C')]:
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
        late=(u.salida>u.objetivo).sum()
        a=[n,total,stress,(u.neto>0).sum(),u.desembolso.sum(),dd/100,min(u.neto.min(),0),late]
        assert np.allclose(a,book[j],atol=1e-5),(j,a,book[j])
        if 'arm'+str(j) in rt:assert np.allclose(a,list(map(float,rt['arm'+str(j)].split(','))),atol=1e-5)
        rows.append(dict(modelo=k,ops=n,neto=total,vsV5=total-4886,vsV10=total-4986,peor=u.neto.min(),DD=dd,estres=stress,win=(u.neto>0).mean()*100,media=u.neto.mean(),sinDia=total-day[:,0].max(),sinTres=total-np.sort(day[:,0])[-3:].sum(),bruto=u.bruto.sum(),spread=u.spread.sum(),comision=u.comision.sum(),minimo=eq.min(),retrasos=late,antes=(u.objetivo==16).sum(),extiende=(u.objetivo==90).sum()))
    return pd.DataFrame(rows),np.stack(M,axis=1),np.stack(D,axis=1)
results,P,Y=summarize()
assert results.iloc[0].neto==4886 and results.iloc[18].neto==4986
out(results,'comparacion')
out([dict(year=y,modelo=names[j],ops=int(n),neto=z,estres=e) for y in range(2022,2027) for j,(n,z,e) in enumerate(P[months//100==y].sum(0))],'anual')
out([dict(mes=m,modelo=names[j],ops=int(n),neto=z,estres=e) for m,u in zip(months,P) for j,(n,z,e) in enumerate(u)],'mensual')
tr=out(pd.concat([u.assign(modelo=k).reset_index() for k,u in zip(names,arms)]),'operaciones')
out(tr.assign(ops=1).groupby(['modelo','tipo'],as_index=False)[['ops','neto','estres','comision','spread']].sum(),'tipos')
print(results[['modelo','neto','peor','DD','estres','win','antes','extiende']].round(3).to_string(index=False))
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

attrib=[];diag=[];parts=[]
for j in range(36):
    contrast(names[j]+' vs Cash',P[:,j,1:],Y[:,j])
    for k in [0,18,16+j//18*18,17+j//18*18]:compare(j,k)
for start in (0,18):
    b=names[start];pool=arms[start];u=tape.loc[pool.index]
    for j in range(start,start+18):
        v=arms[j]
        change=v.neto-pool.neto
        e=pool.neto
        m=v.objetivo!=60
        wins=e>0;down=e<0
        attrib.append(dict(modelo=names[j],base=b,cambios=m.sum(),mejora=(change>0).sum(),empeora=(change<0).sum(),
             recupera=((~wins)&(v.neto>0)).sum(),sacrifica=(wins&(v.neto<=0)).sum(),
             mejora_perdidas=change[down].clip(lower=0).sum(),agrava_perdidas=-change[down].clip(upper=0).sum(),
             mejora_ganancias=change[wins].clip(lower=0).sum(),devuelve=-change[wins].clip(upper=0).sum(),
             delta_perdedoras=change[down].sum(),delta_ganadoras=change[wins].sum(),delta_cero=change[e==0].sum(),
             delta=change.sum(),delta_x2=(v.estres-pool.estres).sum()))
        for t in (16,60,90):
            sel=v.objetivo==t
            parts.append(dict(modelo=names[j],minuto=t,ops=sel.sum(),neto=v.neto[sel].sum(),original=e[sel].sum(),delta=change[sel].sum(),
                estres=v.estres[sel].sum(),ganadoras=(v.neto[sel]>0).sum(),peor=v.neto[sel].min()))
    for h,c in enumerate('ABCD'):
        bit=1<<h;ix=start+np.array([j for j in range(16) if not j&bit])
        for j in ix:compare(j+bit,j)
        contrast(b+' efecto '+c,(P[:,ix+bit,1:]-P[:,ix,1:]).mean(1),(Y[:,ix+bit]-Y[:,ix]).mean(1))
    for key in ['A','B','C','ABC','D','D tras ABC']:
        d=key.startswith('D');z=u
        if key=='D tras ABC':z=u[(u.mascara&7)==0]
        x=z[z.D.notna() if d else z[list(key)].notna().all(axis=1)]
        mask=8 if d else sum(1<<'ABC'.index(a) for a in key)
        bet=(x.mascara&mask)>0
        diff=(x.neto90 if d else x.neto16)-x.neto60
        correct=diff>0
        hit=(bet==correct).astype(int)
        ref=(~correct).astype(int)
        diag.append(dict(base=b,factor=key,n=len(z),cubiertos=len(x),propuestas=int(bet.sum()),buenas=int(correct[bet].sum()),mejor_posible=correct.sum(),
              precision=100*mean(correct[bet]),frecuencia=100*mean(correct),acierto=100*mean(hit),mantener=100*mean(ref),delta_pp=100*mean(hit-ref),delta_neto=diff[bet].sum()))
        paired(b+' '+key,'acierto pp',100*(hit-ref),x)
attr=out(attrib,'atribucion')
sub=out(parts,'horizontes')
pred=out(diag,'prediccion')
dfdiff=out(diffs,'diferencias')
w=np.random.default_rng(301231).multinomial(60,[1/60]*60,50000).astype(float)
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
for idx in range(36):
    if idx%18==0:continue
    row=results.iloc[idx]
    for base in [0,18]:
        b=results.iloc[base];k=row.modelo+' vs '+b.modelo
        r=intervals[(intervals.contraste==k)&(intervals.metrica=='estres')].iloc[0]
        passes=r.inf95>0 and r.sinDia>0 and row.DD<=b.DD+1e-8 and row.peor>=b.peor
        checks.append(dict(modelo=row.modelo,base=b.modelo,delta_x2=r.cambio,inferior=r.inf95,sinDia=r.sinDia,delta_DD=row.DD-b.DD,delta_peor=row.peor-b.peor,cumple=passes))
gate=out(checks,'puerta')
print('Gate',gate.groupby('modelo').cumple.all().loc[lambda x:x].index.tolist())
