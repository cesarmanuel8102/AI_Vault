from prep import *
s=read('ref/TRES.py')
assert sha('ref/TRES.py')==js('ref/TRES.id.json')['sha256']
for p,h in js('ref/TRES.id.json')['modules'].items():assert sha(p)==h
def put(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
put("MODE='TRES'","import mf_signals_v7 as lab\nMODE='TRES'")
put("        self.trace=[]","        self.trace=[]\n        self.study=lab.Study()")
put(s[s.index('            rank=1 if b is self.newpick'):s.index('    def startday(self):')],'\n')
put(s[s.index('                    if self.transactions.get_open_orders(s)'):s.index("                    b['closed']=True")],"                    b['baseEnd']=hm\n")
put(s[s.index("                for s,qty in v['legs'].items():"):s.index("                b['cashnet']=")],'')
put('                self.send(v,-1)',"                b['baseEnd']=hm")
put('            if hm==1259:self.finish_probes()',"""            if hm==1032:
                self.study.start(self,data,old if old['actual'] else self.newpick)
            if 1032<=hm<=1259:self.study.step(self,data,hm)
            if hm==1259:self.finish_probes()""")
put("        text='|'.join(self.trace)","        self.study.finish(self)\n        text='|'.join(self.trace)")
put("self.log('MV4 ","self.log('MV7 ")
put("open close net early","open close early")
assert len(s.encode())<32000
write('V7',s)
print(len(s.encode()))
for name in ['lote.py','extraer.py']:
    Path(name).write_text(read(name).replace('MV6','MV7').replace('Matrix V6','Matrix V7').replace('==203','==163'),encoding='utf8')
