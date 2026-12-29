from prep import *
meta=js('ref/V8.id.json')
assert sha('ref/V8.py')==meta['sha256'] and sha('ref/PROTOCOLO8.md')==meta['protocol']
for f,h in meta['modules'].items():assert sha(('ref/' if f=='mf_signals_v8.py' else '')+f)==h
main=read('ref/V8.py').replace('mf_signals_v8','mf_signals_v9').replace("'MV8 ","'MV9 ")
main=main.replace('        self.done.add(hm)','        if self.year>=2022 and 1030<=hm<=1259:self.study.school.watch(self,data,hm,structure,liquid,OptionRight.CALL)\n        self.done.add(hm)')
main=main.replace("        text='|'.join(self.trace)","        text='|'.join(self.trace)+'#'+'|'.join(self.study.school.log)")
assert len(main.encode())<32000 and main.count('school.watch')==1
write('V9',main)
mod=read('mf_signals_learn.py').replace('prepare(self,q,structure)','prepare(self,q,data,structure,call)').replace('self.prepare(q,structure)','self.prepare(q,data,structure,call)').replace('watch(self,q,data,hm,structure,liquid)','watch(self,q,data,hm,structure,liquid,call)').replace('int(o.id.option_right)==(0 if d==1 else 1)','(o.id.option_right==call)==(d==1)').replace('            spot=q.prev[k]','            bar=data.bars.get(s)\n            if bar is None or bar.is_fill_forward or bar.end_time!=q.time:continue\n            spot=float(bar.close)')
write('mf_signals_learn',mod)
s=read('ref/mf_signals_v8.py')
def put(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
put('import numpy as np','import numpy as np\nfrom mf_signals_learn import School,features,keep')
put('def recovery(','''scores=['ridge','mean','solo','ex','exmean','exsolo']
fields+=scores+['keep9']
def recovery(''')
put('        self.rows=[]','        self.rows=[]\n        self.school=School()')
put("        v=b['pool'][b['actual']]", "        self.school.official=b['k']\n        v=b['pool'][b['actual']]")
put('            r.update(status=status,move=move,cut=cut,u5=u,q5=w,retain=keep)',"""            r.update(status=status,move=move,cut=cut,u5=u,q5=w,retain=keep8,keep9=0)
            if cut:
                self.x=features(q,data,b,s,entry[1],self.prev,self.ask)
                preds=self.school.forecast(q,self.x)
                r.update(dict(zip(scores,preds)))
                r['keep9']=keep(preds[0])""")
put('u,w,keep=recovery','u,w,keep8=recovery')
s=s.replace("not r['retain']","not r['keep9']")
put('            self.rows.append(r)',"""            if r['cut'] and self.x is not None:self.school.batch.append(('O',r['ticker'],self.x,r['Hnet'],r['Fnet'],r['ridge']))
            self.rows.append(r)""")
s=s[:s.index('        mask=draws(rows)')]+"""        assert not self.school.batch and not self.school.aux
        q.set_runtime_statistic('trained9',str(len(self.school.history)))
        q.set_runtime_statistic('sessions9',str(len(set(r[0] for r in self.school.history))))
        for k,val in self.school.count.items():q.set_runtime_statistic('n9'+k,str(val))
        for name,omit in [('all',False),('ex',True)]:
            a=[r for r in rows if not omit or r['ticker']!='NVDA']
            h=np.array([r['Hnet'] for r in a])
            f=np.array([r['Fnet'] for r in a])
            v=np.where([r['cut'] for r in a],f,h)
            w=np.where([r['retain'] for r in a],h,v)
            outs=[np.where([keep(r.get(k)) for r in a],h,v) for k in (scores[3:] if omit else scores[:3])]
            z=outs[0]
            values=[len(h),h.sum(),v.sum(),w.sum(),z.sum(),z.min(),((z<=0)&(h>0)).sum(),outs[1].sum(),outs[2].sum()]
            q.set_runtime_statistic('P9'+name,','.join(str(int(j)) for j in values))
"""
s=s[:s.index('def draws(')]+s[s.index('def fmt('):]
write('mf_signals_v9',s)
for name in ['lote.py','extraer.py']:
    Path(name).write_text(read(name).replace('MV8','MV9').replace('Matrix V8','Matrix V9').replace("len(text.split('|'))==163","len(text.split('#')[0].split('|'))==163 and len(text.split('#')[1].split('|'))==int(rt['trained9'])"),encoding='utf8')
print(len(main.encode()),len(s.encode()))
