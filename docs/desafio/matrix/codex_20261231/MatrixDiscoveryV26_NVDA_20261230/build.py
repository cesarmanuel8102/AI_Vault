from prep import *
base=Path(r'D:\MatrixDiscoveryV25_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    write(t,read(base/(t+'.py')).replace('mf_signals_msummary','mf_signals_csummary').replace('mf_signals_minute','mf_signals_clock'))
write('lote',read(base/'lote.py').replace('NS25','NS26').replace('NV Discovery25','NV Discovery26'))
s=read(base/'reader.py').replace('MatrixDiscoveryV24','MatrixDiscoveryV25')
write('reader',re.sub("=='c7b4c3.*","=='"+sha("PROTOCOLO.md")+"'",s))
for k in ['mf_signals_clock','mf_signals_csummary']:write(k,read(k+'.py'))
s=read('test_mloop.py').replace('mf_signals_msummary','mf_signals_csummary').replace('mf_signals_minute','mf_signals_clock').replace("Counts25","Counts26").replace('Money25','Money26').replace('==24','==20')
write('test_cloop',s)

