from pathlib import Path
import hashlib,csv,sys
from collections import defaultdict
home=Path(__file__).resolve().parent
old=Path(sys.argv[1]) if len(sys.argv)>1 else home.parent/'MatrixV14_20261229'
manifest=(old/'SHA256.txt').read_text().splitlines()
for line in manifest:
    h,f=line.split('  ',1)
    assert hashlib.sha256((old/f).read_bytes()).hexdigest()==h
print(len(manifest),'archivos comprobados')
def read(f):
    with (old/'resultado'/f).open(encoding='utf-8-sig') as s:return list(csv.DictReader(s))
def save(f,rows):
    with (home/f).open('w',encoding='utf-8',newline='') as s:
        w=csv.DictWriter(s,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def total(g,k='neto'):return sum(int(r[k]) for r in g)
def arr(g):return dict(n=len(g),ganan=sum(int(x['neto'])>0 for x in g),neto=total(g),estres=sum(float(x['estres']) for x in g))
annual=[];changes=[];timing=[];tickers=[]
orders=defaultdict(list)
for t in read('ordenes_V14.csv'):orders[t['i']].append(t)
for lab in ['all','ex']:
    data=read('detalle_'+lab+'.csv')
    def book(n):return {r['i']:r for r in data if r['metodo']==n and r['trade']=='1'}
    e,s,l=book('E'),book('S'),book('E39')
    assert e.keys()==l.keys() and s.keys()<=e.keys()
    for i,r in e.items():
        g=orders[i]
        assert len(g)==2 and total(g,'flujo')==int(r['neto']) and r['contrato']==g[0]['sym']==g[1]['sym']
        if i in s:assert s[i]['neto']==r['neto'] and r['S']=='1'
    rescue={i:r for i,r in e.items() if i not in s}
    for k,portfolio in [('S',s),('rescate',rescue),('E',e)]:
        for year in ['2024','2025','2026']:
            block=[x for x in portfolio.values() if x['year']==year]
            for side in ['ambas','call','put']:
                sub=[x for x in block if side=='ambas' or x['tipo']==side]
                annual.append(dict(muestra=lab,componente=k,year=year,direccion=side,**arr(sub)))
            for ticker,side in sorted(set((x['ticker'],x['tipo']) for x in block)):
                sub=[x for x in block if x['ticker']==ticker and x['tipo']==side]
                tickers.append(dict(muestra=lab,componente=k,year=year,direccion=side,ticker=ticker,**arr(sub)))
    for i,r in rescue.items():
        a=l[i]
        assert r['contrato']==a['contrato'] and r['entrada']=='638' and a['entrada']=='639'
        cheaper=int(r['prima'])-int(a['prima'])
        exit_change=int(a['sale'])-int(r['sale'])
        assert cheaper+exit_change==int(a['neto'])-int(r['neto'])
        changes.append(dict(muestra=lab,i=i,dia=r['dia'],ticker=r['ticker'],tipo=r['tipo'],menor_ask=int(cheaper>0),ahorro=cheaper,efecto_salida=exit_change,neto38=r['neto'],neto39=a['neto']))
    for group in [1,0,'todas']:
        u=[x for x in changes if x['muestra']==lab and (group=='todas' or x['menor_ask']==group)]
        timing.append(dict(muestra=lab,menor_ask=group,n=len(u),**{k:total(u,k) for k in ['ahorro','efecto_salida','neto38','neto39']}))
save('descomposicion.csv',annual);save('ticker.csv',tickers);save('latencia.csv',timing);save('pares.csv',changes)
for a in timing:print(a)
