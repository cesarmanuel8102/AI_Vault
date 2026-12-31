from prep import *
from lote import a
rid=js('CHECK.id.json')
qc=js('CHECK.qc.json')
assert qc['completed'] and qc['progress']==1 and qc['statistics']['Total Orders']=='0'
assert rid['sha256']==sha('CHECK.py') and all(sha(k)==v for k,v in rid['modules'].items())
assert rid['protocol']==sha('PROTOCOLO.md')==sha('../PROTOCOLO.md')
assert all(rid[k]==qc[k] for k in ['projectId','backtestId'])
rt=qc['runtimeStatistics']
print(qc['backtestId'],{k:rt[k] for k in ['nObs','NewSessions','NewSlots','NewAccepted']})
for term in ['Replication','Extension']:
    if term=='Extension' and not int(rt['NewAccepted']):continue
    dest=Path(term+'.json')
    if not dest.exists():
        logs=a.post('backtests/read/log',dict(projectId=rid['projectId'],backtestId=rid['backtestId'],query=term+' ',start=0,end=80))
        q=[json.loads(u.split(term+' ',1)[1]) for u in logs['logs'] if term+' {' in u]
        assert len(q)==36
        dest.write_text(json.dumps(q),encoding='utf8')
    q=js(dest)
    if term=='Replication':
        rows=js('../resultado/DYN/Performance.json')
        assert q==rows,[(x,y) for x,y in zip(q,rows) if x!=y][:1]
        print('36 replications matched')
    else:print([x for x in q if x['mask'] in (9,16)])
import pandas as pd
f=Path('Diagnostic.json')
if not f.exists():
    logs=a.post('backtests/read/log',dict(projectId=rid['projectId'],backtestId=rid['backtestId'],query='Diagnostic ',start=0,end=50))
    q=[json.loads(u.split('Diagnostic ',1)[1]) for u in logs['logs'] if 'Diagnostic [' in u]
    assert len(q)==4
    f.write_text(json.dumps(q),encoding='utf8')
rows=[]
for i,rec in js(f):
    for k,h in enumerate(rec):
        rows.append(dict(instrumento=['Todas','call','put','strangle'][i],modelo=['Base temporal','H1','H2','H3','H4','H1+H4','H3+H4'][k],observaciones=h[0],pico_en_siguientes_5=h[1],pico_en_ultimos_5_o_actual=h[2],primera_senal=h[3],primera_previa=h[4],primera_cerca_o_tras=h[5]))
d=pd.DataFrame(rows)
assert (d[d.instrumento=='Todas'].iloc[:,2:].values==sum(d[d.instrumento==ins].iloc[:,2:].values for ins in ['call','put','strangle'])).all()
d.to_csv('../resultado/avisos.csv',index=False)
print(d.head(7).to_string(index=False))
