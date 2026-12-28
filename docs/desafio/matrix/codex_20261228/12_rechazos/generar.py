from prep import *
import sys
def make(tag):
    s=read('ref/AMP.py')
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    def between(x,y,t):
        nonlocal s
        a=s.index(x);b=s.index(y,a)
        s=s[:a]+t+s[b:]
    sub("ARM='SCAN'", """import json
MODE='"""+tag+"""'
def liquid(q,prev=None):
    return bool(q and gate(q[0]/100,q[1]/100,q[2],1e12,None if prev is None else prev/100)=='pass')
ARM='SCAN'""")
    sub("        self.why=Counter()","""        self.why=Counter()
        self.learn={}
        self.memory={}
        self.actions=[]""")
    sub("        self.newpick=None","        self.newpick=None\n        self.probes=[]")
    sub("                self.per=quarter","                self.per=quarter\n                self.memory=self.learn.copy()")
    between('    def search(self','    def startday(self',read('probe.in')+'\n')
    between("            if hm==1031:self.search","        self.done.add(hm)","""            if hm==1031:self.inspect_more(data,old)
            if hm==1032:self.begin_probes(data)
            if 1032<hm<=1259:self.observe_exits(data,hm)
            if hm==1259:self.finish_probes()
""")
    s=s[:s.index("        for key in 'considered")] + """        for key in 'considered vacant shortA shortF scannedA scannedF no0A no0F no_history flat no_open eval stale_universe no_universe'.split():self.set_runtime_statistic(key,str(self.c[key]))
        payload=json.dumps(self.trace,separators=(',',':'),allow_nan=False).encode()
        self.set_runtime_statistic('tape',hashlib.sha256(payload).hexdigest())
        picks=json.dumps(self.actions,separators=(',',':'))
        text=picks+';'+(payload.decode() if MODE=='AUD' else '')
        self.set_runtime_statistic('digest',hashlib.sha256(text.encode()).hexdigest())
        self.set_runtime_statistic('pieces',str((len(text)+799)//800))
        for i in range(0,len(text),800):self.log('MDR %04d '%(i//800)+text[i:i+800])
"""
    assert len(s)<32000
    return s
if __name__=='__main__':
    m=js('ref/AMP.id.json')
    assert m['sha256']==sha('ref/AMP.py') and all(sha(k)==v for k,v in m['modules'].items())
    for k in ['AUD','MEC','APR','ORD']:write(k,make(k))

