from pathlib import Path
import hashlib
v=Path('D:/MatrixV15_20261229')
def put(name,s):
    compile(s,name,'exec')
    with Path(name).open('x',encoding='utf8',newline='\n') as f:f.write(s)
def read(n):return (v/n).read_text(encoding='utf-8-sig')
src=Path('D:/MatrixFamilias_2024_26/VB.py')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='bcfee91107c485606d7e4db53202e713b4b7e6c63ce77c53e8cb618c352d69a2'
s=src.read_text(encoding='utf-8-sig').replace('2026,12,24','2026,12,28').replace('if alt and self.year>=2024 else None','if alt else None')
s=s[:s.index('        if self.year<2024 or not (self.vflags')]+'        return  # signal tape only\n\n'+s[s.index('    def check_early'):]
put('CINTA.py',s)
put('lote.py',read('lote.py').replace('MV15','ME40').replace('Matrix V15','Matrix E40').replace('2024-26','22-23-Dec28'))
for n in ['prep.py','recoger.py','extraer.py']:put(n,read(n).replace("pull('V15')","pull('E40')"))

