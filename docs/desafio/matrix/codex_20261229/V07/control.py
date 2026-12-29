"""Independent check using CSV, direct fill extracts and hypergeometric expectations."""
import csv,math
from collections import defaultdict
from pathlib import Path
def rows(k):
    with Path('resultado',k+'.csv').open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def num(x):return float(x)
def close(x,y,eps=1e-6):assert abs(num(x)-num(y))<=eps,(x,y)
ref={t['i']:t for t in rows('ordenes_V4')}
v={t['i']:t for t in rows('ordenes_V7')}
c=rows('contrafactual')
assert len(c)==len(ref)==len(v)==163 and set(v)==set(ref)
for t in c:
    i=t['i']
    u,r=v[i],ref[i]
    assert r['contrato']==u['contrato'] and r['compra']==u['compra']
    close(t['Hnet'],r['neto'])
    close(t['Vnet'],u['neto'])
    close(t['Vnet'],t['Fnet'] if t['cut']=='1' else t['Hnet'])
    if t['status'] in ('closed','pending'):close(t['Hnet'],t['Fnet'])
    if t['status']=='eligible':assert int(t['cut'])==int(num(t['move'])<=0)
    for pre in ['F','H','HL','FL']:
        assert num(t[pre+'net'])+num(u['compra'])*100+2>.99
for name in ('todos','sin_NVDA'):
    data=[t for t in c if name=='todos' or t['ticker']!='NVDA']
    summary={r['modo']:r for r in rows('resumen') if r['universo']==name}
    assert len(data)==(163 if name=='todos' else 104)
    for k,j in [('V4','H'),('V7','V'),('FIJA','F')]:
        s=summary[k]
        pnl=[num(t[j+'net']) for t in data]
        close(s['neto'],sum(pnl))
        close(s['peor'],min(pnl))
        close(s['ahorro'],sum(num(t[j+'net'])-num(t['Hnet']) for t in data if num(t['Hnet'])<0))
        close(s['sacrificadas'],sum(num(t[j+'net'])<=0<num(t['Hnet']) for t in data))
        close(s['delta'],num(s['ahorro'])+num(s['cambio_ganadoras']))
    strata=defaultdict(list)
    for t in data:strata[(t['year'],t['ticker']=='NVDA',t['status']=='eligible')].append(t)
    net=lost=saved=0
    for ts in strata.values():
        f=sum(int(t['cut']) for t in ts)/len(ts)
        for t in ts:
            h=num(t['Hnet']);x=num(t['Fnet'])
            net+=h+f*(x-h)
            if h>0 and x<=0:lost+=f
            if h<0:saved+=f*(x-h)
    pool=sorted({num(t[z]) for t in data for z in ['Hnet','Fnet']})
    def prob_at_least(k):
        p=1.
        for ts in strata.values():
            z=sum(int(t['cut']) for t in ts)
            needs_f=needs_h=0
            for t in ts:
                h=num(t['Hnet']);f=num(t['Fnet'])
                if max(f,h)<k:return 0.
                needs_f+=int(h<k)
                needs_h+=int(f<k)
            if z<needs_f or len(ts)-z<needs_h:return 0.
            p*=math.comb(len(ts)-needs_f-needs_h,z-needs_f)/math.comb(len(ts),z)
        return p
    low=pool[0]+sum((k-j)*prob_at_least(k) for j,k in zip(pool,pool[1:]))
    print(name,'AZAR exacto', 'neto',net,'peor media',low,'ahorro',saved,'sacrificadas',lost)
    for k,ev in [('neto',net),('peor',low),('ahorro',saved),('sacrificadas',lost)]:
        m=next(z for z in rows('aleatorio') if z['universo']==name and z['metrica']==k)
        assert num(m['minimo'])<=ev+1e-6 and ev<=num(m['maximo'])+1e-6
        close(summary['AZAR'][k],ev,(num(m['maximo'])-num(m['minimo']))*.04+.0001)
print('OK')
