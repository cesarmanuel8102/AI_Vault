from prep import *
def build():
    s=read('ref/TRES.py')
    def put(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    put("MODE='TRES'","import mf_signals_probe as lab\nMODE='TRES'\nVAR='CASE'")
    put('        self.trace=[]','        self.trace=[]\n        self.follow=None\n        self.obs={}')
    put(' if opt.id.date.date()==self.day and opt.id.option_right==side}', ' if opt.id.date.date()==self.day and opt.id.option_right==side}')
    put('            chain={(d,0,round(float(opt.id.strike_price)*1000)):opt for opt in self.option_chain_provider.get_option_contract_list(s,self.time) if opt.id.date.date()==self.day and opt.id.option_right==side}',"""            full={(1 if opt.id.option_right==OptionRight.CALL else -1,0,round(float(opt.id.strike_price)*1000)):opt for opt in self.option_chain_provider.get_option_contract_list(s,self.time) if opt.id.date.date()==self.day}
            chain={key:v for key,v in full.items() if key[0]==d}""")
    put("                self.more.append(b)","                lab.bind(self,b,full)\n                self.more.append(b)")
    put('    def value(self,data,v,side=1):','        if self.assess:lab.bind(self,b,chain)\n\n    def value(self,data,v,side=1):')
    put(s[s.index('            rank=1 if b is self.newpick'):s.index('    def startday(self):')],'')
    put('    def startday(self):','    def startday(self):\n        lab.finish(self)')
    put('        if hm in self.done:return','        if hm in self.done:return\n        lab.collect(self,data,hm)')
    put('            if hm==1031:self.inspect_more(data,old)',"""            if hm==1031:
                self.inspect_more(data,old)
                lab.start(self,data,old if old['pick'] else self.newpick,VAR)""")
    put('        self.done.add(hm)',"        if hm>=1032 and self.follow:lab.measure(self,data,hm,liquid)\n        self.done.add(hm)")
    put("        text='|'.join(self.trace)","        lab.finish(self)\n        text='|'.join(self.trace)")
    put("self.log('MV4 ","self.log('MV5 ")
    assert len(s.encode())<32000
    print(len(s.encode()))
    for tag in ['CTRL','RV','HIST']:write(tag,s.replace("VAR='CASE'",f"VAR='{tag}'"))
if __name__=='__main__':build()
