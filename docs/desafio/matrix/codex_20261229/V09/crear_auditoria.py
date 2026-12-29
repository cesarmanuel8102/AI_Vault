from prep import *
s=read('ref/auditar.py').replace('mf_signals_v8 import fields,draws','mf_signals_v9 import fields,scores').replace("'V8.datos'","'V9.datos'").replace("'V8.qc.json'","'V9.qc.json'")
s=s.replace("    a=pd.DataFrame([line.split(',') for line in text.split('|')],columns=fields)","    a=pd.DataFrame([line.split(',') for line in text.split('#')[0].split('|')],columns=fields)")
s=s.replace("    assert (a.Whm==a['first']).all()", """    assert (a.keep9==((a.cut==1)&((a.ridge>0)|a.ridge.isna()))).all()
    for c in ('net','cross','hm'):
        a['N'+c]=a['H'+c].where(a.keep9==1,a['V'+c])
        a['X'+c]=a['H'+c].where((a['ex']>0)|a['ex'].isna(),a['V'+c])
    assert (a.Nhm==a['first']).all()
    a['V9_vs_V8']=a.Nnet-a.Wnet
    a['V9_vs_V4']=a.Nnet-a.Hnet""")
s=s.replace('a.Wnet>0','a.Nnet>0').replace('a.Wnet<=0','a.Nnet<=0')
s=s.replace("'V8':'V8'","'V8':'ref/V8','V9':'V9'").replace("'V8':'PROTOCOLO.md'","'V8':'ref/PROTOCOLO8.md','V9':'PROTOCOLO.md'").replace("f=='mf_signals_v7.py'","f in ('mf_signals_v7.py','mf_signals_v8.py')").replace("'V8':'W'","'V8':'W','V9':'N'").replace("['V4','V7','V8']:run","['V4','V7','V8','V9']:run")
write('auditar',s)
