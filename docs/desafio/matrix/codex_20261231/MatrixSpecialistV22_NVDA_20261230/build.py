from prep import *
base=Path(r'D:\MatrixSpecialistV21_NVDA_20261230')
for tag in ['DYN','ANT','HIST']:
    a=read(base/(tag+'.py')).replace('mf_signals_research','mf_signals_joint').replace('mf_signals_summary','mf_signals_eval').replace('study21_','study22_')
    a=a.replace('origin,v,logratio,nf,ex,now,self.news_[s])','origin,b)').replace('legs),leg_volume)','legs))')
    a=re.sub('            def leg_volume.*?            self.study22_.step','            self.study22_.step',a,flags=re.S)
    assert 'origin,b)' in a and 'leg_volume' not in a
    write(tag,a)
write('lote',read(base/'lote.py').replace('NS21','NS22').replace('NV Patterns21','NV Specialist22'))

