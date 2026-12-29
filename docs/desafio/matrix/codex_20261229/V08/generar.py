from prep import *
meta=js('ref/V7.id.json')
assert sha('ref/V7.py')==meta['sha256'] and sha('ref/PROTOCOLO7.md')==meta['protocol']
for f,h in meta['modules'].items():assert sha(('ref/' if f=='mf_signals_v7.py' else '')+f)==h
main=read('ref/V7.py').replace('mf_signals_v7','mf_signals_v8').replace("'MV7 ","'MV8 ")
write('V8',main)
s=read('ref/mf_signals_v7.py')
def put(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
put('def choose(','''fields=fields+['u5','q5','retain']
def recovery(d,prev,now,ask,bid):
    if any(x is None for x in (prev,now,ask,bid)):return None,None,0
    u=round(100*d*(now-prev),7)
    v=round(100*(bid-ask),7)
    return u,v,int(u>0 and v>0)
def choose(''')
put('RandomState(71229)','RandomState(81229)')
put("if a['status']=='eligible':groups", "if a['cut']:groups")
put("sum(rows[j]['cut']", "sum(rows[j]['retain']")
put('        self.cur=(b,v,s,a,row)','        self.prev=self.ask=None\n        self.cur=(b,v,s,a,row)')
put('        if hm==1047:',"""        if hm==1042:
            a=q.quote(data,b['s'])
            c=q.quote(data,s)
            self.prev=sum(a)/2 if a else None
            self.ask=c[1] if c else None
        if hm==1047:""")
put('            r.update(status=status,move=move,cut=cut)',"""            c=q.quote(data,s)
            u,w,keep=recovery(b['d'],self.prev,sum(a)/2 if a else None,self.ask,c[0] if c else None) if cut else (None,None,0)
            r.update(status=status,move=move,cut=cut,u5=u,q5=w,retain=keep)""")
put("hm>=1048 and r['cut']", "hm>=1048 and r['cut'] and not r['retain']")
put("'Fhm' if r['cut'] else 'Hhm'", "'Fhm' if r['cut'] and not r['retain'] else 'Hhm'")
s=s[:s.index("            z=np.where(mask")]+"""            keep8=np.array([bool(r['retain']) for r in rows])[keep]
            m=np.where(keep8,h,v)
            z=np.where(mask[:,keep],h,v)
            values=[len(h),h.sum(),h.min(),v.sum(),v.min(),m.sum(),m.min(),keep8.sum(),(keep8&(h>0)).sum(),((m<=0)&(h>0)).sum(),int(z.sum()),int(z.min(axis=1).sum()),int((z.sum(axis=1)>=m.sum()).sum())]
            q.set_runtime_statistic('P8'+name,','.join(str(int(j)) for j in values))
"""
write('mf_signals_v8',s)
for name in ['lote.py','extraer.py']:
    Path(name).write_text(read(name).replace('MV7','MV8').replace('Matrix V7','Matrix V8'),encoding='utf8')
print(len(main.encode()),len(s.encode()))
