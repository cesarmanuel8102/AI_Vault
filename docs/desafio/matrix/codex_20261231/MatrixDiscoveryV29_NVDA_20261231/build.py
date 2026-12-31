from prep import *
base=Path(r'D:\MatrixDiscoveryV27_NVDA_20261230')
for t in ['DYN','ANT','HIST']:
    a=read(base/(t+'.py')).replace('mf_signals_osummary','mf_signals_esummary').replace('mf_signals_motion','mf_signals_entry')
    a=a.replace('    def quotes_',read('patch.txt')+'\n    def quotes_')
    a=a.replace('        if self.day_ is not None:self.study23_.endday',"""        self.far_data29_=None
        self.study23_.extra29={}
        if self.day_ is not None:self.study23_.roll(self.bars_['NVDA'])
        if self.day_ is not None:self.study23_.endday""")
    a=a.replace('        if m in clock:',"""            self.far_data29_=None
            if 'NVDA' in self.pre_ and self.fit_:self.far29_('NVDA',m+2)
        if any(0<=m-t<=5 for t in clock):self.extra_data29_(d,m)
        if m in clock:""")
    assert 'self.far29_(' in a and 'self.study23_.roll(' in a
    write(t,a)
write('lote',read(base/'lote.py').replace('NS27','NS29').replace('NV Discovery27','NV Discovery29'))
s=read(base/'reader.py').replace('MatrixDiscoveryV26','MatrixDiscoveryV27')
write('reader',re.sub("=='b9357a.*","=='"+sha("PROTOCOLO.md")+"'",s))
for k in ['mf_signals_entry','mf_signals_esummary']:write(k,read(k+'.py'))
s=read('test_oloop.py').replace('mf_signals_osummary','mf_signals_esummary').replace('mf_signals_motion','mf_signals_entry').replace("Counts27","Counts29").replace('Money27','Money29').replace('==21\n','==38\n')
write('test_eloop',s)
