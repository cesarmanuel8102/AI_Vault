from prep import *
import pandas as pd, numpy as np, sys
from collections import defaultdict
D=Path('resultado')
panel=pd.read_csv('ref/panel.csv')
prev={int(s.split()[0]):s.split() for s in js('ref/LIQ.log.json')}
alts=pd.read_csv('ref/alternativas.csv')
reps=alts.loc[alts.representante].copy()
assert len(reps)==706 and len(alts[alts.tipo=='ATM'])==2217 and reps.admisible.sum()==582
assert not reps.duplicated(['i','ticker']).any()
bench=pd.read_csv('ref/operaciones.csv').query("brazo=='AMP'")
assert len(bench)==55 and bench.neto.sum()==470
def equal(a,b):return abs(a-b)<1.e-6
def save(t,k):t.to_csv(D/(k+'.csv'),index=False,float_format='%.10g')
common=pd.read_csv('ref/comparables.csv').dropna(subset=['EV_estimado','ESC_estimado','EXT_estimado'])
keys=['i','ticker','tipo']
assert len(common)==536 and (common.neto>0).sum()==202
def decode(tag):
    text=read(tag+'.datos')
    rt=js(tag+'.qc.json')['runtimeStatistics']
    assert int(rt['chars'])==len(text) and sha(tag+'.datos').startswith(rt['mtHash'])
    assert int(rt['learned'])==582
    rows=[]
    def num(x):return float(x) if x!='-' else np.nan
    for line in text.split('|'):
        i,k,f,rank,actual,pnl,hit,p,r,n,z,c1,c2,size=line.split(',')
        rows.append(dict(i=int(i),ticker=k,tipo=f,orden=int(rank),opera=int(actual),netQC=num(pnl),hit=num(hit),p=float(p),r=float(r),ndias=int(n),z=float(z),c1=num(c1),c2=num(c2),sombra=int(size)))
    df=pd.DataFrame(rows).merge(reps,on=keys,validate='one_to_one').merge(common[keys].assign(comun=True),on=keys,how='left')
    df['comun']=df.comun.notna()
    df['brazo']=tag
    df['fechaQ']=pd.to_datetime(df.dia).dt.to_period('Q')
    df['amplitud']=df.groupby('i').i.transform('size')
    assert len(df)==706 and df.comun.sum()==536 and (df.admisible==df.netQC.notna()).all()
    assert (df.netQC[df.admisible]==df.neto[df.admisible]).all()
    assert df.loc[df.admisible,'hit'].notna().all()
    df['candidato']=(df.orden==1).astype(int)
    if tag in ('REF','TRES'):assert np.allclose(df.z,df.pred,rtol=0,atol=1e-6)
    for (q,kind),d in df.groupby(['fechaQ','tipo']):
        past=df[(df.tipo==kind)&(df.fechaQ<q)&df.admisible]
        res=(past.hit-past.p).groupby(past.i).mean()
        assert (d.ndias==len(res)).all()
        shift=res.sum()/(20+len(res)) if tag in ('PRO','DOS') else 0.
        assert np.allclose(d.r,np.clip(d.p+shift,0,1),atol=2e-6,rtol=0)
    for i,d in df.groupby('i'):
        if tag=='TRES':
            g=d.sort_values(['pred','ticker'],ascending=[False,True]) if len(d)>=3 else d.iloc[:0]
        else:g=d[d.z>d.c1].sort_values('impulso',ascending=False)
        assert g.ticker.tolist()[:2]==d[d.orden>0].sort_values('orden').ticker.tolist(),(tag,i)
    ok=df.admisible&(df.orden==1)
    if tag!='TRES':ok&=df.z>df.c2
    assert (ok==df.opera.astype(bool)).all()
    assert not ((df.sombra!=0)&(~df.admisible|(df.orden==0))).any()
    if tag=='TRES':
        ords=pd.read_csv('ref/altas_ORD.csv')
        valid=ords[ords.i.isin(df[df.amplitud>=3].i)]
        def as_set(d):return set(map(tuple,d[keys+['neto']].values))
        assert as_set(df[df.opera==1])==as_set(valid)
    save(df,'pred_'+tag)
    return df


