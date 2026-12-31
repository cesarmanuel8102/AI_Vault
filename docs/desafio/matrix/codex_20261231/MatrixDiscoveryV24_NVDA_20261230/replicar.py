from prep import *
s=read('lote.py').replace("def prior(i):return False","def prior(i):return i.get('backtestId')=='ed93f40fc77e2366710156c3cb7322e6'").replace("name='NS24-'","name='NS24r-'").replace("    if m.name in remote:assert", """    if tag=='DYN' and pid==41965389 and m.name=='mf_signals_pathsummary.py' and remote[m.name].strip()==Path('inicial/mf_signals_pathsummary.py').read_text(encoding='utf-8-sig').strip():a.files.update(pid,m.name,text)
    elif m.name in remote:assert""")
write('replica',s)
s=read('reader.py').replace("assert rid['modules']==js('DYN.id.json')['modules']","assert rid['modules']==js('ANT.id.json')['modules']")
write('reader',s)
