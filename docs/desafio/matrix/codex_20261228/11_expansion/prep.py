from pathlib import Path
import json,hashlib,csv,re
def read(x):return Path(x).read_text(encoding='utf-8-sig')
def js(x):return json.loads(read(x))
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def write(k,s):
    compile(s,k+'.py','exec')
    p=Path(k+'.py')
    if p.with_suffix('.id.json').exists():assert read(p)==s
    else:p.write_text(s,encoding='utf8')
    print(k,len(s),sha(p))
def prior():
    ref=js('ref/SCAN.id.json')
    assert sha('ref/SCAN.py')==ref['sha256'] and all(sha(f)==h for f,h in ref['modules'].items())
    return [r for r in csv.DictReader(read('ref/operaciones.csv').splitlines()) if r['arm']=='SCAN']
if __name__=='__main__':
    cases=[]
    for r in prior():
        h,m=map(int,r['salida'].split(':'))
        t=re.search(r'(\d{6})([PC])(\d{8})$',r['contrato'])
        assert r['dia'].replace('-','')[2:]==t[1] and h*60+m>632
        cases.append((r['dia'],int(r['i']),r['ticker'],t[2],int(t[3]),h*60+m))
    assert len(cases)==148
    write('AUD',read('control.in').replace('__CASES__',repr(cases)))

