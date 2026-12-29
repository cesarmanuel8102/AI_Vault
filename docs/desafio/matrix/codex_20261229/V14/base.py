from ref.auditar import D,signals,save,verify,labels
from prep import *
import numpy as np,pandas as pd
def controls():
    D.mkdir(exist_ok=True)
    t=verify('V4','ref/TRES','ref/PROTOCOLO4.md')
    verify('V13','ref/V13','ref/PROTOCOLO.md')
    assert sha('ref/V13.datos').startswith(js('ref/V13.qc.json')['runtimeStatistics']['mtHash'])
    g=t.groupby('i')
    v=g.first()
    v['fin']=g.minute.last()
    v['neto']=g.flujo.sum()
    v['estres']=v.neto-2-g.anchura.sum()/2
    assert (g.side.size()==2).all()
    for lab in labels:
        o=pd.read_csv('ref/ofertas_'+lab+'.csv')
        b=o[o.original&o.valid].set_index('i')
        assert b.index.is_unique and (b.h3==v.loc[b.index,'neto']).all()
        f=pd.read_csv('ref/prueba_filtro_'+lab+'.csv').set_index('i')
        assert b[b.S==1].index.equals(f.index) and (b.loc[f.index,'h3']==f.neto).all()
        x=b[b.S==0]
        print(lab,len(b),len(x),(x.h3>0).sum(),(x.h3<0).sum(),x.h3.sum(),x.h3.min(),len(f),f.neto.sum())
        save(x.reset_index(),'rechazadas_'+lab)
    return v
if __name__=='__main__':controls()
