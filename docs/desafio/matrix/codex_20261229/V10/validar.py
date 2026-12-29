from auditar import *
features=['mov15','mov5','prima5','horquilla','distancia','persistencia','relativa','amplitud']
names=['V9','V9C','P','R','A','PRA']
indices=[list(range(5))+list(k) for k in [(),(5,),(6,),(7,),(5,6,7)]]
def assemble():
    rt=js('V10.qc.json')['runtimeStatistics']
    raw=read('ref/V9.datos')
    assert sha('ref/V9.datos').startswith(js('ref/V9.qc.json')['runtimeStatistics']['mtHash'])
    old=[r.rsplit(',',1)[0] for r in raw.split('#')[1].split('|')]
    chk=hashlib.sha256('|'.join(old).encode()).hexdigest()[:16]
    if 'v9check' in rt:assert chk==rt['v9check']
    else:
        print('v9check no devuelto por QC. Verificar todas las filas, etiquetas, código de factores y pronósticos por separado.')
        def feats(k):
            s=read(k)
            return s[s.index('def features('):s.index('for u in row)')+len('for u in row)')]
        assert feats('ref/mf_signals_learn.py')==feats('mf_signals_learn.py')
    new=read('V10.datos').split('#')[1].split('|')
    assert len(new)==len(old)==int(rt['trained9'])==887
    rows=[]
    for orig,ctx in zip(old,new):
        x=orig.split(',');c=ctx.split(',')
        assert x[:3]==c[:3] and x[-2:]==c[-2:] and len(c)==8
        assert c[3] in ('0','100000','-')
        assert c[3:6].count('-') in (0,3)
        rows.append(['20'+x[0][:2]+'-'+x[0][2:4]+'-'+x[0][4:6],*x[1:3],*[int(j)/1e5 if j!='-' else np.nan for j in x[3:8]+c[3:6]],int(x[-2]),int(x[-1])])
    df=pd.DataFrame(rows,columns=['day','fuente','ticker']+features+['H','F'])
    assert df.day.is_monotonic_increasing and not df.duplicated(['day','ticker']).any() and df.day.nunique()==497
    prior=pd.read_csv('ref/aprendizaje.csv')
    for k in prior.columns.intersection(df.columns):pd.testing.assert_series_equal(prior[k],df[k],check_dtype=False)
    df['delta']=df.H-df.F
    df['completo']=df.persistencia.notna()
    save(df,'aprendizaje')
    print(df.groupby('fuente').completo.agg(['sum','size']))
    return df

def modelinputs(t):
    dates,start,count=np.unique(t.day.values,return_index=True,return_counts=True)
    assert (np.repeat(dates,count)==t.day.values).all()
    if len(dates)<20:return
    w=np.repeat(1/count,count)
    x=t[features].values
    y=t.delta.values
    cx=np.average(x,axis=0,weights=w)
    cy=np.average(y,weights=w)
    s=np.sqrt(np.average((x-cx)**2,axis=0,weights=w))
    s[s<1e-10]=1
    return start,count,w,(x-cx)/s,cy,w*(y-cy),cx,s

def compute(t,point,rng=None):
    px=point[features].values.astype(float)
    def ff(p,ix):
        if not p:return np.nan
        _,_,w,z,c,wy,mu,sd=p
        zz=z[:,ix]
        beta=np.linalg.solve(zz.T@(w[:,None]*zz)+20*np.eye(len(ix)),zz.T@wy)
        return np.round(c+((px[ix]-mu[ix])/sd[ix])@beta,4)
    base=ff(modelinputs(t),indices[0])
    p=modelinputs(t[t.completo])
    if not p or not point.completo:return np.array([base]*6),np.full((200,4),base)
    actual=np.array([base]+[ff(p,ix) for ix in indices])
    if rng is None:return actual,None
    start,count,w,z,c,wy,mu,sd=p
    B=200
    perms=np.tile(np.arange(len(z)),(B,1))
    for n in np.unique(count):
        ids=np.where(count==n)[0]
        slots=start[ids,None]+np.arange(n)
        perms[:,slots.ravel()]=slots[rng.random((B,len(ids))).argsort(1)].reshape(B,-1)
    assert np.allclose(w[perms],w)
    Z=np.concatenate([np.broadcast_to(z[:,:5],(B,len(z),5)),z[perms,5:]],axis=2)
    G=Z.transpose(0,2,1)@(w[None,:,None]*Z)
    v=Z.transpose(0,2,1)@wy
    null=[]
    for ix in indices[1:]:
        beta=np.linalg.solve(G[:,ix][:,:,ix]+20*np.eye(len(ix)),v[:,ix,None])[...,0]
        null.append(np.round(c+beta@((px[ix]-mu[ix])/sd[ix]),4))
    return actual,np.array(null).T
def validate(a,df,ex,rng):
    label='ex' if ex else 'all'
    cols=scores[6:] if ex else scores[:6]
    if ex:
        df=df[df.ticker!='NVDA']
        a=a[a.ticker!='NVDA']
    sub=df[df.fuente=='O'].set_index('day',drop=False)
    assert sub.index.is_unique and list(sub.index)==list(a[a.cut==1].dia)
    loo=np.full((len(a),6),np.nan)
    null=np.full((len(a),200,4),np.nan)
    for j,(_,r) in enumerate(a.iterrows()):
        if not r.cut:continue
        point=sub.loc[r.dia]
        assert point.ticker==r.ticker and point.H==r.Hnet and point.F==r.Fnet
        t=df[df.day<r.dia]
        pred,null[j]=compute(t,point,rng)
        np.testing.assert_allclose(pred,r[cols].values.astype(float),atol=1e-6,rtol=0)
        loo[j]=compute(t[t.ticker!=r.ticker],point)[0]
    print(label,'verificados',len(sub),'x 6')
    p=a[cols].to_numpy()
    hs=a.Hnet.to_numpy();vs=a.Vnet.to_numpy()
    paths=np.where(p<=0,vs[:,None],hs[:,None])
    rt=js('V10.qc.json')['runtimeStatistics']
    assert list(map(int,rt['P10'+label].split(',')))==[len(a),hs.sum(),vs.sum(),a.Wnet.sum(),*paths.sum(axis=0)]
    assert list(map(int,rt['risk'+label].split(',')))==[int(k) for row in paths.T for k in (row.min(),((row>0)&(vs<=0)&(hs>0)).sum())]
    assert np.array_equal(paths[:,0],a.Xnet if ex else a.Nnet)
    other=np.where(loo<=0,vs[:,None],hs[:,None])
    netnull=np.where(null<=0,vs[:,None,None],hs[:,None,None]).sum(axis=0)
    save(pd.DataFrame(netnull,columns=names[2:]),'permutaciones_'+label)
    save(pd.DataFrame(loo,index=a.index,columns=names).reset_index(),'pred_excluyendo_activo_'+label)
    return a,label,p,other,netnull
if __name__=='__main__':
    a=decode();df=assemble()
    rng=np.random.default_rng(101231)
    for ex in (False,True):validate(a,df,ex,rng)
