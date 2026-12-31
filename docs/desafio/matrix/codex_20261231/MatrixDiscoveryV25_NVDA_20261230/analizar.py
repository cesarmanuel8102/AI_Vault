from reader import *
def get(k):return logs(k,json.loads(rt["Counts25"])[k])
print(tag,rid['projectId'],rid['backtestId'],get('Windows25'))
names=['espera5','V24','frecuencia','NVDA','estatica','V25','origen','solo5']
v=pd.DataFrame(get('Money25'))
v['modelo']=v.i.map(dict(enumerate(names)))
v['acierto']=100*v.wins/v.n.replace(0,np.nan)
v['tag']=tag
ref24=pd.read_csv(ref/'carteras.csv')
for i,k in [(0,0),(1,9)]:
    a=v[(v.g==1)&(v.i==i)].iloc[0]
    b=ref24[ref24.i==k].iloc[0]
    for z in ['n','wins','net','stress','worst','dd','late','cost']:
        assert np.isclose(a[z],b[z],atol=1e-6),(tag,z,a[z],b[z])
for i in range(8):
    a=v[v.i==i].set_index('g')
    for z in ['n','wins','net','stress','cost']:assert np.isclose(a.loc[2,z],a.loc[1,z]+a.loc[0,z])
store_df(v,'carteras')
print(v[v.g==1][['modelo','n','wins','net','stress','worst','dd']].to_string(index=False))
s=pd.DataFrame(get('Skill25'))
s['modelo']=s.i.map(dict(enumerate(names[2:6])))
s['tag']=tag
s['recall']=s.tp/s.events.replace(0,np.nan)
s['prevalencia']=s.events/s.n
store_df(s,'prediccion')
print(s[(s.g==1)&(s.m<0)][['modelo','n','events','brier','lower','ap','tp','fp']].to_string(index=False))
t=pd.DataFrame(get('Time25'),columns='g minuto elegidas compras neto espera5 estatica solo5'.split())
t['tag']=tag
for g in [0,1,2]:
    assert np.isclose(t[t.g==g].neto.sum(),v[(v.g==g)&(v.i==5)].net.iloc[0])
store_df(t,'tiempo')
if 'Coef25' in json.loads(rt['Counts25']):
    cols='r5 r15 r15prev rv15 vol vwap avance absoluto qqq smh spread presion put doble admitida'.split()
    store_df(pd.DataFrame([[tag,m,n,k,x,y] for m,n,a,b in get('Coef25') for k,x,y in zip(cols,a,b)],columns=['tag','m','n','variable','beta','absbeta']),'pesos')
aa=[]
for key,n,row in get('Sel25'):
    aa.append([tag,len(key),key[-1],'-'.join(map(str,map(int,key[:-1]))),n,*row])
f=pd.DataFrame(aa,columns='tag nivel g grupo n cruces pico demora duracion prima spread usd1 usd6 ejec1 ejec6'.split())
assert f[f.nivel==1].n.sum()==get('Windows25')[0]['labels']
store_df(f,'seleccion')

get('Cal25')
