from pathlib import Path
import hashlib,csv,json
root=Path(__file__).resolve().parent
def read(f):return (root/f).read_text(encoding='utf-8-sig')
def rows(f):
    with (root/f).open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
def digest(f):return hashlib.sha256((root/f).read_bytes()).hexdigest()
def require(ok,name):
    if not ok:raise ValueError(name)
for line in read('SHA256.txt').splitlines():
    h,name=line.split('  ',1)
    require(h==digest(name),name)
links=rows('QC.csv')
for line in links:
    path=Path(line['etapa'])/line['recibo']
    receipt=json.loads(read(path))
    require(line['url'].endswith('/'+str(receipt['projectId'])+'/'+receipt['backtestId']),path)
    if line['estado']=='incidencia':continue
    source=path.with_name(path.name.split('.')[0]+'.py')
    require(digest(source)==line['sha256_algoritmo'],source)
    for module,h in receipt.get('modules',{}).items():require(digest(path.parent/module)==h,module)
r='12_rechazos/resultado/'
samples=rows(r+'casos_2217.csv')
require(len(samples)==len({(x['i'],x['ticker']) for x in samples})==2217,'2217')
reps=[x for x in rows(r+'alternativas.csv') if x['representante']=='True']
require(len(reps)==706,'propuestas')
ready=rows(r+'revalidaciones.csv')
require(len(ready)==582 and len({x['dia'] for x in ready})==241,'revalidacion')
def key(x):return x['dia'],x['ticker'],x['tipo'],float(x['neto'])
require({key(x) for x in reps if x['admisible']=='True'}=={key(x) for x in ready},'identidad')
ops=rows(r+'operaciones.csv')
def common(x):return key(x)+(x['entrada'],x['salida'],x['contrato'])
control={common(x) for x in ops if x['brazo']=='AMP'}
require(len(control)==55,'control')
def check(s,book):
    tag=s['brazo']
    if tag=='CASH':return
    t=[x for x in book if x['brazo']==tag]
    require(len(t)==int(s['n'])==len(set(x['dia'] for x in t)),tag)
    require(control=={common(x) for x in t if x['nueva']=='False'},tag)
    require({key(x) for x in t if x['nueva']=='True'}<={key(x) for x in ready},tag)
    for field in ('neto','estres'):require(sum(float(x[field]) for x in t)==float(s[field]),tag)
    require(min(float(x['neto']) for x in t)==float(s['peor']),tag)
    require(all(abs(float(x['medio'])-float(x['cruce'])-2-float(x['neto']))<1e-6 for x in t),tag)
    print(tag,len(t),s['neto'],s['peor'])
for s in rows(r+'cuentas.csv'):check(s,ops)
u='13_transferencia/resultado/'
if (root/u/'economia.csv').exists():
    for s in rows(u+'economia.csv'):check(s,rows(u+'cartera.csv'))
print('OK',len(links),'referencias QC')
