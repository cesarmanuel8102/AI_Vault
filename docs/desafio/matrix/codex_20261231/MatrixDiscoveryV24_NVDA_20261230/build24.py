from prep import *
base=Path(r'D:\MatrixDiscoveryV23_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    write(t,read(base/(t+'.py')).replace('mf_signals_discover','mf_signals_path').replace('mf_signals_dsummary','mf_signals_pathsummary'))
s=read(base/'lote.py').replace('NS23b','NS24').replace('Discovery23','Discovery24')
s=re.sub(' def prior.*',' def prior(i):return False',s)
s=re.sub("    if tag=='DYN'.*?\\n    elif m.name","    if m.name",s)
write("lote",s)
a=read(base/'analizar.py').split('from mf_signals_discover')[0].replace('MatrixSpecialistV22','MatrixDiscoveryV23')
a=re.sub("=='22eb4.*","=='"+sha("PROTOCOLO.md")+"'",a)
write('reader',a)
for k in ['mf_signals_path','mf_signals_pathsummary']:write(k,read(k+'.py'))
s=read('test_discovery.py').replace('mf_signals_discover','mf_signals_path').replace('mf_signals_dsummary','mf_signals_pathsummary').split('    assert json.loads')[0]
write('test_pathloop',s.replace("'NVDA','AMD'","'SPY','NVDA','AMD'").replace('J.J.H.', 'J.V.J.H.')+"    assert json.loads(stats['Counts24'])==dict(Money24=11,Brier24=36,Class24=10)\n")
