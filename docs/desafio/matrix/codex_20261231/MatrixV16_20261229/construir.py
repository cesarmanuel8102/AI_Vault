from pathlib import Path
import json,hashlib
root=Path('D:/MatrixE40_20261229')
def read(p):return Path(p).read_text(encoding='utf-8-sig')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
meta=json.loads(read(root/'E40.id.json'))
def put(name,data):
    if isinstance(data,str):data=data.encode('utf8')
    compile(data,name,'exec')
    p=Path(name)
    if p.exists() and p.read_bytes()==data:return
    assert not Path('V16.project').exists()
    p.write_bytes(data)
for f,h in meta['modules'].items():
    assert sha(root/f)==h
    if f!='mf_signals_v15.py':put(f,(root/f).read_bytes())
assert sha(root/'E40.py')==meta['sha256']
put('V16.py',read(root/'E40.py').replace('import mf_signals_v15 as lab','import mf_signals_v16 as lab'))
for f in ['prep.py','extraer.py','lote.py','recoger.py']:
    put(f,read(root/f).replace('MV15','MV16').replace('ME40-','MV16-').replace('Matrix E40 ','Matrix V16 ').replace('22-23-Dec28','22-26').replace("pull('E40')","pull('V16')"))
s=read(root/'mf_signals_v15.py')

s=s[:s.index('class Study:')]+read('veto.txt')+'\n'+s[s.index('class Study:'):]
s=s.replace('self.net=[[[] for _ in range(26)]','self.spreads=[[],[]]\n        self.net=[[[] for _ in range(5)]')
i=s.index('    def enter(')
s=s[:i]+"""        assert q.time.hour==10 and q.time.minute==31
        flags=[];facts=[]
        shot=q.shot(data,s)
        for j in (0,1):
            flag,fact=vetoes(b['d'],self.bars.get(b['s'],{}),self.bars.get(q.us['SPY'],{}),self.bars.get(q.us['QQQ'],{}),shot,self.spreads[j])
            flags.append(flag)
            facts.append(fact)
            if fact[3] is not None and (j==0 or b['k']!='NVDA'):self.spreads[j].append(fact[3])
        self.r.update(flags=flags,facts=facts)
"""+s[i:]
i=s.index('        if (q.year<2024')
s=s[:i]+"""        if (r['S'] and m==632 and not r['flags'][0][1]) or (not r['S'] and m==638 and route(0,r,0)==638):
"""+s[s.index('            assert not self.sent',i):]
i=s.index('                for k in range(26):')
s=s[:i]+"""                for k in range(5):
                    t=route(0,r,j)
                    if r['S'] and r['flags'][j][k]:continue
                    if t in vals:self.net[j][k].append(vals[t])
        facts=r['facts'][0]+[r['facts'][1][-1]]
        header=[q.signal[0],r['name'],r['d'],r['tag'],round(float(r['s'].id.strike_price)*1000),r['cond'].get(638,[-1])[0],*map(encode,facts),*r['flags'][0],*r['flags'][1]]
        self.logs.append('/'.join([join(header)]+[join(r['trade'][m]['end']) if m in vals else '-' for m in (632,638)]))
        self.r=None
"""+s[s.index('    def step('):]
s=s.replace('for k in range(7):','for k in range(2):').replace('MV15 ','MV16 ')
put('mf_signals_v16.py',s)

