from prep import *
prior()
s=read('ref/SCAN.py')
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('class MatrixSelect',read('liq.in')+'\nclass MatrixSelect')
sub("            if self.assess:b['pick']=ranking(b['valid'])","""            if self.assess:
                b['before']=ranking(b['valid'])
                pool={}
                for k,v in b['valid'].items():
                    if v['usd']<=0:continue
                    assert k in ('ATM','ITM')
                    g,w,rec=observe(data,next(iter(v['legs'])),self.time,v['usd'])
                    b.setdefault('seen',[]).append(k+','+rec)
                    v['w']=w
                    if g=='pass':pool[k]=v
                b['pick']=ranking(pool)""")
sub("            n=v['units']\n            if v['entry']", """            g,_,b['again']=observe(data,next(iter(v['legs'])),self.time,v['usd'],v['w'])
            if g!='pass':
                b['pending']=bool(b['live'])
                return
            n=v['units']
            if v['entry']""")
sub("        self.trace.append('MFT %d %s %s %s %s %s %.6f %.6f %d %d %s'%(i,self.day,b['reason'],best,actual,names,price,b.get('cashnet',0),b.get('end',0),int(b['trigger'] is not None),gains.replace(' ',',')))","""        if self.assess:
            self.trace.append('MLQ %d %s %s %s %s %s %s %s %s'%(i,b['reason'],b.get('before') or 'CASH',best,actual,b.get('trigger') or 0,b.get('end',0),';'.join(b.get('seen',[])) or '-',b.get('again','-')))""")
s=s[:s.index('        for k,n in self.complete.items()')]+"""        self.set_runtime_statistic('countRows',str(len(self.rows)))
        self.set_runtime_statistic('countLabels',str(len(self.labels)))
        self.set_runtime_statistic('LastDay',str(self.day))
        for r in self.trace:self.log(r)
"""
write('LIQ',s)

