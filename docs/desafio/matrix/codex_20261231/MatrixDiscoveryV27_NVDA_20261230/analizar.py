from reader import *
def get(k):return logs(k,json.loads(rt['Counts27'])[k])
cnt=get('Count27')[0];print(tag,rid['projectId'],rid['backtestId'],cnt)
v=pd.DataFrame(get('Money27'));z=pd.DataFrame(get('Pair27'))
assert len(v)==21 and len(z)==37 and v.i.nunique()==21
names=['V26-14']+['+'.join('H'+str(j+1) for j in range(4) if i&(1<<j)) for i in range(1,16)]+['V26-15','espera5','sin veto','media conjunta','efectivo']
v['modelo']=v.i.map(dict(enumerate(names)));v['tag']=tag;z['tag']=tag
v['acierto']=100*v.wins/v.n.replace(0,np.nan)
ref26=pd.read_csv(ref/'carteras.csv')
for i,k in [(0,14),(16,15),(17,0),(18,10)]:
    a=v[v.i==i].iloc[0];b=ref26[ref26.i==k].iloc[0]
    for field in ['n','wins','net','stress','worst','dd','late','cost','exits']:
        assert np.isclose(a[field],b[field],atol=1.e-6),(i,field,a[field],b[field])
for row in z.itertuples():
    a,b=[v[v.i==i].iloc[0] for i in (row.i,row.k)]
    assert np.allclose([row.base,row.stress,row.base,row.base],[a.net-b.net,a.stress-b.stress,row.common+row.coverage,row.protected-row.sacrificed])
    if row.i-row.k in [4,8]:assert a.n==b.n and a.cost==b.cost
    if row.i-row.k==1:assert a.n<=b.n and np.isclose(row.base,row.lossSaved-row.gainsLost)
    if row.i-row.k==2:assert a.n>=b.n and row.common==0
h=pd.DataFrame(get('Support27'),columns='q reg nReg nVeto ventanas filtro vetoReal vetos soporte rescate compra estados comunes'.split());h['tag']=tag
e=pd.DataFrame(get('Err27')+[[2]+get('Open27')[0]],columns='g n estados errorBase errorH3'.split());e['tag']=tag
assert h.ventanas.sum()==cnt['admitted']
assert h.compra.sum()==v.n.iloc[2]-v.n.iloc[0]
assert h.vetoReal.sum()==v.n.iloc[0]-v.n.iloc[1]
assert h.comunes.sum()==e.estados.iloc[2]
for f,k in [(v,'carteras'),(z,'pares'),(h,'soporte'),(e,'error')]:store_df(f,k)
print(v.iloc[[0,4,8,12,1,2,15,16,17]][['modelo','n','wins','net','stress','worst','dd','exits']].round(2).to_string(index=False))
print(h.sum(numeric_only=True).iloc[4:].to_dict())

