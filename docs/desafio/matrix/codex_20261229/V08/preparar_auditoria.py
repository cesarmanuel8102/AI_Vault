from prep import *
s=read('ref/auditar.py').replace('mf_signals_v7','mf_signals_v8').replace("read('V7.datos')","read('V8.datos')").replace("js('V7.qc.json')","js('V8.qc.json')").replace("sha('V7.datos')","sha('V8.datos')")
s=s.replace("    assert (a.Vhm==a['first']).all()", """    assert (a.retain==((a.cut==1)&(a.u5>0)&(a.q5>0))).all()
    prior=pd.read_csv('ref/contrafactual.csv').set_index('i')
    for c in set(prior.columns)&set(a.columns)-{'first'}:
        pd.testing.assert_series_equal(prior[c],a[c],check_dtype=False)
    for c in ('net','cross','hm'):
        a['W'+c]=a['H'+c].where(a.retain==1,a['V'+c])
    assert (a.Whm==a['first']).all()
    assert a.cut.sum()==75 and ((a.Hnet>0)&(a.cut==1)).sum()==16
    assert (a.Hnet[a.cut==1]<0).sum()==59
    a['V8_vs_V7']=a.Wnet-a.Vnet
    a['V8_vs_V4']=a.Wnet-a.Hnet
    a['beneficio_esperar']=a.Hnet-a.Vnet
    a['rescatada']=(a.Hnet>0)&(a.Vnet<=0)&(a.Wnet>0)
    a['sacrificada']=(a.Hnet>0)&(a.Wnet<=0)
    save(a[a.cut==1].reset_index(),'casos75')""")
s=s.replace("prefix='ref/TRES' if tag=='V4' else 'V7'","prefix={'V4':'ref/TRES','V7':'ref/V7','V8':'V8'}[tag]")
s=s.replace("sha('ref/PROTOCOLO.md' if tag=='V4' else 'PROTOCOLO.md')","sha({'V4':'ref/PROTOCOLO.md','V7':'ref/PROTOCOLO7.md','V8':'PROTOCOLO.md'}[tag])").replace("sha(f)==v","sha('ref/'+f if f=='mf_signals_v7.py' else f)==v")
s=s.replace("code='H' if tag=='V4' else 'V'","code={'V4':'H','V7':'V','V8':'W'}[tag]").replace("['V4','V7']:run","['V4','V7','V8']:run")
write('auditar',s)
