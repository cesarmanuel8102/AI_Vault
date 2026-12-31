from prep import *
f='extraer.py'
s=read(f).replace("    assert hashlib.sha256(raw).hexdigest().startswith(rt['hash'+u])", """    if 'hash'+u in rt:assert hashlib.sha256(raw).hexdigest().startswith(rt['hash'+u])
    else:
        altpath=Path('V17.conjunto.json')
        if not altpath.exists():
            alt=a.post('backtests/read/log',dict(projectId=m['projectId'],backtestId=m['backtestId'],query='MV17',start=0,end=100))
            assert alt['length']==sum((int(rt['size'+k])+799)//800 for k in '01')
            save(altpath,dict(length=alt['length'],logs=alt['logs']))
        rows=js(altpath)['logs']
        parsed=sorted(row.split(prefix,1)[1].strip().split(' ',1) for row in rows if prefix in row)
        assert [int(v[0]) for v in parsed]==list(range(size))
        assert ''.join(v[1] for v in parsed)==text
        Path('V17.'+u+'.sha256').write_text(hashlib.sha256(raw).hexdigest(),encoding='ascii')""").replace("print(tag,rt['hash'+u]","print(tag,hashlib.sha256(raw).hexdigest()").replace("print(u,rt['hash'+u]","print(u,hashlib.sha256(raw).hexdigest()")
Path(f).write_text(s,encoding='utf8')
p=Path('auditar17.py')
p.write_text(read(p).replace("startswith(rt['hash'+u])","startswith(rt.get('hash'+u) or read('V17.'+u+'.sha256'))"),encoding='utf8')
p=Path('informe.py')
p.write_text(read(p).replace("Se verificaron íntegramente ambas trazas mediante sus huellas parciales {rt['hash0']} y {rt['hash1']}","La API no devolvió hash0 ni hash1. Se verificó por separado y en conjunto la igualdad de las dos descargas, sus índices, las longitudes publicadas y las huellas SHA-256 locales abreviadas {sha('V17.0.datos')[:16]} y {sha('V17.1.datos')[:16]}"),encoding='utf8')
