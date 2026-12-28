from auditar import *

def split(x,y):
    out=[]
    for i in sorted(set(x.index)|set(y.index)):
        a=i in x.index
        b=i in y.index
        cat='nueva' if not b else 'omitida' if not a else 'misma' if x.loc[i,'contract']==y.loc[i,'contract'] else 'cambio'
        row=dict(i=i,dia=refs.loc[i,'dia'],ticker=refs.loc[i,'ticker'],tipo=cat)
        for tag,t,included in [('actual',x,a),('previa',y,b)]:
            row[tag]=t.loc[i,'contract'] if included else 'CASH'
            row['neto_'+tag]=float(t.loc[i,'neto']) if included else 0.
        row['delta']=row['neto_actual']-row['neto_previa']
        if cat=='misma': assert abs(row['delta'])<.00001
        out.append(row)
    df=pd.DataFrame(out)
    assert np.isclose(df.delta.sum(),x.neto.sum()-y.neto.sum())
    return df

def atribuir():
    oper=pd.read_csv(root/'operaciones.csv')
    wt={k:oper.loc[oper.arm==k].set_index('i') for k in ['BASE','MEM']}
    for k in ['V3','V3B']:
        v=refs[refs[k]].copy()
        v['contract']='+'+v.symbol
        wt[k]=v
    allrows=pd.concat([split(wt[a],wt[b]).assign(metodo=a,contra=b) for a in ['BASE','MEM'] for b in ['V3','V3B','BASE'] if a!=b])
    save(allrows,'cambios')
    by=allrows.groupby(['metodo','contra','tipo']).agg(n=('i','size'),actual=('neto_actual','sum'),previa=('neto_previa','sum'),delta=('delta','sum')).reset_index()
    save(by,'atribucion')
    return by
if __name__=='__main__':print(atribuir().to_string(index=False))
