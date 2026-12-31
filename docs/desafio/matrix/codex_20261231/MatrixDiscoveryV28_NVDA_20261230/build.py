from prep import *
base=Path(r'D:\MatrixDiscoveryV27_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    write(t,read(base/(t+'.py')).replace('mf_signals_osummary','mf_signals_psummary').replace('mf_signals_motion','mf_signals_value'))
write('lote',read(base/'lote.py').replace('NS27','NS28').replace('NV Discovery27','NV Discovery28'))
s=read(base/'reader.py').replace('MatrixDiscoveryV26','MatrixDiscoveryV27')
write('reader',re.sub("=='b9357a.*","=='"+sha("PROTOCOLO.md")+"'",s))
for k in ['mf_signals_value','mf_signals_psummary']:write(k,read(k+'.py'))
s=read('test_oloop.py').replace('mf_signals_osummary','mf_signals_psummary').replace('mf_signals_motion','mf_signals_value').replace("Counts27","Counts28").replace('Money27','Money28').replace('==21\n','==35\n')
write('test_ploop',s)
