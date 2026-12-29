from prep import *
def build():
    s=read('ref/AUD.py')
    def one(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    def section(a,b,c):
        one(s[s.index(a):s.index(b,s.index(a))],c)
    one("MODE='AUD'","from mf_signals_v4 import Adjust,short\nMODE='TAG'")
    one('self.learn={}\n        self.memory={}','self.cal=Adjust()')
    one('self.memory=self.learn.copy()','self.cal.freeze(quarter)')
    one('self.newpick=None','self.newpick=None\n        self.runner=None')
    section("                    total,n=self.memory", "    def begin_probes", """            if not b['rep']:continue
            k=b['rep']
            v=b['pool'][k]
            q=b['probe'][k][1]
            p=v['movement'][0]
            z,r,n=self.cal.evaluate(MODE,k,p,self.movement[k][1],q[1])
            b.update(p=p,r=r,z=z,n=n,depth=int(self.depth(data,v)),valid32=False,exit2=False,cap2=False,depth2=False)
            if MODE!='TRES' and z<=q[1]-q[0]+2+1e-8:continue
            choices.append((-(z if MODE=='TRES' else b['score']),b['k'],b))
        if not choices or (MODE=='TRES' and len(choices)<3):return
        choices.sort(key=lambda t:t[:2])
        self.newpick=choices[0][2]
        if len(choices)>1:self.runner=choices[1][2]

""")
    section("            if b is not self.newpick:continue","            if self.portfolio.invested or", """            if MODE!='TRES' and b['z']<=h[1]-h[0]+2+1e-8:continue
            b['valid32']=True
            if b is not self.newpick:continue
            b['cap2']=2*max(h[1],u[1])<=b['limit']+1e-8
            b['depth2']=min(u[2],h[2],b['depth'],int(self.depth(data,b['pool'][k])))>=2
""")
    one("                if b['actual']==k:", """                if k==b['rep']:b['exit2']=data.quote_bars[s].last_bid_size>=2
                if b['actual']==k:""")
    section("            if b['ok']:\n                _,q,p,h,e=", "    def startday(self):","""            if not k:continue
            _,q,p,h,e=b['probe'][k]
            net=hit='-'
            if b['ok'] and e:
                net=e[1]-h[1]-2
                hit=int(b['trigger'] is not None)
                self.cal.add(self.signal[0],k,b['p'],hit,net/h[1])
            rank=1 if b is self.newpick else (2 if b is self.runner else 0)
            size=0
            if b['actual'] and b['cap2'] and b['depth2']:size=1 if b['exit2'] else -1
            if rank==2 and b['valid32'] and self.newpick['actual']:
                t=self.newpick
                _,a,_,c,_=t['probe'][t['rep']]
                if max(a[1]+q[1],c[1]+h[1])<=b['limit']+1e-8:size=1
            fields=(self.signal[0],b['k'],k,rank,int(bool(b['actual'])),net,hit,short(b['p']),short(b['r']),b['n'],short(b['z']),q[1]-q[0]+2,h[1]-h[0]+2 if h else '-',size)
            self.trace.append(','.join(map(str,fields)))

""")
    s=s[:s.index('        payload=json.dumps(self.trace')]+"""        text='|'.join(self.trace)
        self.set_runtime_statistic('mtHash',hashlib.sha256(text.encode()).hexdigest()[:14])
        self.set_runtime_statistic('pieces',str((len(text)+799)//800))
        self.set_runtime_statistic('chars',str(len(text)))
        self.set_runtime_statistic('learned',str(len(self.cal.rows)))
        for i in range(0,len(text),800):self.log('MV4 %04d '%(i//800)+text[i:i+800])
"""
    print(len(s.encode()))
    assert len(s.encode())<32000
    for tag in ['REF','PRO','PAG','DOS','TRES']:write(tag,s.replace("MODE='TAG'",f"MODE='{tag}'"))
if __name__=='__main__':build()
