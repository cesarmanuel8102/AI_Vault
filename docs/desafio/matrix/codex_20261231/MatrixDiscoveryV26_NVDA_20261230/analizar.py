from reader import *
def get(k):return logs(k,json.loads(rt['Counts26'])[k])
cnt=get('Count26')[0];print(tag,rid['projectId'],rid['backtestId'],cnt)
v=pd.DataFrame(get('Money26'));z=pd.DataFrame(get('Pair26'))
assert len(v)==20 and len(z)==36 and v.i.nunique()==20
names=['espera5']+['+'.join('H'+str(j+1) for j in range(4) if i&(1<<j)) for i in range(1,16)]+['V24','V25','H4 sin modelo','efectivo']
v['modelo']=v.i.map(dict(enumerate(names)));v['tag']=tag;z['tag']=tag
v['acierto']=100*v.wins/v.n.replace(0,np.nan)
ref25=pd.read_csv(ref/'carteras.csv')
for i,k in [(0,0),(16,1),(17,5)]:
    a=v[v.i==i].iloc[0];b=ref25[(ref25.g==1)&(ref25.i==k)].iloc[0]
    for field in ['n','wins','net','stress','worst','dd','late','cost']:
        assert np.isclose(a[field],b[field],atol=1.e-6),(i,field,a[field],b[field])
for row in z.itertuples():
    a,b=[v[v.i==i].iloc[0] for i in (row.i,row.k)]
    assert np.allclose([row.base,row.stress,row.base],[a.net-b.net,a.stress-b.stress,row.common+row.coverage])
    if row.i-row.k==4 and row.i<16:
        assert a.n<=b.n and np.isclose(row.base,row.lossSaved-row.gainsLost)
    if row.i-row.k==8 and row.i<16:assert a.n==b.n and a.cost==b.cost
    if row.i-row.k==2 and row.i<16 and not int(row.i)&4:assert np.isclose(row.common,row.premium)
for f,k in [(v,'carteras'),(z,'pares')]:store_df(f,k)
print(v[['modelo','n','wins','net','stress','worst','dd','early','veto','exits']].round(2).to_string(index=False))

