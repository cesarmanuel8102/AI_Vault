from auditar14 import *
months=pd.period_range('2024-01','2026-12',freq='M').astype(str)
def dd(z):
    x=np.r_[0,np.cumsum(z)]
    return min(x-np.maximum.accumulate(x))
def summarize(df):
    y=df[df.trade==1];v=y.neto
    new=y[y.S==0];z=new.neto
    return dict(op=len(y),gana=int((v>0).sum()),pierde=int((v<0).sum()),acierto=(v>0).mean(),neto=v.sum(),peor=v.min(),mejor=v.max(),dd=dd(v),estres=y.estres.sum(),prima=y.prima.sum(),comision=2*len(y),rescates=len(new),ganadoras_originales=int((new.original>0).sum()),perdedoras_originales=int((new.original<0).sum()),recuperadas=int(((new.original>0)&(z>0)).sum()),convertidas=int(((new.original<0)&(z>0)).sum()),positivas=int((z>0).sum()),negativas=int((z<0).sum()),neto_extra=z.sum(),extra_estres=new.estres.sum(),peor_extra=z.min(),sin_mejor_extra=z.sum()-z.max() if len(z) else 0,neto_mismas_1032=new.original.sum(),ganancia_bruta=z[z>0].sum(),perdida_bruta=z[z<0].sum(),tardias=int((new.entrada>632).sum()))
def permtest(df,rng):
    # Comparar solo operaciones inmediatas. Las elecciones se aleatorizan en el conjunto de descartadas.
    z=df[df.S==0].copy()
    z['bin']=z.prima32//100
    base=z.original.to_numpy()
    n=10000
    out=np.zeros(n)
    variable=0
    for key,g in z.groupby(['year','tipo','bin']):
        k=g.trade.sum()
        if not k:continue
        if k==len(g):
            out+=g.original.sum()
            continue
        variable+=k
        i=rng.random((n,len(g))).argsort(axis=1)[:,:k]
        out+=g.original.to_numpy()[i].sum(1)
    return testout(z.neto.sum(),out,variable)
def testout(obs,out,variable):
    return dict(resultado=obs,aleatorio=out.mean(),varian=variable,q025=np.quantile(out,.025),q975=np.quantile(out,.975),p_sup=(1+sum(out>=obs))/(len(out)+1))
def memorytest(f,rng):
    # Etiquetas históricas reordenadas únicamente dentro del conjunto disponible en cada decisión.
    z=f[f.S==0]
    labels={}
    n=10000
    out=np.zeros(n);eligible=0
    for a in z.itertuples():
        if pd.notna(a.suma):
            k=len(str(a.vecinos).split())
            assert k==max(5,int(np.ceil(np.sqrt(len(labels)))))
            idx=rng.random((n,len(labels))).argsort(axis=1)[:,:k]
            out+=a.original*(np.array(list(labels.values()))[idx].sum(axis=1)>0)
            eligible+=1
        if pd.notna(a.mercado):labels[a.i]=a.original
    return testout(z.loc[z.M==1,'original'].sum(),out,eligible)
def compare(a,b,w):
    r={}
    for key in ['neto','estres']:
        d=(a.set_index('i')[key]-b.set_index('i')[key])
        v=d.groupby(a.set_index('i').mes).sum().reindex(months,fill_value=0).to_numpy()
        q=w@v
        r[key]=d.sum()
        r[key+'_bajo'],r[key+'_alto']=np.quantile(q,[.025,.975])
        r[key+'_sim']=np.quantile(q,.05/40)
        r[key+'_sinmax']=d.sum()-d.max()
    r['dd_delta']=dd(a.neto)-dd(b.neto)
    r['supera']=int(all(r[k]>0 for k in ('neto_sim','estres_sim','neto_sinmax','estres_sinmax')) and r['dd_delta']>=0)
    return r
def analyse():
    rng=np.random.default_rng(142912)
    w=rng.multinomial(36,[1/36]*36,size=50000)
    totals=[];annual=[];split=[];pairs=[];controls=[];time=[];attr=[];monthly=[]
    for lab in labels:
        key={'muestra':lab}
        x=pd.read_csv(D/('detalle_'+lab+'.csv'))
        f=pd.read_csv(D/('senales_'+lab+'.csv'))
        for name,t in x.groupby('metodo',sort=False):
            a=dict(**key,metodo=name)
            totals.append(dict(**a,**summarize(t)))
            for y,u in t.groupby('year'):annual.append(dict(**a,year=y,**summarize(u)))
            for d,u in t.groupby('tipo'):split.append(dict(**a,tipo=d,**summarize(u)))
            for d,u in t[t.trade==1].groupby('ticker'):attr.append(dict(**a,ticker=d,**summarize(u)))
            for m,row in t.groupby('mes')[['neto','estres','trade']].sum().reindex(months,fill_value=0).iterrows():
                monthly.append(dict(**a,mes=m,**row.to_dict()))
            if name in principal:
                for control in ['V4','S']:
                    b=x[x.metodo==control]
                    pairs.append(dict(**a,base=control,**compare(t,b,w)))
                if name in ['R','C','M']:
                    controls.append(dict(**a,control='azar',**permtest(t,rng)))
        controls.append(dict(**key,metodo='M',control='permutacion',**memorytest(f,rng)))
        z=f[f.S==0].copy()
        for k,u in [('todas',z),('confirma',z[z.E==1]),('no_confirma',z[z.E==0]),('faltan',z[z.E<0])]:
            a=u.dropna(subset=['neto38'])
            time.append(dict(**key,casos=k,ofertas=len(u),compras=len(a),fallan37=sum(u.pasos==0),fallan38=sum(u.pasos==1),base=u.original.sum(),inmediata_mismas=a.original.sum(),tardia=a.neto38.sum(),cambio_por_prima=(a.prima32-a.precio38).sum(),cambio_por_salida=(a.neto38+a.precio38-a.original-a.prima32).sum(),perdida_por_vetos=-u[u.neto38.isna()].original.sum(),latencia=u.neto39.sum(),n39=u.neto39.count()))
        save(z,'rescate_'+lab)
    for k,t in [('resumen',totals),('anual',annual),('direccion',split),('contrastes',pairs),('controles',controls),('tiempo',time),('atribucion',attr),('mensual',monthly)]:
        save(pd.DataFrame(t),k)
    df=pd.DataFrame(totals)
    print(df[['muestra','metodo','op','neto','peor','estres','positivas','negativas','sin_mejor_extra']].to_string(index=False))
if __name__=='__main__':analyse()
