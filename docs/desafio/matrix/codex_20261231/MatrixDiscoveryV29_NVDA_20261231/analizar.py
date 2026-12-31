from reader import *
def get(k):return logs(k,json.loads(rt['Counts29'])[k])
print(tag,rid['projectId'],rid['backtestId'],get('Count29'),get('Interest29'))
v=pd.DataFrame(get('Money29'));z=pd.DataFrame(get('Pair29'))
assert len(v)==38 and len(z)==57 and v.i.nunique()==38
names=['núcleo']+['+'.join('H'+str(j+1) for j in range(4) if i&(1<<j)) for i in range(1,16)]
names+=['V27 H1','V27 H1+H2','retardo inverso','H3 plazo','H3 plazo OI','efectivo','','']+['Rescate '+k for k in names]
v['modelo']=v.i.map(dict(enumerate(names)));v['tag']=tag;z['tag']=tag
v['acierto']=100*v.wins/v.n.replace(0,np.nan)
ref27=pd.read_csv(ref/'carteras.csv')
for i,k in [(16,1),(17,3)]:
    a=v[v.i==i].iloc[0];b=ref27[ref27.i==k].iloc[0]
    for field in ['n','wins','net','stress','worst','dd','late','cost','exits']:
        assert np.isclose(a[field],b[field],atol=1.e-6),(i,field,a[field],b[field])
for row in z.itertuples():
    a,b=[v[v.i==i].iloc[0] for i in (row.i,row.k)]
    assert np.allclose([row.base,row.stress,row.base,row.base],[a.net-b.net,a.stress-b.stress,row.common+row.coverage,row.protected-row.sacrificed])
    assert row.common==0
    if row.k in (16,17):assert a.n<=b.n and a.wins<=b.wins and np.isclose(row.base,row.lossSaved-row.gainsLost)
e=pd.DataFrame(get('Skill29'));e['tag']=tag
h=pd.DataFrame(get('Audit29'),columns='ty e admitida n core presion lider superficie volumen inverso plazo coreInv OI'.split());h['tag']=tag
assert h.n.sum()==get('Count29')[0]['broad']-get('Count29')[0].get('unresolvedBroad',0)
assert (e.full<=e.ready).all() and (e.ready<=e.eligible).all()
for f,k in [(v,'carteras'),(z,'pares'),(h,'cobertura'),(e,'error')]:store_df(f,k)
print(v[v.i.isin([16,17,0,2,8,10,1,4,15,19,20,39])][['modelo','n','wins','net','stress','worst','dd']].round(2).to_string(index=False))
print(e[e.i.isin([0,2,8,15,19,20])][['i','eligible','full','blocked','common']].to_string(index=False))
