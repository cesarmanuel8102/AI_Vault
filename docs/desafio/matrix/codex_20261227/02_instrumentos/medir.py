from pathlib import Path
from collections import Counter,defaultdict
import pandas as pd,numpy as np,hashlib,json,re
D=Path('../MatrixMultifamilia_20261226')
ARMS='ORI ATM ITM SEM DEB CRE SUB'.split()
ET='America/New_York'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def usd(x):return float(str(x).replace(',','').replace('$',''))
def extraer(arm,orders):
    inicio=min(pd.Timestamp(o['time']) for o in orders)
    peso=1 if arm=='SUB' else 100
    book=Counter();gross=fee=extra=debit=spr=0
    exp=[];strikes=[];spot=None;firma=[]
    fin=inicio;apertura=0;balance=0
    for o in orders:
        k=o['symbol']['value']
        if o['type']==6:raise ValueError('ejercicio')
        entry=o['tag'].startswith('E')
        if entry:
            spot=float(o['tag'].split('@')[1].split()[0])
            if pd.Timestamp(o['time'])!=inicio:raise ValueError('apertura_desfasada')
        quote=o.get('orderSubmissionData') or {}
        ask,bid=quote.get('askPrice',0),quote.get('bidPrice',0)
        for e in o['events']:
            if e['status'].lower() not in ('filled','partiallyfilled'):continue
            t=pd.Timestamp(e['time'],unit='s',tz='UTC');fin=max(fin,t)
            qty=e['fillQuantity'];f=e.get('orderFeeAmount',0)
            book[k]+=qty;gross-=peso*qty*e['fillPrice'];fee+=f
            if not (ask>=bid>0):
                if entry:raise ValueError('precio_invalido')
                extra=np.nan
            else:extra+=abs(qty)*peso*(ask-bid)/2
            if entry:
                if abs(qty)!=1:raise ValueError('cantidad')
                if t>inicio+pd.Timedelta(minutes=1):raise ValueError('entrada_tardia')
                apertura+=1;debit+=qty*(ask if qty>0 else bid);spr+=ask-bid
                balance+=peso*qty*e['fillPrice']+f
                firma.append(('+' if qty>0 else '-')+k.strip())
                if arm!='SUB':
                    m=re.search(r'(\d{6})[CP](\d{8})$',k)
                    if m is None:raise ValueError('simbolo')
                    exp.append((pd.Timestamp('20'+m[1])-inicio.tz_convert(ET).tz_localize(None).normalize()).days)
                    strikes.append(int(m[2])/1000)
    if any(book.values()) or not apertura:raise ValueError('sin_cierre')
    if arm in ('DEB','CRE') and apertura!=2:raise ValueError('faltan_patas')
    width=max(strikes)-min(strikes) if strikes else 0
    if arm=='SUB':
        risk=abs(debit)
        capital=max(abs(balance),risk)
    else:
        risk=100*(debit if debit>0 else width+debit)
        capital=max(risk,balance+(100*width if debit<0 else 0))
    if risk<=0 or abs(debit)<1e-8:raise ValueError('sin_riesgo')
    net=gross-fee
    return dict(inicio=inicio,fin=fin,minutos=(fin-inicio).total_seconds()/60,contrato=';'.join(sorted(firma)),spot=spot,dte=min(exp) if exp else 0,prima=debit,horquilla=spr/abs(debit),riesgo=risk,coste=capital,bruto=gross,fee=fee,neto=net,extra=extra,tension=net-fee-extra,ret=net/risk,money=(min(strikes,key=lambda st:abs(st-spot))/spot-1) if strikes else 0,ancho=width/spot)
def cinta():
    a=pd.read_csv('cinta.csv',dtype={'cuando':str}).set_index('id')
    a=a.loc[a.cuando.str[:8]<='20261218'].copy()
    assert len(a)==845
    old=pd.read_csv(D/'definitivo/episodios.csv')
    frozen=pd.read_csv(D/'definitivo/predicciones.csv')
    orig=old.loc[a.index].reset_index().merge(frozen[['inicio','contrato','matrix','tend','vol']],how='left',on=['inicio','contrato'],validate='one_to_one').set_index('id')
    assert (orig.familia==a.familia).all()
    a['v1congelada']=orig.matrix
    a['senal']=pd.to_datetime(a.cuando,format='%Y%m%d%H%M').dt.tz_localize(ET).dt.tz_convert('UTC')
    a['dia']=a.senal.dt.tz_convert(ET).dt.tz_localize(None).dt.normalize()
    a['corte']=a.dia.dt.to_period('Q').dt.start_time.dt.tz_localize(ET).dt.tz_convert('UTC')
    a['anio']=a.dia.dt.year
    b=[]
    for p in ['41245591','41593452']:
        m=pd.DataFrame(read(D/f'bench_{p}.json'),columns=['t','p'])
        m.index=pd.to_datetime(m.t,unit='s',utc=True).dt.normalize().dt.tz_localize(None)
        b.append(m.p[~m.index.duplicated()].sort_index())
    m=b[0];m=pd.concat([m,b[1][b[1].index>m.index.max()]*m.iloc[-1]/b[1].loc[m.index.max()]])
    z=pd.DataFrame(dict(tend=m.pct_change(28),vol=m.pct_change().rolling(28).std(),corto=m.pct_change(7),vol7=m.pct_change().rolling(7).std(),caida=m/m.rolling(63).max()-1))
    for k in z:a[k]=z[k].reindex(a.dia-pd.Timedelta(days=2),method='ffill',tolerance=pd.Timedelta(days=4)).values
    test=a.anio>2024
    assert a.loc[test,'v1congelada'].notna().all()
    assert np.allclose(a.loc[test,'tend'],orig.loc[test,'tend'])
    return a