def money(v):return float(str(v).replace('$','').replace(',',''))
def verify(tag,book):
    root='ref/' if tag=='AMP' else ''
    q=js(root+tag+'.qc.json')
    meta=js(root+tag+'.id.json')
    orders=js(root+tag+'.orders.json')
    rt=q['runtimeStatistics']
    assert q['completed'] and q['progress']==1 and rt['LastDay']=='2026-12-24'
    assert all(q[k]==meta[k] for k in ['projectId','backtestId'])
    assert meta['sha256']==sha(root+tag+'.py') and meta['protocol']==sha(root+'PROTOCOLO.md')
    assert all(sha(f)==v for f,v in meta['modules'].items())
    assert rt['countRows']=='4322' and rt['countLabels']=='881'
    assert rt['Remaining']==rt['invalid']==rt['missing']==rt['no_universe']==rt['stale_universe']=='0' and money(rt['Holdings'])==0
    assert rt['considered']=='2217' and rt['vacant']=='686'
    assert len({o['id'] for o in orders})==len(orders)==int(q['statistics']['Total Orders'])
    picked={r['i']:r for r in book[book.opera==1].to_dict('records')}
    tried=int(book.candidato.sum())
    group=defaultdict(list)
    for o in sorted(orders,key=lambda z:z['id']):
        side,i,kind=o['tag'].split('|')
        assert kind in ('ATM','ITM') and side in ('E','X')
        group[int(i)].append(o)
    original={i for i in prev if prev[i][4]!='CASH'}
    assert len(original)==55 and original.isdisjoint(picked) and set(group)==original|set(picked)
    rec=[];balance=10000
    for i,os in sorted(group.items()):
        row=panel.loc[i];new=i in picked
        z=picked.get(i)
        name=z['ticker'] if new else row.ticker
        side=None if new else row.lado
        kind=z['tipo'] if new else prev[i][4]
        ent,exit=os
        assert ent['symbol']['id']==exit['symbol']['id']
        sym=ent['symbol']['value']
        match=re.search(r'(\d{6})([CP])(\d{8})$',sym)
        assert match and match[1]==row.dia.replace('-','')[2:] and (new or (1 if match[2]=='C' else -1)==side)
        assert sym.split()[0]==('META' if name=='FB' else name),(i,name,sym)
        info=[];cross=0.
        for o,d,s in [(ent,1,'E'),(exit,-1,'X')]:
            assert o['type']==0 and o['quantity']==d and o['tag']==f'{s}|{i}|{kind}'
            e=o['events'][-1]
            assert e['orderId']==o['id'] and e['status']=='filled' and equal(e['fillQuantity'],d) and equal(e['orderFeeAmount'],1)
            assert sum(int(a['fillQuantity']!=0) for a in o['events'])==1
            ts=pd.Timestamp(e['time'],tz='UTC',unit='s').tz_convert('America/New_York')
            assert str(ts.date())==row.dia and ts==pd.Timestamp(o['time'])
            t=ts.hour*100+ts.minute
            a=o['orderSubmissionData']
            bid=a['bidPrice']*100;ask=a['askPrice']*100
            assert 0<bid<=ask and equal(e['fillPrice']*100,ask if d==1 else bid)
            cross+=(ask-bid)/2
            if new:
                assert bid>0 and ask>=bid
            info.append((t,e['fillPrice']))
        (a,px),(b,py)=info
        assert a==1032 and a<b<=1259 and px*100<=row.D+1.e-6 and balance>=px*100+1
        pnl=round((py-px)*100-2,6)
        balance+=pnl
        if new:
            assert equal(z['neto'],pnl) and equal(z['cruce'],cross)
        rec.append(dict(brazo=tag,i=i,dia=row.dia,mes=row.dia[:7],anio=row.dia[:4],ticker=name,grupo=z['grupo'] if new else row.grupo,nueva=new,tipo=kind,contrato=sym,entrada=a,salida=b,compra=px,venta=py,medio=pnl+cross+2,cruce=cross,neto=pnl,estres=pnl-cross-2,saldo=balance))
    t=pd.DataFrame(rec)
    assert equal(balance,money(rt['Equity'])) and equal(balance,money(q['statistics']['End Equity'])) and equal(-money(rt['Fees']),len(orders))
    sm=dict(brazo=tag,proyecto=meta['projectId'],backtest=meta['backtestId'],sha=meta['sha256'],ordenes=len(orders),intentos_extra=tried,altas=len(picked),saldo=balance)
    print(tag,'n',len(rec),'altas',len(picked),'neto',balance-10000,'peor',t.neto.min(),'extra',t[t.nueva].neto.sum())
    return t,sm
def compare(a,b):
    fields=['i','dia','ticker','tipo','contrato','entrada','salida','compra','venta','neto','cruce']
    pd.testing.assert_frame_equal(a[fields].reset_index(drop=True),b.loc[~b.nueva,fields].reset_index(drop=True),check_dtype=False)
if __name__=='__main__':
    for tag in sys.argv[1:]:
        df=decode(tag)
        t,sm=verify(tag,df)
        compare(bench,t)
        save(t,'ordenes_'+tag)
