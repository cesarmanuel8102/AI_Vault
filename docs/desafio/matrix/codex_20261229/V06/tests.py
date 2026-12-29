from mf_signals_v6 import *
from prep import *
for f,h in js('ref/TRES.id.json')['modules'].items():assert sha(f)==h
for d in [-1,1]:
    for m in [-2,0,2]:
        assert abs(invert(m,val(m,2))-2)<1e-7
    old=[99,101,40]
    new=[129,131,10]
    obs,dec=learn(100,100+d,d,100,328,60,old,new,.02)
    assert abs(sum(dec[c] for c in ['time','spot','edge'])-30)<1e-6
    assert dec['intr']==100 and dec['move']==100
    assert 25.87<score(100,d,100,329,old,.02,[obs])['ev']<25.90
    assert abs(score(100,d,100,328,old,.02,[(obs[0],59,obs[2])])['ev']-26)<1e-5
    assert choose('ATM',{'ATM':{'ev':1},'ITM':{'ev':2}},19)=='ATM'
    assert choose('ATM',{'ATM':{'ev':1},'ITM':{'ev':2}},20)=='ITM'
    assert choose('ITM',{'ATM':{'ev':1},'ITM':{'ev':1}},20)=='ITM'
print('OK')

