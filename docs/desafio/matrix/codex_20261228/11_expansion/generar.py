from prep import *
s=read('ref/LIQ.py')
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('class MatrixSelect',read('magnitud.in')+'\nclass MatrixSelect')
sub('        self.labels=[]','        self.magrows=[]\n        self.labels=[]')
sub('                self.movement=movement(self.labels)',"""                self.movement=movement(self.labels)
                assert all(k[0]<self.day for k in self.magrows)
                self.fitmag=regmag(self.magrows)""")
sub("            n=v['units']\n            if v['entry']","""            b['accepted']=b['pick']
            fit=self.fitmag.get(b['pick'])
            if fit is None:
                self.c['no_mag']+=1
                b['pending']=True
                return
            f,mu,slope,mean=fit
            predmag=predict(v['feat'],f)[0]
            projected=mean+slope*(predmag-mu)
            dollars=projected*math.expm1(v['feat'][11])
            b['mag']=(predmag,mu,dollars)
            if dollars<=max(w,v['w'])*100+2+1.e-8:
                b['pending']=True
                return
            n=v['units']
            if v['entry']""")
sub("                v['end']=hm","""                v['end']=hm
                uq=self.quote(data,b['s'])
                if uq and b['ref']:
                    v['realized']=(sum(uq)/2/b['ref']-1)*b['d']/b['vol']""")
sub("                    self.labels.append((self.day,kind,v['feat'],hit,r))","""                    self.labels.append((self.day,kind,v['feat'],hit,r))
                    if 'realized' in v:self.magrows.append((self.day,kind,v['feat'],v['realized'],r))""")
s=s[:s.index('        best=b')]+"""        if self.assess:
            k=b.get('accepted','-')
            pred=','.join('%.10g'%x for x in b.get('mag',())) or '-'
            y=b['live'].get(k,{}).get('realized','-')
            self.trace.append('MXE %d %s %s %s %s %d'%(i,k,b['actual'] or '-',pred,str(y),len(self.magrows)))

"""+s[s.index('    def on_data('):]
sub('        for r in self.trace:self.log(r)',"""        self.set_runtime_statistic('no_mag',str(self.c['no_mag']))
        self.set_runtime_statistic('magrows',str(len(self.magrows)))
        for r in self.trace:self.log(r)""")
sub("g,_,b['again']=observe","g,w,b['again']=observe")
write('MAG',s)
s=read('ref/BOTH.py')
sub('            self.place(b,data,False)',"""            b['state']='fallback'
            self.execute(b,data,hm)""")
sub("self.trace.append('MLQ ","self.trace.append('MXE ")
write('HIB',s)

