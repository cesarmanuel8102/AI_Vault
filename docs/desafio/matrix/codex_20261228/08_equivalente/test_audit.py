from evaluar import *
import pytest
def test_previous():
    a=oldrows()
    for k,n,net,low in [('V3B',8,71,-62),('MEM',14,-64.48,-97),('BASE',19,93.14,-97)]:
        v=profile(k,a[k])
        assert v['n']==n and same(v['neto'],net) and same(v['peor'],low)
def test_caps():
    sizecheck('4,ok,50,12,10,100,435')
    for x in ['5,ok,50,12,10,100,435','1,ok,50,25,10,100,435','4,ok,50,12,2,100,435']:
        with pytest.raises(AssertionError):sizecheck(x)
def test_pairing():
    ds=pd.DataFrame({k:np.zeros(24) for k in ['V3B','MEM','CASH','BASE',*TAGS]})
    ds.EQ+=1
    r=interval(ds).iloc[0]
    assert r.delta==r.inf==r.sup==24
def test_fill_and_stress():
    old=load('referencia/V3.orders.json')[:2]
    i=refs[refs.V3].index[0]
    z=controls.loc[('ATM',i)]
    for j,u in enumerate(old):
        u['tag']=('X' if j else 'E')+'|'+str(i)+'|ATM'
    dec=pd.Series(dict(operado='ATM',unidades=1,salida=1132,final_costo=z.riesgo,final_tope=z.limite,neto_qc=z.neto,final_objetivo=50,final_delta=50))
    row=audit_fill(i,dec,old,'test')
    assert same(row['neto'],z.neto) and same(row['tension'],z.tension)
    for u in old:
        for ev in u['events']:
            if ev['status'].lower()=='filled':ev['fillQuantity']*=2
    dec.unidades=2;dec.neto_qc=2*z.neto+2
    if 2*z.riesgo<=z.limite:
        row=audit_fill(i,dec,old,'test')
        assert same(row['neto'],dec.neto_qc)
    else:
        with pytest.raises(AssertionError):audit_fill(i,dec,old,'test')

