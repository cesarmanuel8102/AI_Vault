from lote import a,read,Path
for tag in ('CINTA','E40'):
 p=Path(tag+'.id.json')
 if not p.exists():continue
 m=read(p)
 q=read(Path(tag+'.qc.json')) if Path(tag+'.qc.json').exists() else a.get('backtests/read',{k:m[k] for k in ('projectId','backtestId')})['backtest']
 print(tag,q['projectId'],q['backtestId'],q['status'],q['progress'],q.get('error'),q.get('runtimeStatistics',{}).get('LastDay'))

