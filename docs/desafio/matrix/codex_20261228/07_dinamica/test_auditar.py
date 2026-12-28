from evaluar import *
def test_references():
    x=refs[refs.V3].copy()
    x['fee']=x.comision
    a=profile('V3',x)
    assert (a['neto'],a['peor'],a['tension'])==(-12,-97,-93)
    b=profile('V3B',x[x.V3B])
    assert (b['neto'],b['peor'],b['tension'])==(71,-62,8.5)
def test_months():
    f=pd.DataFrame({k:np.zeros(24) for k in ['BASE','MEM','CASH','V3','V3B','E']})
    f.MEM+=1.
    p=paired(f)
    z=p[p.contra=='BASE'].iloc[0]
    assert z.delta==z.li==z.ls==24
def test_rebuild():
    r=refs[refs.V3].iloc[0]
    orders=read('referencia/V3.orders.json')[:2]
    for i,o in enumerate(orders):
        o['tag']=('X' if i else 'E')+'|'+str(r.name)+'|ATM'
    t=trade(r.name,'ATM',orders)
    assert t['neto']==r.neto and t['tension']==r.tension and t['minutos']==60


def test_efecto_sustituciones():
    from atribuir import split
    a=pd.DataFrame({'contract':['A','B','C'],'neto':[2.,-1.,5.]},index=[0,1,2])
    b=pd.DataFrame({'contract':['A','D','E'],'neto':[2.,3.,-1.]},index=[0,1,3])
    t=split(a,b)
    assert t.tipo.tolist()==['misma','cambio','nueva','omitida']
    assert t.delta.tolist()==[0.,-4.,5.,1.]
    assert np.isclose(t.delta.sum(),a.neto.sum()-b.neto.sum())

def test_tape_no_shadow_cashflows():
    a,p,ra=verify('BASE')
    b,q,rb=verify('MEM')
    assert ra['train0']==rb['train0']
    assert p[ARMS[2:]].equals(q[ARMS[2:]])
    assert p.actual[refs.dia<'2022-04-01'].equals(q.actual[refs.dia<'2022-04-01'])
    assert (p.actual[~refs.E]=='CASH').all() and (q.actual[~refs.E]=='CASH').all()
    assert not int(ra['updateOther'])
    assert int(rb['updateOther'])==q[ARMS[2:]].count().sum()-len(b)>0
    for i,t in [(a,p),(b,q)]:
        assert np.isclose(sum(t.loc[idx,r.inst] for idx,r in i.iterrows()),i.neto.sum())
