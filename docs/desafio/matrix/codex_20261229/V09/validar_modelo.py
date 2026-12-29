from auditar import *
fnames=['mov15','mov5','prima5','horquilla','distancia']
def check_training(a):
    txt=read('V9.datos').split('#')[1]
    t=pd.DataFrame([s.split(',') for s in txt.split('|')],columns=['day','fuente','ticker',*fnames,'H','F','pronostico'])
    t.day=pd.to_datetime(t.day,format='%y%m%d').dt.strftime('%Y-%m-%d')
    assert not t.duplicated(['day','ticker']).any() and t.day.is_monotonic_increasing
    assert ((t.fuente=='W')==(t.day<'2024')).all()
    assert set(t.ticker[t.fuente=='W'])<={'SPY','QQQ','IWM'}
    t[fnames]=t[fnames].astype(float)/1e5
    t.H=t.H.astype(int);t.F=t.F.astype(int)
    t.pronostico=pd.to_numeric(t.pronostico.replace('-',np.nan))/1e4
    t['delta']=t.H-t.F
    t['year']=t.day.str[:4]
    rt=js('V9.qc.json')['runtimeStatistics']
    assert len(t)==int(rt['trained9']) and t.day.nunique()==int(rt['sessions9'])
    off=t[t.fuente=='O'].set_index('day')
    original=a[a.cut==1].set_index('dia')
    assert set(off.index)<=set(original.index)
    m=original.loc[off.index]
    assert (off.ticker==m.ticker).all() and (off.H==m.Hnet).all() and (off.F==m.Fnet).all()
    assert np.allclose(off.pronostico,m.ridge,equal_nan=True)
    t['dias_anteriores']=0
    # Independent ridge via augmented least squares with weighted daily contributions
    X=t[fnames].to_numpy()
    y=t.delta.to_numpy(float)
    syms=t.ticker.to_numpy()
    src=t.fuente.to_numpy()
    days=t.day.to_numpy()
    def ref(j,ix,ex=False,solo=False):
        u=np.arange(j)
        if ex:u=u[syms[u]!='NVDA']
        if solo:u=u[src[u]=='O']
        ds,ind,num=np.unique(days[u],return_inverse=True,return_counts=True)
        n=len(ds)
        if n<20:return np.full(len(ix),np.nan),np.nan,n
        assert ds[-1]<days[j]
        w=1/num[ind]
        prev=X[u]
        mean=np.average(prev,axis=0,weights=w)
        sd=np.sqrt(np.average((prev-mean)**2,axis=0,weights=w))
        sd[sd<1e-10]=1.
        mu=np.average(y[u],weights=w)
        z=(prev-mean)/sd
        coef=np.linalg.lstsq(np.vstack((z*np.sqrt(w[:,None]),np.sqrt(20)*np.eye(5))),np.r_[(y[u]-mu)*np.sqrt(w),np.zeros(5)],rcond=None)[0]
        return mu+((X[ix]-mean)/sd)@coef,mu,n
    for day,g in t[t.day>='2024'].groupby('day'):
        ix=g.index.to_numpy()
        j=ix[0]
        model,mean,n=ref(j,ix)
        t.loc[ix,'dias_anteriores']=n
        assert np.allclose(model,g.pronostico,atol=.000051,rtol=0,equal_nan=True),day
        if day in off.index:
            l=list(g.fuente).index('O')
            small,_,_=ref(j,ix,False,True)
            alt,base,_=ref(j,ix,True)
            alt_small,_,_=ref(j,ix,True,True)
            assert np.allclose([model[l],mean,small[l],alt[l],base,alt_small[l]],original.loc[day,scores].to_numpy(float),atol=.000051,rtol=0,equal_nan=True),day
    print('rows/days',len(t),t.day.nunique(),'counter', {k:v for k,v in rt.items() if k.startswith('n9')})
    print(t.groupby(['year','fuente']).agg(n=('day','size'),days=('day','nunique'),tickers=('ticker','nunique')).to_string())
    for name,group in [('calentamiento',t[t.fuente=='W']),('ampliada',t[t.fuente.isin(['A','B'])]),('oficial',t[t.fuente=='O']),('total',t)]:
        print(name,len(group),group.day.nunique(),group.ticker.nunique(),group.day.min(),group.day.max())
    print('training before first decision',t.loc[t.fuente=='O','dias_anteriores'].min())
    save(t,'aprendizaje')
    return t
if __name__=='__main__':check_training(decode())
