from pathlib import Path
from itertools import permutations
import pandas as pd
import numpy as np
R=Path("resultado")
allout=[]
for era in ['DYN','ANT','HIST']:
    path=R/era/'comparacion.csv'
    if not path.exists():continue
    df=pd.read_csv(path)
    for entry in [6,1]:
        d=df[df.entry==entry].set_index("mask")
        def value(k,field):return d.loc[k or 16,field]
        for field in ['net','stress']:
            cum=0
            for bit in [8,1,2,4]:
                byset={k:value(k|bit,field)-value(k,field) for k in range(16) if not (k&bit)}
                seq=[]
                for order in permutations((8,1,2,4)):
                    before=sum(order[:order.index(bit)])
                    seq.append(byset[before])
                phi=np.mean(seq)
                cum+=phi
                allout.append(dict(era=era,entrada=entry,metrica=field,dimension=d.loc[bit,'modelo'],solo=byset[0],aporte_al_completo=byset[15-bit],contextos_positivos=sum(x>0 for x in byset.values()),minimo=min(byset.values()),maximo=max(byset.values()),promedio_24_ordenes=phi))
            assert np.isclose(cum,value(15,field)-value(0,field))
f=pd.DataFrame(allout)
f.to_csv(R/'dimensiones.csv',index=False,encoding='utf-8-sig',float_format='%.6f')
print(f.query("entrada==6 and metrica=='net'").round(2).to_string(index=False))
