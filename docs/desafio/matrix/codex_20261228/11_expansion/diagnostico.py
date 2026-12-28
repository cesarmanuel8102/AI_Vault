from prep import *
from collections import Counter
import pandas as pd
from ast import literal_eval
d=Path('resultado')
def coverage():
    r=js('AMP.qc.json')['runtimeStatistics']
    t=pd.read_csv(d/'universo.csv')
    assert len(t)==749 and (t.dia==t.efectiva).all() and (t.fecha_fuente<=t.dia).all()
    codes=literal_eval(r['Why'])
    assert sum(codes.values())+int(r['gateA'])+int(r['gateF'])==int(r['considered'])
    keys=Counter(a for x in t.universo for a in x.split(','))
    assert sum(keys.values())==7490
    pd.DataFrame(sorted(keys.items()),columns=['ticker','sesiones']).to_csv(d/'ampliacion_activos.csv',index=False)
    motives={'model':'Sin estimación de beneficio neto positivo tras el filtro ATM','abs':'Ancho absoluto','rel':'Ancho relativo','atm':'Sin cotización ATM admisible o fuera del límite','cost':'Margen previsto insuficiente frente al coste'}
    result=[dict(motivo=motives[m],n=n) for m,n in codes.items()]
    result.append(dict(motivo='Admisible a las 10:31',n=int(r['recheck'])))
    pd.DataFrame(result).to_csv(d/'ampliacion_motivos.csv',index=False)
    out=t[t.origen!='O']
    assert len(out)==3
    out.to_csv(d/'ampliacion_finalistas.csv',index=False)
    print(len(keys),result)
    for x in out.itertuples():print(x.dia,x.ticker,x.datos)
if __name__=='__main__':coverage()

