from auditar import *
a=decode()
for k in ('V4','DYN'):run(a,k)
b=a.loc[bench.index].copy()
b['grupo']=np.where(bench.neto>0,'G71',np.where(b.move>0,'F27','A65'))
b['extr']=bench.medio-b.intr
b['friccion']=bench.cruce+2
b['medio']=bench.medio
b['cruce']=bench.cruce
b['comision']=2
b['V4']=bench.neto
b['delta_base']=[t[t.base+'_delta'] for _,t in b.iterrows()]
b['menu']=['+'.join(k for k in KIN if pd.notna(t[k+'_delta'])) for _,t in b.iterrows()]
w=b.past>=20
def simulate(mode):
    rec=[]
    for i,t in b.iterrows():
        k=t.base if mode=='V4' else t.chosen if mode in ('DYN','VETO') else mode
        v={c:t[k+'_'+c] for c in ['net','cross','at','ask','delta','gamma','ev']}
        reason='ok'
        if mode=='VETO' and w[i] and v['ev']<=0:reason='ev'
        elif pd.isna(v['net']):reason='sin31' if pd.isna(v['delta']) else 'sin32'
        if reason!='ok':
            assert mode not in ['V4']
            v.update(net=0,cross=0,at=None,ask=0)
        rec.append(dict(i=i,modo=mode,dia=t.dia,mes=t.mes,ticker=t.key,grupo=t.grupo,post=w[i],tipo=k,motivo=reason,**v))
    x=pd.DataFrame(rec).set_index('i')
    x['opera']=x.motivo=='ok'
    x['stress']=x.net-x['cross']-2*x.opera
    x['cambio']=x.net-b.V4
    x['saldo']=10000+x.net.cumsum()
    assert (x.saldo-x.net>=x.ask+x.opera.astype(int)).all()
    return x
modes=['V4','DYN',*KIN,'VETO']
arms={m:simulate(m) for m in modes}
save(pd.concat(arms.values()).reset_index(),'carteras')
dy=arms['DYN']
v4=arms['V4']
assert (v4.net==b.V4).all() and (v4.stress==bench.estres).all()
assert (dy.net[~w]==v4.net[~w]).all()
def summary(x,phase):
    u=x[x.opera]
    return dict(periodo=phase,modo=x.modo.iloc[0],n=len(u),gana=sum(u.net>0),pierde=sum(u.net<0),cero=sum(u.net==0),neto=x.net.sum(),peor=u.net.min(),stress=x.stress.sum(),vs4=x.cambio.sum(),prima=u.ask.mean(),delta=u.delta.mean(),gamma=u.gamma.mean(),cruce=u['cross'].sum(),comision=2*len(u),peor_dia=u.dia.loc[u.net.idxmin()] if len(u) else '-',peor_ticker=u.ticker.loc[u.net.idxmin()] if len(u) else '-')
res=pd.DataFrame([summary(x.loc[mask],period) for period,mask in [('todo',w|~w),('post',w),('2024',b.dia.str.startswith('2024')),('2025',b.dia.str.startswith('2025')),('2026',b.dia.str.startswith('2026'))] for x in arms.values()])
save(res,'resumen')
print(res.iloc[:12,:13].to_string(index=False))
print('DISPONIBILIDAD',b.menu.value_counts().to_dict(),dy.groupby(['tipo','motivo']).size().to_dict())
for k in KIN:
    print(k,arms[k].motivo.value_counts().to_dict())
print('Movimientos',pd.crosstab(b.base,dy.tipo), 'cambios',sum(dy.tipo!=b.base))
out=[]
for group,s in b.groupby('grupo'):
    z=dy.loc[s.index]
    actual=z[z.opera]
    d=s[['intr','extr','medio','cruce','comision','V4','spot','time','edge','boundary']].sum().to_dict()
    out.append(dict(grupo=group,n=len(s),**d,medio_pos=sum(s.medio>0),mismo=sum(actual.tipo==s.loc[actual.index,'base']),ganan=sum(actual.net>0),pierden=sum(actual.net<0),cero=sum(actual.net==0),omitidas=sum(~z.opera),neto=z.net.sum(),cambio=z.cambio.sum(),por_strike=actual.cambio.sum(),por_omitir=z.cambio[~z.opera].sum(),mejoran=sum(actual.cambio>0),empeoran=sum(actual.cambio<0),peor=z.net.min()))
