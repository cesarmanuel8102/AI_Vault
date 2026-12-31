from prep import *
import shutil
r=Path('confirmacion')
r.mkdir(exist_ok=True)
prev=Path(r'D:\MatrixSpecialistV19Estado_NVDA_20261230')
for f in ['mf_signals_exit.py','mf_signals_score.py','lote.py','PROTOCOLO.md']:
    shutil.copyfile(f,r/f)
sel=read(prev/'DYN.py').split('    def on_end_of_algorithm')[0]
sel=sel.replace("2026,12,28","2026,12,29").replace('import mf_signals_estado as T','import mf_signals_v16 as T\nimport mf_signals_exit as X\nimport mf_signals_score as score')
sel=sel.replace("self.trial_.flush19()","assert self.track20_ is None").replace('not self.trial_.open19','self.track20_ is None')
sel=sel.replace("self.set_cash(10000)","self.set_cash(10000)\n        self.hits20_=np.zeros((4,7,6),dtype=int);self.track20_=None;self.data20_=[];self.days20_=set();self.slots20_=0")
sel=sel.replace("if self.picks_:self.trial_.start19(b,q,origin[0],self.peers19_,lambda legs:self.quotes_(d,legs))","""if self.dt_==20261229:self.slots20_+=1
                    if self.picks_ and not self.trial_.group:
                        tr,r,keys,legs,K,mins,end=self.trial_.scan
                        assert self.track20_ is None
                        self.track20_=(self.dt_,m,tr[3],r[4],{k:legs[k] for k in keys},min(90,end-m-1),{},[])""")
sel=sel.replace("        if m-1 in clock", """        if self.dt_==20261229 and m in self.bars_['NVDA']:self.days20_.add(m)
        if self.track20_ is not None:
            dt,t,side,strikes,legs,last,path,buys=self.track20_
            j=m-t;quotes=self.quotes_(d,legs)
            h=H.money(legs,quotes,False)
            if h:
                spot=self.bars_['NVDA'].get(m)
                x=round(X.orient(side,spot[0],strikes),5) if spot else None
                path[j]=[x,round(h[0],2),round(h[0]+2*h[2],2)]
                if j in (1,6):
                    a=H.money(legs,quotes,True)
                    if a and a[0]+a[1]<=1000:buys.append(j)
            else:path[j]=None
            if j>=last and (h or not buys):
                goals=X.targets(path,last)
                books={i:[X.trade(path,entry,goal,len(legs)) for goal in goals] for i,entry in enumerate((1,6)) if entry in buys}
                if 6 in buys and dt<=20261228:
                    peak=-max((path[y][1],-y) for y in range(17,last+1) if path.get(y))[1]
                    for h in range(16,last-1):
                        if any(not path.get(y) or path[y][0] is None for y in (h,h-5,h-10)):continue
                        cur=X.detectors(path,h);prior=X.detectors(path,h-1)
                        for k,yes in enumerate((True,cur&1,cur&2,cur&4,cur&prior&8,cur&prior&1,cur&prior&4)):
                            if yes:
                                first=k>0 and goals[[0,1,2,4,8,9,12][k]]==h+1
                                for bucket in (0,{1:1,2:2,4:3}[side]):
                                    self.hits20_[bucket,k]+=[1,int(h<peak<=h+5),int(h-5<=peak<=h),int(first),int(first and h<peak),int(first and h-5<=peak<=h)]
                self.data20_.append((dt,books));self.track20_=None
        if m-1 in clock""")
sel+="""
    def on_end_of_algorithm(self):
        assert self.track20_ is None
        old=[x for x in self.data20_ if x[0]<20261229]
        new=[x for x in self.data20_ if x[0]==20261229]
        self.set_runtime_statistic('nObs',str(len(old)))
        self.set_runtime_statistic('NewSessions',str(len(self.days20_)))
        self.set_runtime_statistic('NewSlots',str(self.slots20_))
        self.set_runtime_statistic('NewAccepted',str(len(new)))
        for i,study in enumerate(self.hits20_.tolist()):
            self.log('Diagnostic '+json.dumps([i,study]))
        for title,rows,months in [('Replication',old,[100*y+m for y in range(2022,2027) for m in range(1,13)]),('Extension',new,[202612])]:
            if rows:
                for a in score.aggregate(rows,months):
                    self.log(title+' '+json.dumps(a,allow_nan=False))
"""
compile(sel,'CHECK.py','exec')
(r/'CHECK.py').write_text(sel,encoding='utf8')
modules=set()
def dependencies(src):
    for name in re.findall('^import (mf_signals_[a-z0-9_]+) as',src,re.M):
        if name in modules: continue
        modules.add(name)
        f=name+'.py'
        if not (r/f).exists():
            assert sha(prev/f)==js(prev/'DYN.id.json')['modules'][f]
            shutil.copyfile(prev/f,r/f)
        dependencies(read(r/f))
dependencies(sel)
print(sorted(modules),sha(r/'CHECK.py'))
