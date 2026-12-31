from prep import *
base=Path(r'D:\MatrixDiscoveryV24_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    write(t,read(base/(t+'.py')).replace('mf_signals_pathsummary','mf_signals_msummary').replace('mf_signals_path','mf_signals_minute'))
write('lote',read(base/'lote.py').replace('NS24','NS25').replace('NV Discovery24','NV Discovery25'))
s=read(base/'reader.py').replace('MatrixDiscoveryV23','MatrixDiscoveryV24').replace('ANT.id.json','DYN.id.json')
write('reader',re.sub("=='26484c.*","=='"+sha("PROTOCOLO.md")+"'",s))
for k in ['mf_signals_minute','mf_signals_msummary']:write(k,read(k+'.py'))
s=read('test_pathloop.py').replace('mf_signals_pathsummary','mf_signals_msummary').replace('mf_signals_path','mf_signals_minute').replace('J.V.J.H','J.P.V.J.H')
write('test_mloop',s.split('    assert json.loads')[0]+"    assert json.loads(stats['Counts25'])['Money25']==24\n    assert len(r.records)==113\n")

