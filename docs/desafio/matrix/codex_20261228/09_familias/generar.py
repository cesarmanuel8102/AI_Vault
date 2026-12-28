from pathlib import Path
import hashlib,json
def read(f):return Path(f).read_text(encoding='utf-8-sig')
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def source(k):
    f='ref/'+k
    assert sha(f+'.py')==json.loads(read(f+'.id.json'))['sha256']
    return read(f+'.py')
def write(k,s):
    compile(s,k+'.py','exec')
    p=Path(k+'.py')
    if Path(k+'.project').exists():assert read(p)==s
    else:p.write_text(s,encoding='utf8')
    print(k,len(s),sha(p))

if __name__=='__main__':
    s=source('VAL').replace('(2023,12,31)','(2026,12,24)').replace('for yr in [2022,2023]','for yr in range(2022,2027)')
    s=s.replace("            self.choices={'ALL':None}", """            self.choices={'ALL':None}
            v=self.raw
            kind='P'
            if v is None or v['key']=='U':
                alt=[z for z in self.available if z['key']=='D' and z['risk']<=self.vparam['D'][0]+1.e-8]
                self.c['unranked']+=1
                self.c['examined']+=len(alt)
                v=min(alt,key=lambda z:(-z['x']/(1+z['cost']),z['name'])) if alt and self.year>=2024 else None
                kind='S'
            if v is not None:
                self.c['tape'+kind]+=1
                self.log('MFT '+str(self.lastday)+' '+kind+' '+v['k']+' '+str(v['d'])+' '+str(v['dte'])+' '+str(round(v['s'].id.strike_price*1000))+' '+str(round(self.vparam['D'][0],6))+' '+str(round(self.vparam['W'][0],6)))""")
    s=s.replace("if not admitab(ARM,e,a,b):return","if self.year<2024 or not (self.vflags&9==9 and b):return")
    s=s[:s.index('        for key,vals in self.aberr.items():')]+"""        for key in ['unranked','examined','tapeP','tapeS','invalid','rawMiss','late_trade','rawU']:
            self.set_runtime_statistic(key,str(self.c[key]))
        self.set_runtime_statistic('LastDay',str(self.lastday))
    def on_order_event(self,event):
        if event.status==OrderStatus.INVALID:self.c['invalid']+=1
"""
    s=s.replace("        if self.test:self.c['sessions']+=1","        if self.test:self.c['sessions']+=1\n        if self.year>=2024:self.c['eval']+=1").replace("['unranked','examined'","['eval','unranked','examined'")
    write('VB',s)

