"""Directorios históricos del ensayo, con reconstrucción exacta por mes."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent

def pack(first,last):
    previous=set()
    changes={}
    for path in sorted(root.glob('etf_??????.json')):
        month=path.stem[4:]
        if not first[:6]<=month<=last[:6]:
            continue
        names=json.loads(path.read_text(encoding='utf-8-sig'))
        current=set(names)
        assert len(names)==len(current)>1800
        changes[month]=[sorted(current-previous),sorted(previous-current)]
        previous=current
    assert len(changes)==12
    payload=json.dumps(changes,separators=(',',':')).encode()
    names=set()
    for month,(adds,drops) in json.loads(payload).items():
        names.difference_update(drops);names.update(adds)
        assert sorted(names)==json.loads((root/f'etf_{month}.json').read_text(encoding='utf-8-sig'))
    return payload

def build_source(folder):
    source=(folder/'rank_tramo.py').read_text(encoding='utf8')
    a=source.index('            for month in months:')
    b=source.index('        cap=json.loads',a)
    source=source[:a]+'''            delta=json.loads(self.object_store.read(self.get_parameter("roster")))
            assert set(delta)==set(months)
            active=set()
            for month,(adds,drops) in sorted(delta.items()):
                active.difference_update(drops);active.update(adds)
                self.monthly[month]=active|self.six
'''+source[b:]
    source=source.replace('key=str(self.project_id)+"/"+self.family','key=self.get_parameter("storage_project")+"/"+self.family')
    (folder/'rank_fondos_portable.py').write_text(source,encoding='utf8')

def stage(first,last,folder):
    build_source(folder)
    roster=pack(first,last)
    from tramos import api,org
    key='41383628/directorio-etf-activo.json'
    stamp=folder/'directorio-activo-hash.txt'
    digest=hashlib.md5(roster).hexdigest()
    if not stamp.exists() or stamp.read_text()!=digest:
        api.object_store.set(key,roster,org)
        assert api.object_store.properties(key,org)['metadata']['md5']==digest
        stamp.write_text(digest)
    return key
