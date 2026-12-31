from prep import *
import shutil
prev=Path(r'D:\MatrixSpecialistV19Estado_NVDA_20261230')
for mod in ['model','econ','v3','v5','v7','v9','v10','v12','v16']:
    f='mf_signals_'+mod+'.py'
    assert sha(prev/f)==js(prev/'DYN.id.json')['modules'][f]
    if not Path(f).exists():shutil.copyfile(prev/f,f)
    assert sha(f)==sha(prev/f)
for tag,start,end in [('DYN',2022,2026),('ANT',2019,2021),('HIST',2016,2018)]:
    src=read(prev/(tag+'.py')).split('    def on_end_of_algorithm')[0]
    src=src.replace('import mf_signals_estado as T','import mf_signals_v16 as T\nimport mf_signals_research as R\nimport mf_signals_summary as S')
    src=src.replace('self.set_cash(10000)','self.set_cash(10000)\n        self.study21_=R.Research()')
    src=src.replace('self.trial_.flush19()', 'if self.day_ is not None:self.study21_.endday(self.bars_)')
    src=src.replace('self.trial_.refresh(q)','self.trial_.refresh(q);self.study21_.refresh(q)')
    src=src.replace('self.trial_.start19(b,q,origin[0],self.peers19_,lambda legs:self.quotes_(d,legs))','self.study21_.begin(self.trial_,self.dt_,m,origin,v,logratio,nf,ex,now,self.news_[s])')
    src=src.replace('not self.trial_.open19 and ','')
    src=src.replace('        if m-1 in clock','''        if self.study21_.window is not None:
            def leg_volume(sym):
                bar=d.bars.get(sym)
                return float(bar.volume) if bar is not None and not bar.is_fill_forward and bar.end_time==self.time else np.nan
            self.study21_.step(m,self.bars_,lambda legs:self.quotes_(d,legs),leg_volume)
        if m-1 in clock''')
    assert 'study21_.begin(' in src and 'study21_.refresh' in src
    months=[100*y+j for y in range(start,end+1) for j in range(1,13) if y*100+j>=201604]
    src+='    def on_end_of_algorithm(self):\n        S.finish(self,self.study21_,'+repr(months)+')\n'
    write(tag,src)
    print(tag,sha(tag+'.py'))
print(sha('PROTOCOLO.md'))
