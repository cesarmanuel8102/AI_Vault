from prep import *
import numpy as np,pandas as pd,sys
tag=sys.argv[1]
p=Path('resultado')/tag;p.mkdir(exist_ok=True,parents=True)
ref=Path(r'D:\MatrixSpecialistV21_NVDA_20261230')/'resultado'/tag
rid=js(tag+'.id.json');qc=js(tag+'.qc.json');rt=qc['runtimeStatistics']
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert all(rid[k]==qc[k] for k in ['backtestId','projectId'])
assert rid['protocol']==sha('PROTOCOLO.md')=='a985e4b059c1213dbbcc0114c23e153f9a8a96fb50d567f604e51810405570c6'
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
from mf_signals_joint import POL,TASK,MODE,F,D
ct=json.loads(rt['Counts22'])
def get(k):return logs(k,ct[k])
def nm(k,b):
    return ['espera5','V13-A'][b] if k<0 else MODE[k]+'-'+''.join(v for a,v in enumerate('IES') if b&(1<<a))
def pct(x,y):return 100*x/y if y else np.nan
book=get('Books22')
wd=float(rt['Width22'])
assert len(book)==len(POL)==30
ps=pd.read_csv(ref/'comparacion.csv')
for i,r in enumerate(book):
    k,b=(int(r[z]) for z in ['k','b'])
    assert POL[i]==(k,b)
    assert abs(float(rt['P'+str(i)])-r['net'])<.001
    assert r['maxcost']<=1000
    r['modelo']=nm(k,b)
    r['acierto']=pct(r['wins'],r['n'])
    r['retornoPrima']=pct(r['net'],r['cost'])
    r['promPrima']=r['cost']/r['n'] if r['n'] else np.nan
    r['low']=r['net']-r['high']
    r['lowN']=r['n']-r['highN']
    r['vs6']=r['net']-book[0]['net']
    assert abs(r['matched']+r['coverage']-r['vs6'])<.0001
    r['vs1']=r['net']-book[1]['net']
    av=r.pop('avail')
    assert sum(av)==int(rt['nObs'])
    for col,val in zip(('ninguna','solo1','solo6','ambas'),av):r[col]=int(val)
    if k<0:
        old=ps[(ps.entry==(1 if b else 6))&(ps['mask']==16)].iloc[0]
        for z in ['n','wins','net','worst','dd','stress']:
            assert np.isclose(old[z],r[z],atol=.00001),(z,r[z],old[z])
    else:
        drop=r.pop('nobest')
        for name,idx,x in zip(['6','1','A','X'],[0,1,POL.index((1,b)),POL.index((2,b))],drop):
            z=book[idx]
            r['delta'+name]=r['net']-z['net']
            r['estres'+name]=r['stress']-z['stress']
            r['limInf'+name]=r['estres'+name]-wd
            r['sinDia'+name]=x
f=pd.DataFrame(book)
store_df(f,'carteras')
interval={int(x[0]):x[1:] for x in get('CI22')}
results=[]
for k,lab,n,windows,mse,accuracy,rate,mae in get('Pred22'):
    k=int(k)
    for i,model in enumerate(MODE):
        lo=hi=np.nan
        if i==3 and lab==1 and k in interval:
            v,h=interval[k];lo=v-h;hi=v+h
        results.append(dict(tarea=TASK[k],muestra=['amplia','admitida','estable','expansion'][int(lab)],modelo=model,n=n,ventanas=windows,
            tasaPos=rate,acierto=accuracy[i],deltaPP=accuracy[i]-accuracy[1],mse=mse[i],mae=mae[i],rmse=np.sqrt(mse[i]),
            mejoraVsM=pct(mse[0]-mse[i],mse[0]),mejoraVsA=pct(mse[1]-mse[i],mse[1]),mejoraVsX=pct(mse[2]-mse[i],mse[2]),
            infA=lo,supA=hi))
g=pd.DataFrame(results);store_df(g,'prediccion')
effects=[]
for k,idx,j,n,median,sig,last in get('Weights22'):
    for x,a,b,c in zip(D,median,sig,last):
        effects.append(dict(tarea=TASK[int(k)],condicion=(['estable','expansion'] if idx==3 else F)[int(j)],indicador=x,ajustes=n,mediana=a,fraccionPos=b,ultimo=c))
store_df(pd.DataFrame(effects),'pesos')
from itertools import permutations
ds=[]
for k in range(4):
    def val(b,key):
        return book[POL.index((k,b)) if b else 0][key]
    for z in ['net','stress']:
        cum=0
        for bit,pol in zip([1,2,4],'IES'):
            m={b:val(b|bit,z)-val(b,z) for b in range(8) if not (b&bit)}
            phi=np.mean([m[sum(v[:v.index(bit)])] for v in permutations((1,2,4))])
            ds.append([MODE[k],z,pol,m[0],m[7-bit],phi,min(m.values()),max(m.values())])
            cum+=phi
        assert abs(cum-val(7,z)+val(0,z))<.001
store_df(pd.DataFrame(ds,columns=['modelo','metrica','decision','solo','ultimo','aporteMedio','minimo','maximo']),'desglose')
print('QC',tag,qc['projectId'],rid['backtestId'],rt['Windows22'],rt['BlockedSlots'],wd)
print(f[f.modelo.isin(['espera5','V13-A','A-IES','X-IES','M-IES'])|f.k.eq(3)][['modelo','n','acierto','net','worst','dd','stress','switch','one','early','matched','coverage']].round(2).to_string(index=False))
print(g.query("muestra=='admitida' and modelo=='R'")[['tarea','ventanas','acierto','deltaPP','mejoraVsM','mejoraVsA','mejoraVsX','infA','supA']].round(2).to_string(index=False))

pairs=[]
for j,(k,b) in enumerate(POL):
    if k<0:continue
    for decision,bit in zip('IES',[1,2,4]):
        if not b&bit:continue
        prev=POL.index((k,b-bit)) if b!=bit else 0
        prevRow=book[prev];nextRow=book[j]
        if bit==4:
            assert all(nextRow[col]==prevRow[col] for col in ['cost','switch','one','n','common','ninguna','solo1','solo6','ambas'])
        if bit==2:
            assert all(nextRow[col]==prevRow[col] for col in ['switch','ninguna','solo1','solo6','ambas'])
        main=int(rt['nObs'])
        low=max(0,int(nextRow['n']+prevRow['n'])-main)
        high=min(int(nextRow['n']),int(prevRow['n']))
        if bit==4: low=high
        if bit==2: low=high=nextRow['ambas'] # adjust below for chosen +6 among solo6
        if bit==2:
            low=max(low,prevRow['n']-nextRow['one'],nextRow['n']-nextRow['solo1'])
            high=min(prevRow['n'],nextRow['n'])
        if not b-bit:low=high=nextRow['common']
        assert low<=high
        pairs.append(dict(antes=prevRow['modelo'],despues=nextRow['modelo'],decision=decision,
            delta=nextRow['net']-prevRow['net'],deltaEstres=nextRow['stress']-prevRow['stress'],
            nPre=prevRow['n'],nPost=nextRow['n'],comunesMin=low,comunesMax=high,
            deltaDD=nextRow['dd']-prevRow['dd'],deltaWins=nextRow['wins']-prevRow['wins']))
store_df(pd.DataFrame(pairs),'efectos')
for col in ('n','net','cost','switch','one','early','stress'):
    assert np.isfinite(f[col]).all()
assert len(g.query("tarea=='NVDA' and muestra=='admitida'"))==8

