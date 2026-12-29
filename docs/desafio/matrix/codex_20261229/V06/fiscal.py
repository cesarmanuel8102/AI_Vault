from auditar import *
b=pd.read_csv('resultado/atribucion.csv').set_index('i')
p=pd.read_csv('resultado/carteras.csv').set_index(['modo','i'])
dy=p.loc['DYN']
post=b[b.past>=20]
w=dy.post
rng=np.random.default_rng(61229)
out=[]
for cols in [['menu'],['menu','key'],['menu','key','side']]:
    sims=np.zeros((2,10000))
    free=0;groups=0
    for _,t in post.groupby(cols):
        opts=dy.loc[t.index,'tipo'].map({k:j for j,k in enumerate(KIN)}).to_numpy()
        if len(set(opts))>1:free+=len(t);groups+=1
        mix=rng.permuted(np.tile(opts,(10000,1)),axis=1)
        for j,metric in enumerate(['net','stress']):
            net=np.column_stack([p.loc[k].loc[t.index,metric] for k in KIN])
            sims[j]+=net[np.arange(len(t)),mix].sum(axis=1)
    for sim,metric in zip(sims,['net','stress']):
        out.append(dict(estrato='+'.join(cols),grupos_libres=groups,n_libres=free,metrica=metric,observado=dy[metric][w].sum(),media=sim.mean(),inf=np.percentile(sim,2.5),sup=np.percentile(sim,97.5),igual_o_mejor=np.mean(sim>=dy[metric][w].sum())))
mix=pd.DataFrame(out)
save(mix,'placebo')
print(mix.round(3).to_string(index=False))
out=[]
for k in ['V4',*KIN]:
    y=p.loc[k]
    for g,mask in [('ambos',dy.opera&y.opera),('solo_dyn',dy.opera&~y.opera),('solo_control',~dy.opera&y.opera),('ambos_distintos',dy.opera&y.opera&(dy.tipo!=y.tipo))]:
        take=w&mask
        out.append(dict(control=k,casos=g,n=take.sum(),cambio=(dy.net-y.net)[take].sum(),stress=(dy.stress-y.stress)[take].sum(),v6=dy.net[take].sum(),ref=y.net[take].sum()))
f=pd.DataFrame(out)
save(f,'sustituciones')
print(f.to_string(index=False))
v=p.loc['V4']
c=w&dy.opera&(dy.tipo!=v.tipo)
for exposure in ['delta','ask']:
    ratio=v[exposure][c]/dy[exposure][c].replace(0,np.nan)
    j=ratio[ratio.gt(0)&np.isfinite(ratio)].index
    print(exposure,len(j),'/',sum(c),ratio.min(),ratio.max(),v.net.loc[j].sum(),(dy.net.loc[j]*ratio.loc[j]).sum())
print('CAMBIOS',pd.crosstab(dy[c].grupo,dy[c].tipo))
print('fijos',pd.crosstab(b.grupo,b.menu))
print('impacto',dy.loc[c].groupby(['grupo','tipo']).cambio.agg(['size','sum','min','max']))
