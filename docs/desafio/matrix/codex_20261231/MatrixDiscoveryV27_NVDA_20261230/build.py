from prep import *
base=Path(r'D:\MatrixDiscoveryV26_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    write(t,read(base/(t+'.py')).replace('mf_signals_csummary','mf_signals_osummary').replace('mf_signals_clock','mf_signals_motion'))
write('lote',read(base/'lote.py').replace('NS26','NS27').replace('NV Discovery26','NV Discovery27'))
s=read(base/'reader.py').replace('MatrixDiscoveryV25','MatrixDiscoveryV26')
write('reader',re.sub("=='4b0593.*","=='"+sha("PROTOCOLO.md")+"'",s))
for k in ['mf_signals_motion','mf_signals_osummary']:write(k,read(k+'.py'))
s=read('test_cloop.py').replace('mf_signals_csummary','mf_signals_osummary').replace('mf_signals_clock','mf_signals_motion').replace("Counts26","Counts27").replace('Money26','Money27').replace('==20\n','==21\n')
write('test_oloop',s)
