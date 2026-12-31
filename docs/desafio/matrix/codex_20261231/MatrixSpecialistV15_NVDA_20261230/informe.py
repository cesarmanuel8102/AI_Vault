from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
assert tag in ['V15','ANT']
main=tag=='V15'
R=Path('resultado')/tag;R.mkdir(parents=True,exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV14_NVDA_20261230')
rid=js(tag+'.id.json');qc=js(tag+'.qc.json')
assert all(qc[k]==rid[k] for k in ['projectId','backtestId']) and qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert sha(tag+'.py')==rid['sha256'] and sha('PROTOCOLO.md')==rid['protocol']=='f33f6b2aa3ba8cfa4d2c11954f0a540273184403c4c064d5cd4991338bb1527a'
for k,v in rid['modules'].items():
    assert sha(k)==v
    if k!='mf_signals_v15.py':assert v==js(prev/'V14.id.json')['modules'][k]
rt=qc['runtimeStatistics']
sig=sha(tag+'.datos')
assert sig==read(tag+'.sha256') and rt['digestMS']=='m'+str(int(sig[:13],16))
def out(data,k):
    d=pd.DataFrame(data);d.to_csv(R/(k+'.csv'),index=False,float_format='%.11g')
    return d


rec,book,*old=js(tag+'.datos')
p='V14' if main else 'ANT'
assert sha(prev/(p+'.datos'))==read(prev/(p+'.sha256'))
v14raw=js(prev/(p+'.datos'))
assert rt['predMS']==js(prev/(p+'.qc.json'))['runtimeStatistics']['predMS']
assert old==v14raw,[(k, str(x)[:150],str(y)[:150]) for k,(x,y) in enumerate(zip(old,v14raw)) if x!=y]
assert np.allclose(np.fromstring(rt['v14full'],sep=','),old[1][15],rtol=0,atol=.000006)
ref=pd.read_csv(prev/'resultado'/p/'operaciones.csv')
v14=ref[ref.modelo=='ABCD'].set_index('id')
v13=ref[ref.modelo=='V13-A'].set_index('id')
assert len(v13)==len(rec)==len(old[0]) and v14.index.equals(v13.index)
first,last=(2022,2026) if main else (2019,2021)
months=np.array([i*100+j for i in range(first,last+1) for j in range(1,13)])
names=['V13-A']+[''.join(c for j,c in enumerate('ABCD') if 1<<j&i) for i in range(1,16)]
arms=names+['V14','Espera5','Inmediata30','Espera5_30','Inmediata75','Espera5_75','Cash']
total=[];tops=[];rules=[]
for (dt,t,prior,ask,shots,px,peaks),record in zip(rec,old[0]):
    assert [dt,t]==record[:2]
    dia=dt*1000+t
    original=v13.loc[dia]
    prices={k:v for k,*v in px}
    w=int(prior is not None and ask>prior)
    h=dict(id=dia,fecha=dt,mes=dt//100,t=t,tipo=original.tipo,K=original.K,dte=original.dte)
    first_entry=shots[0][0]
    assert bool(first_entry)==bool(original.operada)
    if first_entry:
        assert first_entry[0]/100==original.ask and prices[60][1]/100==original.bid
        for k,(lo,hi) in enumerate(((7,60),(60,75),(2,60))):
            high=peaks[k]
            tops.append({**h,'inicio':lo,'fin':hi,'minuto_max':high[0] if high else None,'cedido':(high[1]-prices[60][1])/100 if high else None,'neto60':original.neto})
    def pnl(e,minute):return (prices[minute][1]-e[0])/100-2*e[2] if e else None
    rules.append({**h,'ask_anterior':prior/100 if prior is not None else None,'ask_t':ask/100,'espera':w,
                  'compras_pareadas':int(all(row[0] for row in shots)),
                  'ahorro_prima':(shots[0][0][0]-shots[1][0][0])/100 if all(row[0] for row in shots) else None,
                  **{k+str(j*5):u for j,(e,state) in enumerate(shots) for k,u in zip(['B','C','D'],state)}})
    for k,arm in enumerate(arms):
        if k==16:
            total.append({**h,**v14.loc[dia].to_dict(),'modelo':'V14','regla':'V14'})
            continue
        delayed=w if k<16 and k&1 else int(k in [17,19,21])
        j=5*delayed
        e,(B,C,D)=shots[delayed]
        op={**h,'modelo':arm,'j':j,'estado':'sin_fill' if arm!='Cash' else 'efectivo','neto':0.,'estres':0.,'operada':0,'retraso':0,'extiende':0,'desembolso':0.,'bruto':0.,'spread':0.,'comision':0.,'regla':''}
        total.append(op)
        if not e or arm=='Cash':continue
        a,sp,f=e
        if k<16:
            target=min(B if k&2 and B else 999,C if k&4 and C else 999,D if k&8 else 60)
            key='D' if target>60 else 'B' if target==B else 'C' if target==C else 'base'
        else:
            target=[60,30,30,75,75][k-17]
            key='fijo'
        lag,b,s=prices[target]
        assert lag>=target and lag+j>=6 and t+lag<960 and a/100+f<=1000
        net=pnl(e,target);cost=(sp+s)/200
        op.update(estado='operada',operada=1,entrada=t+j+1,salida=t+lag,retraso=int(lag>target),extiende=int(target>60),bruto=net+cost+2*f,desembolso=a/100+f,neto=net,estres=net-2*f-cost,comision=2*f,spread=cost,ask=a/100,bid=b/100,regla=key,objetivo=target,vs60=net-pnl(e,60))
ops=out(total,'operaciones')
tops=out(tops,'extremos')
rules=out(rules,'reglas')
base=ops[ops.modelo=='V13-A'].set_index('id')
assert base.index.equals(v13.index) and not ops.neto.isna().any()
for c in ['ask','bid','neto','estres','entrada','salida','desembolso','operada']:
    assert np.allclose(base[c],v13[c],equal_nan=True),c
print('Referencia, hash y V14 validos',len(base))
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
rng=np.random.default_rng(150001)
w=rng.multinomial(len(months),np.ones(len(months))/len(months),size=30000)
for key in ('neto','estres'):
    z=m[key].unstack().loc[:,arms].to_numpy()
    delta=z-z[:,[0]];diff=delta.sum(axis=0)
    sim=w@delta
    width=np.quantile(abs(sim[:,1:16]-diff[1:16]).max(axis=1),.95)
    df[key+'_lo'],df[key+'_hi']=np.quantile(sim,[.025,.975],axis=0)
    df[key+'_aj_lo']=np.where(df.index.isin(range(1,16)),diff-width,np.nan)
    df[key+'_aj_hi']=np.where(df.index.isin(range(1,16)),diff+width,np.nan)

df['vs14']=df.neto-v14.neto.sum()
out(df,'comparacion')
pred=[];marg=[];attrib=[]
def skill(name,y):
    u=y.dropna().round(4)
    pred.append(dict(prueba=name,n=len(u),mejora=(u>0).sum(),igual=(u==0).sum(),empeora=(u<0).sum(),precision=100*(u>0).mean(),impacto=u.sum(),sin_mejor=u.sum()-u.max(),mediana=u.median()))
def evalrow(arm):
    return ops[ops.modelo==arm].set_index('id')
def action(a,b):
    return (a.operada!=b.operada)|((a.operada==1)&((a.entrada!=b.entrada)|(a.salida!=b.salida)))
for k in range(16):
    a=evalrow(names[k])
    for j,c in enumerate('ABCD'):
        if k&(1<<j):continue
        b=evalrow(names[k+(1<<j)])
        delta=b.neto-a.neto
        diff=b.estres-a.estres
        active=action(b,a)
        vec=diff.groupby(a.mes).sum().reindex(months,fill_value=0).to_numpy()
        ci=np.percentile(w@vec,[2.5,97.5])
        marg.append(dict(factor=c,sin=names[k],con=names[k+(1<<j)],cambios=active.sum(),mejora=(delta>0).sum(),empeora=(delta<0).sum(),
            efecto=delta.sum(),estres=diff.sum(),estres_lo=ci[0],estres_hi=ci[1],sin_mejor_dia=delta.sum()-delta.groupby(a.fecha).sum().max()))
        if not k:
            skill(c+'_total',delta[active])
            skill(c+'_pareadas',delta[active&(a.operada==1)&(b.operada==1)])
out(marg,'marginales')
for name in ['V14','ABC','ABCD']:
    g=evalrow(name)
    changed=action(g,base)
    both=(g.operada==1)&(base.operada==1)
    delta=g.neto-base.neto
    skill(name+'_total',delta[changed])
    skill(name+'_pareadas',delta[changed&both])
    for i in base.index:
        if not changed[i]:continue
        o=base.loc[i];z=g.loc[i]
        buy=o.ask-z.ask if both[i] else 0
        sell=z.bid-o.bid if both[i] else 0
        skip=0 if both[i] else delta[i]
        assert abs(delta[i]-buy-sell-skip)<.001
        attrib.append(dict(modelo=name,id=i,fecha=o.fecha,mes=o.mes,tipo=o.tipo,base=o.neto,neto=z.neto,incremento=delta[i],compra=buy,venta=sell,cobertura=skip,regla=z.regla))
    if name=='ABCD':
        for code in 'BCD':
            skill('ABCD_'+code,g.vs60[g.regla==code])
att=out(attrib,'atribucion')
pred=out(pred,'timing')
sel=rules[rules.compras_pareadas.eq(1)&rules.ask_anterior.notna()]
if len(sel):
    better=sel.ahorro_prima>0
    print('A elige mas barata',len(sel),sum(sel.espera==better),'empates',sum(sel.ahorro_prima==0))
print(df[['modelo','n','ganadoras','neto','peor','dd','estres','espera','extendidas','fallos']].round(3).to_string(index=False))
print(pred.round(2).to_string(index=False))
print(att.groupby(['modelo','regla'])[['compra','venta','cobertura','incremento']].sum())
print(tops.groupby(['inicio','fin']).cedido.agg(['count','mean','median','sum','max']))
# Diagnostics. Never determine a trade using these summaries.
comp=[]
def classify(label,policy,dec,delta):
    use=delta.notna()&(delta!=0)
    y=delta[use]>0;act=dec[use]>0
    tp=(y&act).sum();tn=(~y&~act).sum()
    comp.append(dict(tarea=label,modelo=policy,n=len(y),oportunidades=y.sum(),detectadas=tp,evita=tn,
        acierto=100*(act==y).mean(),equilibrado=50*(tp/y.sum()+tn/(~y).sum()) if y.any() and (~y).any() else None))
def run_cmp(label,a,b,comparators):
    u=evalrow(a);v=evalrow(b)
    ok=(u.operada==1)&(v.operada==1)
    diff=(v.neto-u.neto).where(ok)
    for pol,act in comparators.items():classify(label,pol,act,diff)
always=pd.Series(0,index=base.index)
run_cmp('Compra +6 vs +1','V13-A','Espera5',{'V13-A':always,'A':rules.set_index('id').espera})
frozen=ref[ref.modelo=='D'].set_index('id')
run_cmp('Venta +75 vs +60','V13-A','Inmediata75',{'V13-A':always,'V14-D':frozen.extiende,'D (primer voto)':evalrow('D').extiende})
out(comp,'clasificacion')
print(pd.DataFrame(comp).round(2))
for pol in ['V13-A','V14','ABCD']:
    pr=pd.read_csv(prev/'resultado'/p/'prevision.csv').set_index('id')
    g=evalrow(pol)
    assert np.allclose(pr.neto,base.loc[pr.index].neto)
    if pol=='V13-A':
        out(pr.reset_index(),'prevision_original')
print('prior',rules.ask_anterior.count(),len(rules))