def extraer_brazo(key,a):
    meta=read(key+'.id.json');q=read(key+'.qc.json');orders=read(key+'.orders.json')
    assert meta['sha256']==sha(key+'.py') and meta['protocol']==sha('PROTOCOLO.md')
    assert q['backtestId']==meta['backtestId'] and q['completed'] and q['progress']==1
    assert len(orders)==len(set(o['id'] for o in orders))==int(q['statistics']['Total Orders'])
    tagged=defaultdict(list);miss={};unknown=0
    for o in orders:
        m=re.match(r'^[EX](\d+)',o.get('tag') or '')
        if not m:
            if any(e['status'].lower() in ('filled','partiallyfilled') for e in o['events']):unknown+=1
            continue
        tagged[int(m[1])].append(o)
    rows=[]
    for i,ordlist in tagged.items():
        try:r=extraer(key,ordlist)
        except ValueError as err:miss[i]=str(err);continue
        assert r['inicio']==a.loc[i,'senal']+pd.Timedelta(minutes=1)
        rows.append(dict(id=i,arm=key,**r))
    if not rows:raise ValueError('sin registros '+key)
    b=pd.DataFrame(rows)
    stats=q['runtimeStatistics']
    dif=usd(q['statistics']['End Equity'])-usd(q['statistics']['Start Equity'])-b.neto.sum()
    df=abs(usd(stats['Fees']))-b.fee.sum()
    meta.update(arm=key,ordenes=len(orders),cierres=len(b),tardias=sum(b.minutos>60),omite=len(miss),sin_tag=unknown,delta=round(dif,4),dif_fee=round(df,4),saldo=usd(stats['Equity']),residuo=int(stats['MF2 residual']))
    meta.update({k:v for k,v in stats.items() if k.startswith('MF2 ')})
    flags=pd.DataFrame(index=a.index)
    flags['arm']=key
    flags['estado']=[miss.get(i,'cerrada' if i in tagged else 'sin_orden') for i in a.index]
    return b,meta,flags.reset_index()
def entrenamiento(a,c):return a[a.fin<c]
def estimar(s,t,mode,tail=False):
    old=mode=='v1'
    cols=['lado','logdias','logprima','logspread','logriesgo','tend','vol']
    if not old:cols+=['money','ancho','corto','vol7','caida','alineacion','coste_rel']
    cats=['familia'] if old else ['familia','arm']
    labels=[(k,l) for k in cats for l in sorted(s[k].unique())]
    def mat(z):return np.column_stack([z[cols].to_numpy(float)]+[(z[k]==l).to_numpy(float) for k,l in labels])
    x=mat(s);y=mat(t)
    w=1/s.groupby('id').id.transform('size').to_numpy(float)
    m=np.average(x,axis=0,weights=w);sd=np.sqrt(np.average((x-m)**2,axis=0,weights=w));sd[sd<1e-9]=1
    x=(x-m)/sd;y=(y-m)/sd
    target=s.cola.to_numpy(float) if tail else s.ret.to_numpy(float)
    mu=np.average(target,weights=w)
    beta=np.linalg.solve((x.T*w)@x+20*np.eye(x.shape[1]),(x.T*w)@(target-mu))
    return mu+y@beta,mu
def predecir(a):
    a=a.copy()
    a['cola']=a.ret<=-.50
    a['logriesgo']=np.log1p(a.riesgo);a['logdias']=np.log1p(a.dte)
    a['logspread']=np.log1p(a.horquilla);a['logprima']=np.sign(a.prima)*np.log1p(a.prima.abs())
    a['alineacion']=a.lado*a.corto
    a['coste_rel']=(a.horquilla*abs(a.prima)*np.where(a.arm=='SUB',1,100)+np.where(a.ancho>0,4,2))/a.riesgo
    out=[]
    for c in sorted(a.loc[a.anio>2024,'corte'].unique()):
        s=entrenamiento(a,c)
        t=a[a.corte==c].copy()
        assert s.fin.max()<t.inicio.min()
        orig=s[s.arm=='ORI']
        t['v1']=estimar(orig,t,'v1')[0]
        t['v2']=estimar(s,t,'v2')[0]
        prob,rate=estimar(s,t,'v2',True)
        t['prob']=np.clip(prob,0,1);t['base']=rate
        t['ajustada']=np.where((t.v2>0)&(t.prob<=rate),t.v2,-1.)
        t['rank']=t.ajustada-t.prob;t['sin']=1.
        t['n_entrenamiento']=s.id.nunique()
        assert np.isfinite(t[['prob','v2','v1','rank']]).all().all()
        out.append(t)
    return pd.concat(out)
def cuenta(x,k,stress):
    saldo=10000.;fin=None;out=[]
    for r in x.sort_values(['inicio',k,'familia','id','arm'],ascending=[True,False,True,True,True]).to_dict('records'):
        if not r[k]>0 or (fin is not None and r['inicio']<=fin) or r['coste']>saldo:continue
        pnl=r['tension'] if stress else r['neto']
        if not np.isfinite(pnl):raise ValueError('coste ausente')
        saldo+=pnl;fin=r['fin']
        out.append(dict(r,pnl=pnl,saldo=saldo))
    return pd.DataFrame(out,columns=list(x.columns)+['pnl','saldo'])

