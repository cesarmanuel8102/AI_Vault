from base import *
from ordenes import verify as verify14
names=['V4','S']+[''.join(x for k,x in enumerate('RCME') if m&(1<<k)) for m in range(1,16)]+['Espera','E39']
principal=['R','C','M','E','RCME']
def num(x):return np.nan if x=='x' else float(x)
def interpret(block):
    head,*prices=block.split('/')
    i,k,d,tag,fa,fe,ra,re,ds,dm,scenario,vol,ask,ma,na,me,ne,e,v=head.split(',')
    r=dict(i=int(i),ticker=k,d=int(d),tag=int(tag),mov=num(ds),mercado=num(dm),escenario=num(scenario),vol=num(vol),ask31=int(ask),E=int(e),pasos=int(v))
    r.update(flags=[int(fa),int(fe)],Rscore=[num(ra),num(re)],sumas=[num(ma),num(me)],nn=[int(na),int(ne)])
    assert len(prices)==3
    for n,pr in enumerate(prices):
        if pr=='-':continue
        a,b,w,m,l=map(int,pr.split(','))
        assert min(a,b)>0 and w>=0 and l>=0 and (632,638,639)[n]<m
        r[n]=dict(prima=a,sale=b,coste=w,fin=m,espera_bid=l,neto=b-a-2,estres=b-a-4-w/2)
    assert (1 in r)==(r['pasos']>=2) and (2 in r)==(r['pasos']==3)
    return r
def plan(r,name):
    if name=='V4' or r['S']:return 0
    if name=='S':return -1
    if name=='Espera':return 1
    if name=='E39':return 2 if r['E']==1 else -1
    yes=sum(r[k] for k in name if k!='E')
    need=1 if len(name)==1 else 2
    if yes>=need:return 0
    if 'E' in name and r['E']==1 and yes+1>=need:return 1
    return -1
def neighbors(h,x):
    if not np.isfinite(x).all():return np.nan,0,[]
    if len(h)<5:return np.nan,len(h),[]
    a=np.array([t[1] for t in h]);sd=a.std(0)
    sd[sd<1e-12]=1
    pairs=sorted((sum(((v-x)/sd)**2),n) for n,v in enumerate(a))
    ids=[v for _,v in pairs[:max(5,int(np.ceil(np.sqrt(len(h)))))]]
    return sum(h[k][2] for k in ids),len(ids),ids
def build(v,days,rt,j):
    lab=labels[j]
    old=pd.read_csv('ref/ofertas_'+lab+'.csv').query('original').set_index('i')
    assert list(old.index)==[t['i'] for t in days if not j or t['ticker']!='NVDA']
    rows=[];obs=[];history=[]
    for row in days:
        if j and row['ticker']=='NVDA':continue
        r=row.copy();i=r['i'];t=old.loc[i]
        assert t.valid==(0 in r) and r['ticker']==t.ticker and t.tag==r['tag']
        assert abs(t.score-r['Rscore'][j])<1e-6
        if not t.valid:continue
        b=v.loc[i]
        assert (b.sym[-9]=='C')==(r['d']==1)
        assert (b.prima,b.neto,b.estres,b.fin)==tuple(r[0][s] for s in ['prima','neto','estres','fin'])
        x=[r['vol'],np.log(r['ask31']),r['mercado']]
        sm,n,ix=neighbors(history,x)
        assert (sm==r['sumas'][j] or (np.isnan(sm) and np.isnan(r['sumas'][j]))) and n==r['nn'][j]
        r.update(S=int(r['tag']!=0),R=int(t.score>0),C=int(min(r['mov'],r['mercado'],r['escenario'])>0 and np.isfinite([r['mov'],r['mercado'],r['escenario']]).all()),M=int(sm>0))
        assert r['flags'][j]==r['R']+2*r['C']+4*r['M']
        if r['S']==0 and np.isfinite(x).all():
            history.append((i,x,b.neto))
        fixed=dict(muestra=lab,i=i,dia=b.dia,year=int(b.dia[:4]),mes=b.dia[:7],ticker=t.ticker,contrato=b.sym,tipo=t.tipo,original=b.neto,prima32=b.prima,base_estres=b.estres)
        obs.append(dict(**fixed,**{k:r[k] for k in ['S','R','C','M','E','mov','mercado','escenario','vol','ask31','pasos']},vecinos=' '.join(str(history[k][0]) for k in ix),suma=sm,pronostico_R=t.score,precio38=r.get(1,{}).get('prima'),neto38=r.get(1,{}).get('neto'),neto39=r.get(2,{}).get('neto')))
        for name in names:
            p=plan(r,name)
            data=r.get(p)
            assert not r['S'] or p==0
            rows.append(dict(**fixed,metodo=name,S=r['S'],ruta=p,trade=int(data is not None),entrada=(632,638,639)[p] if data else 0,**(data or dict(prima=0,sale=0,coste=0,fin=0,espera_bid=0,neto=0,estres=0))))
    df=pd.DataFrame(rows);xx=pd.DataFrame(obs)
    for k,name in enumerate(names):
        y=df.query('metodo==@name and trade==1')
        expected=list(map(int,rt['arms'+str(j)+str(k//4)].split(';')[k%4].split(',')))
        assert expected==[len(y),y.neto.sum(),y.neto.min() if len(y) else 0],(name,expected)
        assert (10000+y.neto.cumsum()-y.neto-y.prima-1>=0).all()
    assert list(xx[xx.S==0].i)==list(pd.read_csv(D/('rechazadas_'+lab+'.csv')).i)
    save(df,'detalle_'+lab);save(xx,'senales_'+lab)
    print(lab,len(xx),len(history),'controles OK')
    return df
def main():
    v=controls()
    o=verify14('V14','V14','PROTOCOLO.md')
    rt=js('V14.qc.json')['runtimeStatistics']
    assert sha('V14.datos').startswith(rt['mtHash']) and int(rt['chars'])==len(read('V14.datos'))
    days=[interpret(t) for t in read('V14.datos').split('|')]
    assert len(days)==203
    print('history',rt['learn14'])
    for j in (0,1):
        df=build(v,days,rt,j)
        if j==0:
            z=df.query("metodo=='E' and trade==1").set_index('i')
            g=o.groupby('i')
            assert g.size().index.equals(z.index) and (g.size()==2).all()
            assert (g.flujo.sum()==z.neto).all() and (g.sym.first()==z.contrato).all() and (g.anchura.sum()==z.coste).all()
            assert (g.minute.first()==z.entrada).all() and (g.minute.last()==z.fin).all()
            assert (g.prima.first()==z.prima).all() and (g.prima.last()==z.sale).all()
    print('OK')
if __name__=='__main__':main()
