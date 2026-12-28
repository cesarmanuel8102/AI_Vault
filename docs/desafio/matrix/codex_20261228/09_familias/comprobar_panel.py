from datos import *
from construir import getrows,produce
def validate():
    items=parse(json.loads(read('VB.logs.json')))
    assert items==getrows()
    mods=sorted(Path('.').glob('mf_signals_*.py'))
    assert len(mods)==5
    assert sum([ast.literal_eval(read(f).split(' = ',1)[1]) for f in mods],[])==[list(t) for t in items]
    for k in ['FAM','ZERO','SCAN']:
        assert read(k+'.py')==produce(k,items)
        if Path(k+'.id.json').exists():
            assert {f.name:sha(f) for f in mods}==json.loads(read(k+'.id.json'))['modules']
    print('Panel',len(items),'registros verificados')
if __name__=='__main__':validate()
