from prep import *
base=Path(r'D:\MatrixSpecialistV22_NVDA_20261230')
for tag in ['DYN','ANT','HIST']:
    a=read(base/(tag+'.py')).replace('mf_signals_joint','mf_signals_discover').replace('mf_signals_eval','mf_signals_dsummary').replace('study22_','study23_')
    assert a.count('origin,b)')==1
    write(tag,a.replace('origin,b)','origin,b,v,logratio)'))
write('lote',read(base/'lote.py').replace('NS22','NS23').replace('NV Specialist22','NV Discovery23'))
