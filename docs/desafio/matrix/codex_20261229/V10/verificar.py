from pathlib import Path
import hashlib
lines=Path('SHA256.txt').read_text().splitlines()
for row in lines:
    h,f=row.split('  ',1)
    assert h==hashlib.sha256(Path(f).read_bytes()).hexdigest(),f
print(len(lines),'archivos verificados')

