from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
p=Path('resultado')/tag;p.mkdir(exist_ok=True,parents=True)
ref=Path(r'D:\MatrixSpecialistV20_NVDA_20261230')/'resultado'/tag
rid=js(tag+'.id.json');qc=js(tag+'.qc.json');rt=qc['runtimeStatistics']
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert all(rid[k]==qc[k] for k in ['backtestId','projectId'])
assert rid['protocol']==sha('PROTOCOLO.md')=='06cec5ee79d0d000e4227884990dd2cdd6e5c9053cc5971b273e96762c8b5446'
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
def name(k):
    return {0:'H4 crudo',16:'+60',17:'Vender',18:'Todos crudos',19:'Todos residuos'}.get(k,'+'.join('H'+str(j+1) for j in range(4) if k&(1<<j)))
def pct(x,y):
    return 100*x/y if y else np.nan
def skill(x,y):
    return 100*(1-x/y) if y>1e-14 else np.nan
past=pd.read_csv(ref/'comparacion.csv')
rows=[]
for r in logs('Performance',40):
    i,k=r['entry'],r['mask']
    assert abs(r['net']-float(rt['Net '+str(int(i==6))+' '+str(k)]))<.001
    n,correct,loss,zero,now,hold=r.pop('forecast')
    assert n==now+hold
    rows.append(dict(**r,modelo=name(k),acierto=pct(r['wins'],r['n']),evaluables=int(n),precision=pct(correct,n),precision_vender=pct(now,n),precision_esperar=pct(hold,n),error_cuad=loss/n if n else np.nan,mejora_error_pct=skill(loss,zero)))
f=pd.DataFrame(rows)
assert len(f)==40 and not f.duplicated(['entry','mask']).any()
comb=[];contrib=[]
for i in (6,1):
    a=f[f.entry==i].set_index('mask').copy()
    base=a.loc[16]
    old=past[(past.entry==i)&(past['mask']==16)].iloc[0]
    for k in ['n','wins','net','worst','dd','stress']:
        assert np.isclose(old[k],base[k],atol=1.e-5),(i,k,old[k],base[k])
    assert (a.n==base.n).all() and (a.wins==base.wins+a.recover-a.sacrifice).all()
    assert np.allclose(a.net-base.net,a.saved+a.lost)
    assert a.loc[0,'evaluables']==a.loc[8,'evaluables']
    for k,label in ((16,'60'),(17,'vender'),(0,'crudo')):
        a['vs_'+label]=a.net-a.loc[k,'net']
        a['inf_'+label]=a.stress-a.loc[k,'stress']-a.width
    a['economia']=(a[['inf_60','inf_vender','inf_crudo','no_raw','no_best','no_now']].min(axis=1)>0)&(a.dd<=base.dd)
    comb.append(a.reset_index())
    for bit in [8,1,2,4]:
        for prev in range(1,16):
            if prev&bit:continue
            new=prev|bit
            contrib.append([i,name(bit),name(prev),name(new),a.loc[new,'net']-a.loc[prev,'net'],a.loc[new,'stress']-a.loc[prev,'stress']])
full=pd.concat(comb)
store_df(full,'comparacion')
store_df(pd.DataFrame(contrib,columns=['entrada','factor','antes','despues','delta','estres']),'aportes')
print('QC',rid['projectId'],rid['backtestId'],rt['nObs'],rt['Coverage'],rt['BlockedSlots'])
print(full.query('entry==6 or mask in [16,8]').loc[:,['entry','modelo','n','acierto','net','worst','dd','stress','early','evaluables','precision','mejora_error_pct']].round(2).to_string(index=False),flush=True)
stats=logs('IndicatorAudit',int(rt['Columns']))
annual=[];summary=[]
for key,cal,event,years,raw,errors in stats:
    row={'indicador':key,'tipo':'dinamico' if cal else 'entrada'}
    for label,data in [('ancla',cal),('retroceso',event)]:
        if not data:continue
        n,b,e,d,correct,better,better_now=data
        row['n_'+label]=int(n)
        row['mejora_'+label]=skill(e,b)
        row['contemporanea_'+label]=skill(d,b)
        row['acierto_'+label]=pct(correct,n)
    q=[]
    for year,n,b,e in years:
        sk=skill(e,b)
        annual.append((key,year,n,sk))
        if n and np.isfinite(sk):q.append(sk)
    row['anos']=len(q);row['anos_mejora']=sum(s>0 for s in q)
    for label,data in [('nivel',raw),('residuo',errors)]:
        n,c,e,b,act,delta,stress,helps,adds=data
        row.update({label+'_'+k:v for k,v in dict(n=int(n),precision=pct(c,n),mejora=skill(e,b),ventas=int(act),delta=delta,delta_x2=stress,ayuda=int(helps),ganado=adds).items()})
    summary.append(row)
g=pd.DataFrame(summary)
assert len(g)==g.indicador.nunique()==int(rt['Columns'])
store_df(g,'variables');store_df(pd.DataFrame(annual,columns=['indicador','anio','n','mejora_pct']),'anual')
store_df(pd.DataFrame(logs('TrainingCount',int(rt['Quarters'])),columns=['trimestre','anclas_previas','retrocesos_previos']),'ajustes')
print('audit',g.tipo.value_counts().to_dict(),full.economia.sum())
