from prep import *
import sys,pandas as pd,numpy as np
tag=sys.argv[1];p=Path('resultado')/tag;p.mkdir(exist_ok=True,parents=True)
ref=Path(r'D:\MatrixSpecialistV19Estado_NVDA_20261230')/'resultado'/tag
rid=js(tag+'.id.json');qc=js(tag+'.qc.json');rt=qc['runtimeStatistics']
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert all(rid[k]==qc[k] for k in ['backtestId','projectId'])
assert rid['protocol']==sha('PROTOCOLO.md')=='295e917b6c137606a7d736977243021afa7d89186ab41f1bf2d4a6805401d7b7'
assert rid['sha256']==sha(tag+'.py') and all(sha(k)==v for k,v in rid['modules'].items())
assert rid['modules']==js('DYN.id.json')['modules']
def logs(term):
    file=p/(term+'.json')
    if not file.exists():
        from lote import a
        r=a.post('backtests/read/log',dict(projectId=rid['projectId'],backtestId=rid['backtestId'],query=term+' ',start=0,end=80))
        rows=[json.loads(st.split(term+' ',1)[1]) for st in r['logs'] if term+' ' in st and st.split(term+' ',1)[1][0] in '[{']
        assert len(rows)==(36 if term=='Performance' else 9),(term,len(rows),r['length'])
        file.write_text(json.dumps(rows),encoding='utf8')
    return js(file)
tab=pd.DataFrame(logs('Performance'))
assert len(tab)==36 and not tab.duplicated(['entry','mask']).any()
sig=pd.DataFrame(logs('SignalCounts'),columns=['tipo','minutos_vs_pico','n','H1','H2','H3','base'])
sig.tipo=sig.tipo.map({1:'call',2:'put',4:'strangle'})
sig.sort_values(['tipo','minutos_vs_pico']).to_csv(p/'picos.csv',index=False)
tab['modelo']=tab['mask'].map(lambda m:{0:'Base',16:'Fija60',17:'Fija90'}.get(m,'+'.join('H'+str(j+1) for j in range(4) if m&(1<<j))))
tab['acierto']=100*tab.wins/tab.n
old=pd.read_csv(ref/'comparacion.csv')
def same(a,b,c):assert np.isclose(a,b,atol=1e-5),(a,b,c)
parts=[];marg=[]
for i in [1,6]:
    past=old[old.compra=='Compra'+str(i)].set_index('modelo')
    t=tab[tab.entry==i].set_index('mask')
    for k in (16,17):
        row=t.loc[k];model=row.modelo
        for x,y in [('n','n'),('wins','ganadoras'),('net','neto'),('dd','dd'),('worst','peor'),('stress','estres')]:
            same(row[x],past.loc[model,y],(i,model,x))
    for k,r in t.iterrows():
        same(r.net,float(rt['Profit '+str(i)+' '+str(k)]),k)
        same(r.n,t.loc[16,'n'],k)
        same(r.saved+r.lost,r.net-t.loc[16,'net'],k)
        same(r.earlygain+r.lategain,r.net-t.loc[16,'net'],k)
        same(r.wins,t.loc[16,'wins']+r.recover-r.sacrifice,k)
    for j in range(4):
        for k in range(16):
            if k&1<<j:continue
            u=k+(1<<j)
            marg.append(dict(entry=i,hipotesis='H'+str(j+1),desde=t.loc[k,'modelo'],hasta=t.loc[u,'modelo'],efecto=t.loc[u,'net']-t.loc[k,'net'],estres=t.loc[u,'stress']-t.loc[k,'stress']))
    for k in (16,17):
        t['dif'+str(60 if k==16 else 90)]=t.net-t.loc[k,'net']
        t['inferior'+str(60 if k==16 else 90)]=t.stress-t.loc[k,'stress']-t.width
    t['dif19']=t.net-past.loc['H1+H3','neto']
    t['pasa']=(t.index<16)&(t.inferior60>0)&(t.inferior90>0)&(t.no_best>0)&(t.dd<=min(t.loc[16,'dd'],t.loc[17,'dd']))
    parts.append(t.reset_index())
f=pd.concat(parts)
f.to_csv(p/'comparacion.csv',index=False,float_format='%.9g')
pd.DataFrame(marg).to_csv(p/'marginal.csv',index=False)
print('OK',tag,rt['nObs'],rt['DelayedExits'],rid['projectId'],rid['backtestId'],'PASS',f.pasa.sum())
print(f[(f.entry==6)|((f.entry==1)&(f['mask'].isin([9,16])))][['entry','modelo','n','acierto','net','worst','dd','stress','early','saved','lost','recover','sacrifice']].round(2).to_string(index=False))
