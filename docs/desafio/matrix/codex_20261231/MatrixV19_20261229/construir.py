from pathlib import Path
import shutil,json,hashlib
src=Path('../MatrixV18_20261229')
get=lambda f:(src/f).read_text(encoding='utf-8-sig')
p=json.loads(get('V18.id.json'))
assert not Path('V19.id.json').exists() and p['sha256']=='e8e92d93bdf606294cea4a9f53ec2ca9a440b0a24539b0d65eb330988a1b24e7'
for f,h in dict(p['modules'],**{'V18.py':p['sha256']}).items():
 assert hashlib.sha256((src/f).read_bytes()).hexdigest()==h
 if f not in ('V18.py','mf_signals_v18.py'):shutil.copyfile(src/f,f)
for f in ['lote.py','recoger.py','prep.py','ejecutar.py']:
 Path(f).write_text(get(f).replace('V18','V19').replace('auditar18','auditar19'),encoding='utf8')
def out(f,s):
 compile(s,f,'exec')
 Path(f).write_text(s,encoding='utf8')
 print(f,len(s))
s=get('V18.py').replace('mf_signals_v18','mf_signals_v19')
s=s.replace('        self.study=lab.Study(0)\n        self.wide=lab.Study(1)','        self.study=lab.Study()\n        self.sec19={}')
s=s.replace('        keep={}', '        keep={};sectors={}')
s=s.replace('            keep[cid]=(v,n,f.symbol)','            keep[cid]=(v,n,f.symbol)\n            sectors[f.symbol]=int(f.asset_classification.morningstar_sector_code or 0)')
s=s.replace('        self.univ={s:',"        self.sec19={s:sectors[s] for v,n,s in equities}\n        self.univ={s:")
s=s.replace('def additional(self,data):','def additional(self,data,pm):\n        self.probes=[];self.ranks=[]')
s=s.replace("            r=spot/self.opend[s]-1","            if pm and s not in self.noon19:continue\n            r=spot/(self.noon19[s] if pm else self.opend[s])-1")
a=s.index('            h=[float(x.close) for x in self.history')
b=s.index('            if len(h)!=21:',a)
s=s[:a]+'''            if s not in self.hist19:
                self.hist19[s]=[(x.time.date(),float(x.close)) for x in self.history[TradeBar](s,21,Resolution.DAILY,fill_forward=False,data_normalization_mode=DataNormalizationMode.SCALED_RAW) if x.time.date()<self.day and x.end_time<=self.time and x.close>0 and not x.is_fill_forward]
            h=[p for dt,p in self.hist19[s]]
'''+s[b:]
s=s.replace('b=dict(past13=h,','b=dict(past13=h,dates=[dt for dt,p in self.hist19[s]],')
s=s[:s.index('    def prior18')]+s[s.index('    def shot'):]
s=s.replace('        if len(narrow)>=3:self.newpick=narrow[0][2]\n        if len(narrow)>=3:self.runner=narrow[1][2]',"        if len(narrow)>=3:self.ranks=[z[2] for z in narrow[:4]]")
s=s.replace('            if b is not self.newpick and b is not self.runner:continue',"            if all(b is not y for y in self.ranks):continue")
s=s[:s.index('    def observe_exits')]+s[s.index('    def startday'):]
s=s.replace('        self.ctx42={};self.ctxret={}', '        self.study.reset();self.noon19={};self.hist19={};self.ranks=[];self.pm19=False')
s=s.replace('        self.priorday18=self.day\n','')
a=s.index('        if self.assess and self.signal and hm<=1038:')
b=s.index('        for k,s in self.us.items():',a)
s=s[:a]+'''        if self.assess and self.signal:
            if 1018<=hm<=1038:self.study.bar(self,data,lab.mins(hm))
            if hm==1130:
                self.pm19=self.securities[self.us['SPY']].exchange.hours.get_next_market_close(self.time,False).hour>=16
                if self.pm19:
                    self.c['pm19']+=1
                    for s in self.univ:
                        t=data.bars.get(s)
                        if t and t.end_time==self.time and not t.is_fill_forward and t.close>0:self.noon19[s]=float(t.close)
            if self.pm19 and 1218<=hm<=1238:
                if hm==1218:self.study.bars={}
                self.study.bar(self,data,lab.mins(hm)-120)
'''+s[b:]
a=s.index('        if self.signal and self.assess and 1030<=hm<=1259:')
b=s.index('        self.done.add(hm)',a)
s=s[:a]+'''        if self.signal and self.assess and (1030<=hm<=1229 or (self.pm19 and 1230<=hm<=1429)):
            pm=hm>=1230
            m=lab.mins(hm)-(120 if pm else 0)
            if m==630:self.additional(data,pm)
            if m==631:self.inspect_more(data,{'pick':None} if pm else self.work[self.signal[1]])
            if m==632:self.begin_probes(data)
            self.study.run(self,data,m,pm,liquid)
'''+s[b:]
s=s.replace('        self.wide.finish(self)',"        self.set_runtime_statistic('pm19',str(self.c['pm19']))")
out('V19.py',s)
out('mf_signals_v19.py',get('mf_signals_v18.py').split('def signed')[0]+Path('study.txt').read_text(encoding='utf-8-sig'))