ca=pd.DataFrame(out)
save(ca,'perdidas')
print(ca.round(2).to_string(index=False))
save(b.reset_index(),'atribucion')
post=b[w]
rng=np.random.default_rng(61229)
def paired(data,phase):
    d=dy.loc[data.index]
    idx=pd.period_range(data.mes.min(),data.mes.max(),freq='M').astype(str)
    sel=rng.integers(0,len(idx),(10000,len(idx)))
    for k in ['V4',*KIN]:
        x=arms[k].loc[data.index]
        for metric in ('net','stress'):
            spread=d[metric]-x[metric]
            per=spread.groupby(d.mes).sum().reindex(idx,fill_value=0)
            sim=per.to_numpy()[sel].sum(axis=1)
            tick=spread.groupby(d.ticker).sum()
            yield dict(periodo=phase,meses=len(idx),contra=k,metrica=metric,diferencia=spread.sum(),inf=np.percentile(sim,2.5),sup=np.percentile(sim,97.5),positivo=np.mean(sim>0),mejor=tick.idxmax(),sin_mejor=spread.sum()-tick.max(),sin_mejor_dia=spread.sum()-spread.max())
pairs=pd.DataFrame([*paired(b,'todo'),*paired(post,'post')])
save(pairs,'intervalos')
print(pairs.round(3).to_string(index=False))
# Permutations on the 10:31 menu, no dependence on 10:32 admission of alternate
sim=np.zeros(10000)
for menu,t in post.groupby('menu'):
    opts=dy.loc[t.index,'tipo'].map({k:j for j,k in enumerate(KIN)}).to_numpy()
    net=np.column_stack([arms[k].net.loc[t.index] for k in KIN])
    mix=rng.permuted(np.tile(opts,(10000,1)),axis=1)
    sim+=net[np.arange(len(t)),mix].sum(axis=1)
stat=dict(media=sim.mean(),inf=np.percentile(sim,2.5),sup=np.percentile(sim,97.5),igual_o_mejor=np.mean(sim>=dy.net[w].sum()))
save(pd.DataFrame([stat]),'mezcla')
print('mezcla',stat)
diag=[]
for k in modes[:-1]:
    x=arms[k];u=x[w&x.opera&x.ev.notna()]
    err=u.ev-u.net
    diag.append(dict(tipo=k,n=len(u),estimado=u.ev.mean(),observado=u.net.mean(),sesgo=err.mean(),mae=err.abs().mean(),mae_cero=u.net.abs().mean(),signo=((u.ev>0)==(u.net>0)).mean(),delta=u.delta.mean(),prima=u.ask.mean()))
diag=pd.DataFrame(diag)
save(diag,'prediccion')
print(diag.round(3).to_string(index=False))
s=w&dy.opera&(dy.tipo!=b.base)
com=pd.concat([pd.DataFrame({'i':b.index[s],'tipo':x.tipo[s],'metodo':k,'beneficio':x.net[s],'prima':x.ask[s],'delta':x.delta[s],'gamma':x.gamma[s],'neto_a_prima_V4':x.net[s]*v4.ask[s]/x.ask[s],'neto_a_delta_V4':x.net[s]*v4.delta[s]/x.delta[s].replace(0,np.nan)}) for k,x in [('V4',v4),('DYN',dy)]])
save(com,'exposicion')
print(com.groupby('metodo').agg({'beneficio':['size','sum'],'prima':'mean','delta':'mean','gamma':'mean','neto_a_prima_V4':'sum','neto_a_delta_V4':'sum'}).round(2).to_string())
print('peores',dy.nsmallest(3,'net')[['dia','ticker','net','cambio','tipo']])
print('per ticker',dy.groupby('ticker').cambio.sum().sort_values().to_dict())
print('maduro',post.dia.min(),'ganadoras',dy.loc[dy.grupo=='G71'].groupby('motivo').cambio.sum().to_dict())
print('cambios',dy[s].groupby(['grupo','tipo']).net.agg(['size','sum']))
print('mismo día con dos o más ofertas',sum(post.menu.str.contains('[+]')),sum((pd.concat([arms[k].opera for k in KIN],axis=1).sum(axis=1)>=2)&w))
