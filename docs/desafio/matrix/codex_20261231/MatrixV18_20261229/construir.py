from pathlib import Path
import hashlib,shutil,json
src=Path('../MatrixV17_20261229')
get=lambda f:(src/f).read_text(encoding='utf-8-sig')
assert not Path('V18.project').exists()
p=json.loads(get('V17.id.json'))
for f,h in dict(p['modules'],**{'V17.py':p['sha256']}).items():
 assert hashlib.sha256((src/f).read_bytes()).hexdigest()==h
 if f not in ('V17.py','mf_signals_v17.py'):shutil.copyfile(src/f,f)
for f in ['lote.py','recoger.py','prep.py']:
 Path(f).write_text(get(f).replace('V17','V18'),encoding='utf8')
def out(f,s):
 compile(s,f,'exec')
 Path(f).write_text(s,encoding='utf8')
 print(f,len(s))
s=get('V17.py').replace('mf_signals_v17','mf_signals_v18')
s=s.replace('[:10]','[:5]')
s=s.replace("        self.day=self.time.date()","        self.priorday18=self.day\n        self.day=self.time.date()")
s=s.replace('        self.largepick=choices[0][2]','').replace('if len(choices)>1:self.runner=choices[1][2]',"if len(narrow)>=3:self.runner=narrow[1][2]").replace('b is not self.largepick','b is not self.runner')
s=s.replace("            self.wide.step(self,data,hm,liquid)","            self.wide.step(self,data,hm,liquid)\n            if self.signal and hm in (1032,1038,1259):lab.joint(self,hm)")
s=s[:s.index("            if d==1 and 'orig' in b:self.reserve_put")]+s[s.index("            if 'orig' in b:"):]
s=s[:s.index('    def reserve_put')]+'''    def prior18(self,s):
        bars=self.history[TradeBar](s,270,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW)
        return [(x.end_time.hour*60+x.end_time.minute,float(x.open),float(x.close)) for x in bars if x.end_time.date()==self.priorday18 and x.end_time<self.time and not x.is_fill_forward]
'''+s[s.index('    def shot'):]
s=s.replace("        if self.assess and d==1:self.reserve_put(b,spot,chain)","")
out('V18.py',s)
out('mf_signals_v18.py',get('mf_signals_v17.py').split('NAMES=')[0]+Path('study.txt').read_text(encoding='utf-8-sig'))

