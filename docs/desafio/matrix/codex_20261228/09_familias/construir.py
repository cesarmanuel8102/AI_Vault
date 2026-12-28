from generar import *
import csv,ast
def produce(arm,rows):
    s=source('FAM')
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub("ARM='FAM'","ARM='"+arm+"'")
    sub("SPLIT=ARM in ('FAM','MIX')","SPLIT=True")
    names=[];imports=[];verify=[]
    for y in range(2022,2027):
        a=[v for v in rows if int(v[0][:4])==y]
        name='ROWS_'+str(y)
        mod='mf_signals_'+str(y)
        code=name+' = [\n'+''.join('    '+repr(list(v))+',\n' for v in a)+']\n'
        verify+=ast.literal_eval(code.split(' = ',1)[1])
        if len(rows)>100:
            p=Path(mod+'.py')
            if p.exists():assert read(p)==code
            else:p.write_text(code,encoding='utf8')
        names.append(name);imports.append('from '+mod+' import '+name)
    assert verify==[list(v) for v in rows]
    data='\n'.join(imports)+'\nSIGNALS='+'+'.join(names) if len(rows)>100 else 'SIGNALS='+repr(verify)
    sub(next(l for l in s.splitlines() if l.startswith('SIGNALS=')),data)
    s=s[:s.index('def norm(')]+read('especial.in')+s[s.index('class MatrixSelect'):]
    s=s[:s.index('    def exposure(')]+s[s.index('    def choose('):]
    sub('2023,12,31','2026,12,24')
    sub("self.plan={day:(i,k,d,dt,st,dc,wc) for i,(day,k,d,dt,st,dc,wc) in enumerate(SIGNALS)}","""self.plan={day:(i,k,d,dt,st,dc,wc) for i,(day,k,d,dt,st,dc,wc,src) in enumerate(SIGNALS) if src=='P' or ARM=='SCAN'}
        self.labels=[]
        self.scores={}
        self.lasttrain=[]""")
    sub('(2022,2023)','range(2022,2027)')
    sub('        self.signal=self.plan.get(str(self.day))',"""        self.signal=self.plan.get(str(self.day))
        self.assess=self.year>=2024
        self.extra=bool(self.signal and SIGNALS[self.signal[0]][7]=='S')
        if self.assess:self.c['eval']+=1""")
    sub('                self.reg=family_fit(self.rows,SPLIT)',"""                self.reg=family_fit(self.rows,SPLIT)
                assert self.labels and max(t[0] for t in self.labels)<self.day
                self.movement=movement(self.labels)
                self.lasttrain.append(len(self.labels))""")
    sub("            if self.test:raise RuntimeError('base inputs missing')","            if self.test:raise RuntimeError('base inputs missing')")
    sub("            if not SELECT and kind!=ARM:continue","            if self.extra and kind not in ('ATM','ITM'):continue")
    sub("        if not q:raise RuntimeError('missing original')","        if not q:return False")
    s=s[:s.index("                plan=self.size(")]+"""                v['units']=1
                v['usd']=v['pred'][0]*cap
                if kind in self.movement:
                    ph,rr,prior=specialist(v['feat'],self.movement[kind])
                    v['movement']=(ph,rr,prior)
                if ARM!='FAM':
                    v['usd']=v['movement'][1]*cap if 'movement' in v else 0.
"""+s[s.index("            b['valid'][kind]=v"):]
    sub("            if SELECT:b['pick']=ranking(b['valid'])","            if self.assess:b['pick']=ranking(b['valid'])")
    s=s[:s.index("            b['check']=self.size")]+"""            if v['entry'][1]+len(v['legs'])>float(self.portfolio.cash):raise RuntimeError('cash limit')
            b['actual']=b['pick']
            b['placed']=1
            self.send(v,1)
"""+s[s.index("        elif b['pick'] is not None:"):]
    sub("            if SELECT and update_allowed(not self.test,ARM,b['actual'],kind):","""            hit=int(b['trigger'] is not None)
            if not self.extra:
                if kind in ('ATM','ITM') and b['ref'] is not None:
                    self.labels.append((self.day,kind,v['feat'],hit,r))""")
    sub("            if self.test:\n                self.complete[kind]+=1","""            if self.assess and b['ref'] is not None and 'movement' in v:
                p,rr,prior=v['movement']
                axis=('S' if self.extra else 'P')+str(self.year)
                arr=self.scores.setdefault(axis,np.zeros(5))
                arr+=np.array([1,hit,(p-hit)**2,(prior-hit)**2,(rr-r)**2])
            if self.test:
                self.complete[kind]+=1""")
    sub("        if self.test and loss:","        if self.test and loss and not self.extra:")
    s=s[:s.index("        def fmt(x)")]+"""        actual_v=b['live'].get(actual)
        price=actual_v['entry'][1] if actual_v else 0.
        self.trace.append('MFT %d %s %s %s %s %s %.6f %.6f %d %d %s'%(i,self.day,b['reason'],best,actual,names,price,b.get('cashnet',0),b.get('end',0),int(b['trigger'] is not None),gains.replace(' ',',')))
        
"""+s[s.index("    def on_data"):]
    sub("        for r in self.trace:self.log(r)","""        self.set_runtime_statistic('LastDay',str(self.day))
        self.set_runtime_statistic('eval',str(self.c['eval']))
        self.set_runtime_statistic('countRows',str(len(self.rows)))
        self.set_runtime_statistic('countLabels',str(len(self.labels)))
        for k,arr in self.scores.items():self.set_runtime_statistic('brier'+k,' '.join(format(x,'.12g') for x in arr))
        for r in self.trace:self.log(r)""")
    return s
def getrows():
    with open('panel.csv') as f:
        return [(t['dia'],t['ticker'],int(t['lado']),int(t['dte']),int(t['strike']),float(t['D']),float(t['W']),t['grupo']) for t in csv.DictReader(f)]
if __name__=='__main__':
    rows=getrows()
    for arm in ('FAM','ZERO','SCAN'):write(arm,produce(arm,rows))

