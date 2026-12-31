from pathlib import Path
import re,hashlib
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in Path('.').rglob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8-sig')):
        if not link.startswith('https://'):assert (p.parent/link).is_file(),link
files=sorted(f for f in Path('.').rglob('*') if f.is_file() and f.suffix in ('.datos','.csv','.md','.json','.py','.txt') and f.name!='SHA256.txt')
m=Path('SHA256.txt')
t=''.join(f'{sha(f)}  {f.as_posix()}\n' for f in files)
if not m.exists():m.write_bytes(t.encode())
assert m.read_bytes()==t.encode()
print('Enlaces y huellas verificados',len(files),sha(m))

