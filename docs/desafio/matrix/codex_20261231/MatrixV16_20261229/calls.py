"""Diagnóstico post hoc. No se atribuye a una cartera nativa de QC."""
from auditar16 import *
def explore():
    data=pd.read_csv(D/'carteras.csv')
    weights=np.random.default_rng(162912).multinomial(60,[1/60]*60,50000)
    out=[]
    for label in ('all','ex'):
        df=data[data.universo==label]
        b=df[df.metodo=='V14-E'].set_index('dia',drop=False).sort_index()
        s=df[df.metodo=='S'].set_index('dia',drop=False).sort_index()
        assert s.index.equals(b.index)
        calls=b.tipo=='call'
        zz=b.copy()
        zz.loc[calls]=s.loc[calls]
        check=pd.read_csv(D/'senales.csv')
        check=check[(check.universo==label)&(check.tipo=='call')&(check.vS==1)&(check.S==1)]
        assert set(zz.index[zz.vetada==1])==set(check.dia)
        assert zz.neto.sum()==b.neto.sum()-check.neto.sum()
        for p,mask in [('total',b.dia>='2022'),('2022-23',b.dia<'2024'),('2024-26',b.dia>='2024')]+[(y,b.dia.str.startswith(y)) for y in map(str,range(2022,2027))]:
            r=describe(zz[mask],b[mask],weights if p=='total' else None)
            for k in ['lim','lim_estres','aprueba','perd_directas_conservadas','perd_veto']:r.pop(k,None)
            out.append(dict(universo=label,tramo=p,**r))
        print(label,check[['dia','ticker','neto']].to_string(index=False))
    x=pd.DataFrame(out)
    print(x[x.tramo=='total'].to_string(index=False))
    print(x[['universo','tramo','delta','sacrifica','evitadas']].to_string(index=False))
    x.to_csv(D/'solo_calls_exploratorio.csv',index=False,float_format='%.8g')
if __name__=='__main__':explore()

