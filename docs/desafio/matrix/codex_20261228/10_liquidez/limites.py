from prep import *
def make(arm):
    s=read('ref/SCAN.py' if arm=='LIM' else 'LIQ.py')
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    change('class MatrixSelect',read('passive.in')+'\nclass MatrixSelect')
    s=s[:s.index("    def send(")]+read('manage.in')+'\n'+s[s.index("    def enter("):]
    change("""            b['actual']=b['pick']
            b['placed']=1
            self.send(v,1)""","""            assert b['pick'] in ('ATM','ITM')
            s=next(iter(v['legs']))
            b['path']={}
            b['symbol']=s
            b['regular']=self.securities[s].fill_model
            self.securities[s].set_fill_model(PatientFill(self))
            self.place(b,data,True)""")
    s=s[:s.index("            waiting=b['actual']")]+"""            if 'net' in v:continue
            out=self.value(data,v,-1)
            if out is None:continue
            v['net']=-v['entry'][0]-out-2*len(v['legs'])
            v['end']=hm
"""+s[s.index("        if (all('net' in v for v in b['live'].values())"):]
    s=s[:s.index("                if kind==b['actual']:"+chr(10))]+s[s.index("        if self.test and loss and not self.extra:"):]
    s=s[:s.index("        i=self.signal[0]",s.index("    def report("))]+"""        if 'state' in b:
            assert b['state'] in ('done','not_filled')
            path=' '.join(str(t)+':'+v for t,v in b['path'].items())
            self.trace.append('MLQ %d %s %s %s %s %s'%(self.signal[0],b['pick'],b['state'],b.get('trigger') or 0,b['live'][b['pick']].get('end',0),path))
        
"""+s[s.index("    def on_data("):]
    change("                if 1032<hm<=1259:self.track(data,b,hm)","""                if 1032<hm<=1259:
                    self.track(data,b,hm)
                    self.execute(b,data,hm)""")
    s=s[:s.index("        for key in 'signals sessions")]+"""        for key in 'signals invalid missing B S passive buys expired cross'.split():
            self.set_runtime_statistic(key,str(self.c[key]))
        self.set_runtime_statistic('countRows',str(len(self.rows)))
        self.set_runtime_statistic('countLabels',str(len(self.labels)))
        self.set_runtime_statistic('LastDay',str(self.day))
        self.set_runtime_statistic('cases',str(len(self.trace)))
        for r in self.trace:self.log(r)
"""
    return s
if __name__=='__main__':
    for k in ['LIM','BOTH']:write(k,make(k))

