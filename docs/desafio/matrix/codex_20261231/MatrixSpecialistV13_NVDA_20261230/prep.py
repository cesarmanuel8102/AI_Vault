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
