from pathlib import Path
import json,hashlib
src=Path('D:/MatrixV16_20261229')
def get(p):return Path(p).read_text(encoding='utf-8-sig')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,s):
    b=s.encode() if type(s)==str else s
    compile(b,n,'exec')
    p=Path(n)
    if p.exists() and p.read_bytes()==b:return
    assert not Path('V17.project').exists()
    p.write_bytes(b)
meta=json.loads(get(src/'V16.id.json'))
assert meta['backtestId']=='184622487fac826410ec2d1363659f6b'
for f,h in meta['modules'].items():
    assert sha(src/f)==h
    if f!='mf_signals_v16.py':put(f,(src/f).read_bytes())
for f in ['lote.py','recoger.py','ejecutar.py','extraer.py','prep.py']:
    put(f,get(src/f).replace('V16','V17'))
assert sha(src/'V16.py')==meta['sha256']
s=get(src/'V16.py').replace('mf_signals_v16','mf_signals_v17')
def swap(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
swap('self.study=lab.Study()',"""self.study=lab.Study(0)
        self.wide=lab.Study(1)
        self.small=set()""")
swap("],key=lambda t:t[:2])[:5]", "],key=lambda t:t[:2])[:10]")
swap("self.univ.update({s:'F' for v,n,s in sorted(funds,key=lambda t:t[:2])[:5]})","""fundlist=sorted(funds,key=lambda t:t[:2])[:10]
        self.small={s for v,n,s in equities[:5]+fundlist[:5]}
        self.univ.update({s:'F' for v,n,s in fundlist})""")
swap("        self.newpick=None","        self.newpick=None\n        self.largepick=None")
swap("        self.newpick=choices[0][2]","""        self.largepick=choices[0][2]
        narrow=[row for row in choices if row[2]['s'] in self.small]
        if len(narrow)>=3:self.newpick=narrow[0][2]""")
swap("if b is not self.newpick:continue","if b is not self.newpick and b is not self.largepick:continue")
swap("        self.work[k]=b","""        if self.assess and d==1:self.reserve_put(b,spot,chain)
        self.work[k]=b""")
swap("            if 'orig' in b:","""            if d==1 and 'orig' in b:self.reserve_put(b,spot,{(-1,0,round(float(opt.id.strike_price)*1000)):opt for opt in self.option_chain_provider.get_option_contract_list(s,self.time) if opt.id.date.date()==self.day and opt.id.option_right==OptionRight.PUT})
            if 'orig' in b:""")
swap('    def shot(self,data,s):',"""    def reserve_put(self,b,spot,chain):
        strikes=[k for r,dt,k in chain if r==-1 and dt==0]
        if not strikes:return
        k=min(strikes,key=lambda k:(abs(k-spot*1000),k))
        put=chain[-1,0,k]
        if self.subscribe(put):
            b['opposite']=dict(kind='PUT',legs={put:1},units=1,cap=self.signal[5],width=0,dte=0)
    def shot(self,data,s):""")
swap("        if self.assess and self.signal and hm<=1037:self.study.bar(self,data,hm)","""        if self.assess and self.signal and hm<=1038:
            self.study.bar(self,data,hm)
            self.wide.bars=self.study.bars""")
swap('            self.study.step(self,data,hm,structure,liquid,OptionRight.CALL)',"""            self.study.step(self,data,hm,liquid)
            self.wide.step(self,data,hm,liquid)""")
swap("        self.study.finish(self)","        self.study.finish(self)\n        self.wide.finish(self)")
put('V17.py',s)
s=get(src/'mf_signals_v16.py')
put('mf_signals_v17.py',s[:s.index('def regimes')]+s[s.index('def stage'):s.index('def positive')]+get('study.txt'))

