from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
p=Path('resultado')/tag;p.mkdir(exist_ok=True,parents=True)
ref=Path(r'D:\MatrixSpecialistV22_NVDA_20261230')/'resultado'/tag
rid=js(tag+'.id.json');qc=js(tag+'.qc.json');rt=qc['runtimeStatistics']
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert all(rid[k]==qc[k] for k in ['backtestId','projectId'])
assert rid['protocol']==sha('PROTOCOLO.md')=='22eb4ff9d46ef891d290030ae8b3b92f8ea41eacf4280017ea11a275d0ac3e0f'
assert rid['sha256']==sha(tag+'.py') and all(sha(k)==v for k,v in rid['modules'].items())
assert rid['modules']==js('DYN.id.json')['modules']
def logs(term,n):
    file=p/(term+'.json')
    if not file.exists():
        from lote import a
        rows=[]
        for i in range(0,n,80):
            r=a.post('backtests/read/log',dict(projectId=rid['projectId'],backtestId=rid['backtestId'],query=term+' ',start=i,end=min(i+80,n)))
            assert int(r['length'])==n,(term,r['length'],n)
            rows.extend(json.loads(t.split(term+' ',1)[1]) for t in r['logs'])
        assert len(rows)==n,(len(rows),n)
        file.write_text(json.dumps(rows),encoding='utf8')
    assert len(js(file))==n
    return js(file)
def store_df(f,k):
    f.to_csv(p/(k+'.csv'),index=False,float_format='%.10g',encoding='utf-8-sig')
from mf_signals_discover import LABELS
def get(k):return logs(k,json.loads(rt['Counts23'])[k])
f=pd.DataFrame(get('Book23'))
f['politica']=f.j.map(lambda x:LABELS[int(x)])
assert len(f)==20 and not f.duplicated(['mode','j']).any()
f['acierto']=100*f.wins/f.n.replace(0,np.nan)
f['porVentana']=f.net/f.total
f['primaMedia']=f.cost/f.n.replace(0,np.nan)
old=pd.read_csv(ref/'carteras.csv').set_index('modelo')
for mode,a in f.groupby('mode'):
    a=a.set_index('j')
    assert a.total.nunique()==1 and (a.n<=a.total).all() and (a.maxcost<=1000).all()
    assert np.allclose(a.net+a.regret,a.loc[8].net)
    assert np.allclose(a.net-a.loc[0].net,a.matched+a.coverage)
    assert a.loc[9].net>=a.loc[8].net and a.loc[8].worst>=0
    if not mode:
        for j,n in enumerate(['espera5','V13-A','R-IES']):
            for col in ('n','net','stress','wins','worst','dd','cost'):
                assert np.isclose(a.loc[j,col],old.loc[n,col],atol=.000001),(j,col,a.loc[j,col],old.loc[n,col])
        for j in range(10):assert abs(float(rt['P'+str(j)])-a.loc[j].net)<1e-5
    for j in [0,1,2,5]:
        f.loc[f['mode']==mode,'vs_'+LABELS[j]]=a.net.to_numpy()-a.loc[j].net
f.loc[f.j.isin([6,8,9]),['lower','drop']]=np.nan
store_df(f,'libros')
n=pd.DataFrame(get('Null23'),columns=['mode','dias','oraculo','mediaNula','p025','p975','pSuperior'])
store_df(n,'azar')
rows=[]
for mode,num,corrected,obs,(mse,hit,mae) in get('Score23'):
    for j,name in enumerate(['directo','E2','E3']):
        rows.append([mode,name,num,corrected,obs,mse[j],np.sqrt(mse[j]),100*hit[j],mae[j],100*(1-mse[j]/mse[1]) if mse[1] else np.nan])
g=pd.DataFrame(rows,columns=['mode','modelo','ventanas','ajustados','candidatos','mse','rmse','acierto','mae','mejoraE2'])
store_df(g,'pronostico')
print('QC',tag,qc['projectId'],qc['backtestId'],rt['Windows23'])
print(f.query('mode==0')[['politica','n','wins','acierto','net','stress','worst','dd','orders','lower','drop']].round(2).to_string(index=False))
print('ult. año',f.query('mode==1').net.tolist())
print(n.iloc[0].round(3).tolist())
print(g.query("mode==0").round(2).to_string(index=False))

