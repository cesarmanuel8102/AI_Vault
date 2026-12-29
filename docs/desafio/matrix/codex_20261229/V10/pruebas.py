from evaluacion import *
def independent():
    assert sha('PROTOCOLO.md')==js('V10.id.json')['protocol']
    a=pd.read_csv('resultado/contrafactual.csv')
    df=pd.read_csv('resultado/aprendizaje.csv')
    detail=pd.read_csv('resultado/detalle.csv')
    dinero=pd.read_csv('resultado/resumen.csv')
    dec=pd.read_csv('resultado/decisiones.csv')
    pares=pd.read_csv('resultado/pareadas.csv')
    for label,fc,count,ups in [('all',scores[:6],163,16),('ex',scores[6:],104,7)]:
        d=detail[detail.muestra==label]
        r=dinero[dinero.muestra==label]
        assert (r.n==count).all() and len(r)==9
        assert len(d)==9*count and d.groupby('i').contrato.nunique().eq(1).all()
        table=d.pivot(index='i',columns='metodo',values='neto')
        assert (table.V4>0).where(table.V7<=0,False).sum()==ups
        for _,row in r.iterrows():
            z=table[row.metodo]
            assert z.sum()==row.neto and z.min()==row.peor and (z>0).sum()==row.ganan
            assert ((table.V4>0)&(table.V7<=0)&(z>0)).sum()==row.rescates
            assert row.sacrificios+row.rescates==ups
            for _,b in pares[(pares.muestra==label)&(pares.metodo==row.metodo)].iterrows():
                assert np.sum(table[b.vs]>0)+b.recupera-b.pierde==row.ganan
                assert b.mejoras+b.deterioros==b.neto==row.neto-table[b.vs].sum()
        if label=='all':
            for key in ('V4','V7','V8','V9','V10'):
                tag='PRA' if key=='V10' else key
                native=pd.read_csv('resultado/ordenes_'+key+'.csv').set_index('i')
                assert np.array_equal(table[tag].loc[native.index],native.neto)
                assert (native.estres.sum()==r.loc[r.metodo==tag,'estres'].item())
        group=df if label=='all' else df[df.ticker!='NVDA']
        official=a[(a.cut==1)&((a.ticker!='NVDA')|(label=='all'))]
        for _,row in official.iterrows():
            today=group[(group.day==row.dia)&(group.fuente=='O')].iloc[0]
            hist=group[group.day<row.dia]
            for j,k in enumerate(fc):
                inp=hist if not j else hist[hist.completo]
                if j and (not today.completo or inp.day.nunique()<20):
                    assert row[k]==row[fc[0]]
                    continue
                cols=np.array(features)[indices[max(0,j-1)]].tolist()
                w=(1/inp.groupby('day').ticker.transform('size')).values
                x=inp[cols].values
                y=inp.delta.values
                mu=np.average(x,weights=w,axis=0)
                sd=np.sqrt(np.average((x-mu)**2,weights=w,axis=0))
                sd[sd<1e-10]=1
                X=np.c_[np.ones(len(y)),(x-mu)/sd]
                C=np.sqrt(20)*np.eye(len(cols)+1)[1:]
                b=np.linalg.lstsq(np.vstack([X*np.sqrt(w)[:,None],C]),np.r_[y*np.sqrt(w),np.zeros(len(cols))],rcond=None)[0]
                estimate=b[0]+b[1:]@((today[cols].values.astype(float)-mu)/sd)
                assert abs(estimate-row[k])<.00005001
        print(label,len(official)*6,'pronósticos contrastados, contabilidad y recuentos OK')
if __name__=='__main__': independent()
