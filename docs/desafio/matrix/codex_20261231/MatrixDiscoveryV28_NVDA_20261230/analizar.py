from reader import *
def get(k):return logs(k,json.loads(rt['Counts28'])[k])
cnt=get('Count28')[0];print(tag,rid['projectId'],rid['backtestId'],cnt)
v=pd.DataFrame(get('Money28'));z=pd.DataFrame(get('Pair28'))
assert len(v)==35 and len(z)==56 and v.i.nunique()==35
names=['puente']+['+'.join('H'+str(j+1) for j in range(4) if i&(1<<j)) for i in range(1,16)]
names+=['V27 H1','V27 H1+H2','efectivo']+['Una '+k for k in names]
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
    if row.k!=17:assert a.n==b.n and a.cost==b.cost and row.coverage==0
e=pd.DataFrame(get('Err28'));e['tag']=tag
h=pd.DataFrame(get('Matched28'),columns='i n states local errA errB'.split());h['tag']=tag
for f,k in [(v,'carteras'),(z,'pares'),(h,'pareado'),(e,'error')]:store_df(f,k)
print(v.iloc[[16,17,0,1,8,9,2,4,15,34]][['modelo','n','wins','net','stress','worst','dd','exits']].round(2).to_string(index=False))

