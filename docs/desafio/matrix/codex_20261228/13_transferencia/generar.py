from prep import *
def build():
    s=read('ref/AUD.py')
    def one(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    def section(a,b,c):
        one(s[s.index(a):s.index(b,s.index(a))],c)
    one("MODE='AUD'","from mf_signals_model import Trial, compact\nMODE='TAG'")
    one("self.learn={}\n        self.memory={}","self.trial=Trial(MODE)")
    one('self.memory=self.learn.copy()','self.trial.freeze(quarter)')
    one('self.more.append(b)',"b['trend']=d*(hist[-1]/hist[0]-1)/vol/math.sqrt(20)\n                self.more.append(b)")
    section("                    p,a,_=b['probe']", "        if choices:self.newpick", """            if not b['rep']:continue
            k=b['rep']
            q=b['probe'][k][1]
            y=self.trial.forecast(b,k,q)
            b['forecast']=y
            b['other']=self.trial.forecast(b,k,q,True) if MODE=='EXT' else None
            if self.trial.keep(y):choices.append((-y[1],b['k'],b))
""")
    one("if MODE=='APR' and b['adj']<=h[1]-h[0]+2+1.e-8:continue","if b['forecast'][1]+u[1]-u[0]<=h[1]-h[0]+1.e-8:continue")
    section("            if b['ok']:\n                _,q,p,h,e=", "    def startday(self):","""            if not k:continue
            _,q,p,h,e=b['probe'][k]
            net=self.trial.add(b,k,q,h,e) if b['ok'] and e else '-'
            fields=(self.signal[0],b['k'],k,int(b is self.newpick),int(bool(b['actual'])),net,compact(b['forecast']),compact(b['other']))
            self.trace.append(','.join(map(str,fields)))

""")
    s=s[:s.index('        payload=json.dumps(self.trace')]+"""        text='|'.join(self.trace)
        self.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        self.set_runtime_statistic('pieces',str((len(text)+799)//800))
        self.set_runtime_statistic('chars',str(len(text)))
        self.set_runtime_statistic('learned',str(len(self.trial.rows)))
        for i in range(0,len(text),800):self.log('MTF %04d '%(i//800)+text[i:i+800])
"""
    assert len(s.encode())<32000
    for tag in ['EV','ESC','COL','EXT']:
        if tag=='ESC':
            s=s.replace("compact(b['other']))","compact(b['other']),int(net<=-q[1]/2) if b['ok'] and e else '-')")
        write(tag,s.replace("MODE='TAG'",f"MODE='{tag}'"))
if __name__=='__main__':build()
