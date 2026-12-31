from lote import *
m=read(Path('V7R.id.json'))
q=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query='ALTNV ',start=0,end=100))
p={int(t.split('ALTNV ')[1][:4]):t.split('ALTNV ')[1][5:] for t in q['logs']}
print(len(p), sorted(p),len(p[max(p)]))
s=''.join(p[j] for j in sorted(p))
Path('V7R.partial').write_text(s,encoding='utf8')
i=1
for j,e in enumerate(json.loads(Path('V7R.datos').read_text())[-1]):
    try:c,i=json.JSONDecoder().raw_decode(s,i);i+=1
    except Exception:print(j,e[:3]);break

