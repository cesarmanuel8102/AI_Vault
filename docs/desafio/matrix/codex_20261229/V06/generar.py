from prep import *
def build():
    s=read('ref/TRES.py')
    assert sha('ref/TRES.py')==js('ref/TRES.id.json')['sha256']
    def put(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    put("MODE='TRES'","import mf_signals_v6 as lab\nMODE='TRES'")
    put('        self.trace=[]','        self.trace=[]\n        self.router=lab.Router()')
    put("                self.more.append(b)","                lab.bind(self,b,chain,spot)\n                self.more.append(b)")
    put('    def value(self,data,v,side=1):','        if self.assess:lab.bind(self,b,chain,spot)\n\n    def value(self,data,v,side=1):')
    put(s[s.index('            rank=1 if b is self.newpick'):s.index('    def startday(self):')],'\n')
    put('            if hm==1031:self.inspect_more(data,old)',"""            if hm==1031:
                self.inspect_more(data,old)
                self.router.plan(self,data,old if old['pick'] else self.newpick,liquid)""")
    put('            if hm==1259:self.finish_probes()',"""            if 1032<=hm<=1259:self.router.step(self,data,hm,liquid)
            if hm==1259:self.finish_probes()""")
    put("self.log('MV4 ","self.log('MV6 ")
    put("            self.send(b['pool'][k],1)","")
    put("            self.send(v,1)","")
    put(s[s.index('                    if self.transactions.get_open_orders(s)'):s.index("                    b['closed']=True")],"                    b['baseEnd']=hm\n")
    put(s[s.index("                for s,qty in v['legs'].items():"):s.index("                b['cashnet']=")],'')
    put("                self.send(v,-1)","                b['baseEnd']=hm")
    put("        text='|'.join(self.trace)","        self.set_runtime_statistic('DYNnet',str(self.router.pnl))\n        text='|'.join(self.trace)")
    assert len(s.encode())<32000
    print(len(s.encode()))
    write('DYN',s)
if __name__=='__main__':
    for name in ['lote.py','extraer.py']:
        Path(name).write_text(read(name).replace('MV5','MV6').replace('Matrix V5','Matrix V6'),encoding='utf8')
    build()

