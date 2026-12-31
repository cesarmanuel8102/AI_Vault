from prep import *
import pandas as pd
import numpy as np
r=Path('resultado')
allrows=pd.read_csv(r/'resumen.csv')
assert len(allrows)==108 and not allrows.pasa.any()
for tag in ['DYN','ANT','HIST']:
    d=pd.read_csv(r/tag/'comparacion.csv')
    assert len(d)==36
    q=js(tag+'.qc.json')
    assert q['completed'] and not int(q['runtimeStatistics']['DelayedExits'])
    for e in [1,6]:
        f=d[d.entry==e].set_index('mask')
        assert len(f)==18 and f.index.is_unique
        assert np.all((f['first']<=f.early)&(f.early+f.extended<=f.n))
        assert np.all(f.stress<=f.net)
        assert np.all(f.dd>=0) and np.all(f.dd<=100)
        for x in [1,3,5,7]:
            for y in [8,0]:
                k=x+y
                assert f.loc[k,'early']>=f.loc[1+y,'early']
        for k in range(8):
            assert f.loc[k+8,'early']<=f.loc[k,'early']
        for k in [9,12,15]:
            print(tag,e,k, f.loc[k,'net'],f.loc[k,'dif60'],f.loc[k,'dif90'])
        if e==6 and tag=='DYN':
            assert f.loc[9,'net']==-666 and f.loc[16,'net']==5721 and f.loc[15,'net']==-653
            assert f.loc[12,'net']==4180 and f.loc[17,'net']==4310
            assert f.loc[9,'sacrifice']==25 and f.loc[9,'recover']==7
            assert f.loc[4,'net']==4109 and f.loc[4,'worst']==-170
print('Control OK')
