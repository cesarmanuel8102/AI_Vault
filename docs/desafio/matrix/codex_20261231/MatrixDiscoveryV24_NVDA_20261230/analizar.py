from reader import *
def get(k):return logs(k,json.loads(rt['Counts24'])[k])
f=pd.DataFrame(get('Money24'))
names=['espera5','V13-A','V22','efectivo','E2','E3','prior','global','minimo','V24','claseReal']
f['modelo']=names
f['acierto']=100*f.wins/f.n.replace(0,np.nan)
old=pd.read_csv(ref/'libros.csv').query('mode==0').set_index('politica')
assert f.i.tolist()==list(range(11))
for i,z in f.iterrows():
    assert abs(float(rt['P'+str(i)])-z.net)<.001
    if i<6:
        for k in ['n','wins','net','stress','dd','cost','worst']:
            assert np.isclose(z[k],old.loc[names[i],k],atol=.00001),(i,k)
assert np.allclose(f.matched+f.coverage,f.net-f.net[0])
f['vsEspera']=f.net-f.net[0]
f['deltaEspecialista']=f.net[9]-f.net
f['deltaEstres']=f.stress[9]-f.stress
store_df(f,'carteras')
g=pd.DataFrame(get('Brier24'))
def group(i):
    i=int(i)
    return {0:'prior',15:'global',16:'minimo',17:'V24'}.get(i,'+'.join(a for j,a in enumerate(['mercado','sector','accion','opcion']) if i&(1<<j)))
g['bloques']=g.j.map(group)
store_df(g,'prediccion')
z=pd.DataFrame([[*a[:-1],*a[-1]] for a in get('Class24')],columns=['admitida','clase','n','minutos','pico_pb','final_pb','rango','alza','alza_revertida','baja','baja_revertida'])
store_df(z,'trayectoria')
assert len(g)==36 and len(z)==10
for b in [0,1]:
    d=z[z.admitida==b];assert d.n.sum()==g[g.adm==b].n.iloc[0]
    assert np.allclose(d.n,d.iloc[:,6:].sum(axis=1))
print(tag,rt['Windows24'],rt['Bad24'])
print(f[['modelo','n','wins','net','acierto','worst','dd','stress','matched','coverage','lower','noBest']].round(2).to_string(index=False))
print(g.query('adm==1 and (j>=15 or j==0 or selected>0)').round(5).to_string(index=False))
print(z.query('admitida==1').round(2).to_string(index=False))

store_df(pd.DataFrame(get('Common24'),columns=['i','coinciden','netoComun','cobertura','enGanadoras','enResto','sacrifica','recupera']),'pares')
print(get('Band24'))
if tag=='DYN':
    for term in ['Money24','Class24','Brier24']:
        original=js('inicial/'+term+'.json')
        new=get(term)
        if term=='Brier24':
            for v in original+new:v.pop('lower')
        assert original==new,term
    print('REPLICA EXACTA salvo banda revisada')
