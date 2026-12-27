from medir import *
import ast
p=Path('resultado')
def datos(nombre):return pd.read_csv(p/(nombre+'.csv'))
x=datos('episodios');a=cinta()
c=datos('conciliacion'); y=datos('predicciones')
d=datos('cobertura'); k=datos('cartera'); e=datos('economia'); f=datos('prediccion')
assert sha('PROTOCOLO.md')=='07ffa94086f13b310ee96f8faf49519fb7279857cbc22b6a78743261b7094282'
assert len(x)==c.cierres.sum()==4874 and len(d)==7*845
assert not d.duplicated(['id','arm']).any() and (c.residuo==0).all()
assert d.estado.value_counts().to_dict()==dict(cerrada=len(x),sin_orden=len(d)-len(x))
for arm in ARMS:
    rows=[]
    for fp in sorted(Path('fuentes',arm).glob('signals_*.py')):
        rows.extend(ast.literal_eval(ast.parse(fp.read_text(encoding='utf-8-sig')).body[0].value))
    assert len(rows)==845 and {r[0] for r in rows}==set(a.index)
    for i,t,ticker,lado,patas in rows:
        ref=a.loc[i]
        assert (str(t),ticker,lado,patas)==(ref.cuando,ref.ticker,ref.lado,json.loads(ref.patas))
    tickets=read(arm+'.orders.json')
    for o in tickets:
        assert abs(o['quantity'])==1 and o['tag'][0] in 'EX'
        assert sum(ev.get('fillQuantity',0) for ev in o['events'])==o['quantity']
    assert len({int(o['tag'][1:].split('@')[0]) for o in tickets})==sum(x.arm==arm)
def parse(r):
    ret=[]
    for leg in r.contrato.split(';'):
        root=leg[1:].split()[0]
        assert root==r.ticker or (r.id in (603,738) and r.ticker=='SIXG' and root=='UFOX')
        if r.arm=='SUB':
            assert (1 if leg[0]=='+' else -1)==r.lado
            continue
        exp,kind,st=re.search(r'(\d{6})([CP])(\d{8})$',leg).groups()
        ret.append([(pd.Timestamp('20'+exp)-pd.Timestamp(r.dia)).days,1 if kind=='C' else -1,int(st),1 if leg[0]=='+' else -1])
    if r.arm=='ORI':assert sorted(ret)==sorted(json.loads(r.patas)),(r.id,ret,r.patas)
for r in x.itertuples():parse(r)
assert np.allclose(x.neto,x.bruto-x.fee) and x.minutos.min()==60
assert (pd.to_datetime(x.inicio,utc=True)-pd.to_datetime(x.senal,utc=True)==pd.Timedelta(minutes=1)).all()
assert x[x.tension.isna()][['arm','id']].values.tolist()==[['ATM',566]]
assert not ((k.id==566)&(k.arm=='ATM')).any()
for r in e.itertuples():
    z=k[(k.variante==r.variante)&(k.modelo==r.modelo)&(k.stress==r.stress)]
    assert z.id.is_unique
    assert np.allclose(z.saldo,10000+z.pnl.cumsum())
    assert np.allclose(z.pnl,z.neto-z.fee-z.extra if r.stress else z.neto)
    if r.periodo!='global':z=z[z.anio==int(r.periodo)]
    assert len(z)==r.n and abs(z.pnl.sum()-r.neto)<.001
v=y[(y.arm=='ORI')&y.id.isin(y[y.arm!='ORI'].id)].copy()
assert len(v)==563 and v.id.is_unique
for r in f[f.variante=='principal'].itertuples():
    z=v if r.periodo=='global' else v[v.anio==int(r.periodo)]
    assert abs(1-np.sum((z.ret-z.v2)**2)/np.sum((z.ret-z.v1)**2)-r.mejora)<1e-8
alert=v.prob>v.base
assert alert.sum()==197 and sum(alert&v.cola)==101
assert sum((v.v2>0)&alert)==1
s=k[(k.variante=='principal')&(k.modelo=='V2')&(~k.stress)]
assert len(s)==169 and s.minutos.max()==60 and (s.arm=='SUB').sum()==167
print('Matched',len(v),'coverage',len(x),'unfilled opportunities',len(d)-len(x),'orders',c.ordenes.sum())
print('tail positives, actual, winners, risk fraction by family')
print(v.assign(alert=alert,won=v.neto>0).groupby('familia')[['alert','cola','won']].sum())
print('WDC',x[x.id==542][['arm','neto']].values.tolist())
print('missing stress',x[x.tension.isna()][['arm','id']].values.tolist())
print('V2',s.bruto.sum(),s.fee.sum(),s.neto.sum())
print('no directional probe',e[(e.periodo=='global')&(e.variante=='sin_DIR')&(~e.stress)][['modelo','neto']].values.tolist())
print('OK')

target=p/'INFORME.md'
body=target.read_text(encoding='utf8').split('## Dictamen y atribución')[0].rstrip()
target.write_text(body+'\n\n'+Path('DICTAMEN.md').read_text(encoding='utf-8-sig').strip()+'\n',encoding='utf8')
paths=sorted([*p.glob('*.csv'),target,Path('PROTOCOLO.md'),Path('medir.py'),Path('cinta.csv'),Path('evaluar2.py'),Path('auditar_cierre.py'),Path('DICTAMEN.md'),*Path('.').glob('*.orders.json'),*Path('.').glob('*.qc.json'),*Path('.').glob('*.id.json')])
(p/'SHA256.txt').write_text(''.join(sha(r)+'  '+r.as_posix()+'\n' for r in paths),encoding='utf8')
