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
def decode(tag):
    text=read(tag+'.datos')
    rt=js(tag+'.qc.json')['runtimeStatistics']
    assert int(rt['chars'])==len(text) and sha(tag+'.datos').startswith(rt.get('mtHash',''))
    assert int(rt['learned'])==582
    fields=['nfit','estimado','p','pt','p0','pt0']
    rows=[]
    for item in text.split('|'):
        i,k,kind,chosen,actual,net,y,c,*tail=item.split(',')
        r=dict(i=int(i),ticker=k,tipo=kind,candidato=int(chosen),opera=int(actual),netQC=float(net) if net!='-' else np.nan,cola=int(tail[0]) if tail and tail[0]!='-' else np.nan)
        assert r['opera']<=r['candidato']
        for prefix,vec in [('',y),('transfer_',c)]:
            if vec=='-':continue
            vals=list(map(float,vec.split(':')))
            assert len(vals)==6
            r.update(zip([prefix+f for f in fields],vals))
        rows.append(r)
    df=pd.DataFrame(rows).merge(reps,on=['i','ticker','tipo'],validate='one_to_one')
    assert len(df)==706 and df.groupby('i').candidato.sum().max()<=1
    assert (df.admisible==df.netQC.notna()).all() and (df.loc[df.admisible].netQC==df.loc[df.admisible].neto).all()
    assert not (df.opera.astype(bool)&~df.admisible).any()
    df['brazo']=tag
    df['periodo']=pd.to_datetime(df.dia).dt.to_period('Q')
    for prefix,key in [('', 'ticker' if tag=='EXT' else None),('transfer_','grupo')]:
        if prefix and tag!='EXT':continue
        for (period,name),d in df.groupby(['periodo',key if key else 'brazo']):
            h=df[(df.periodo<period)&df.admisible]
            if key:h=h[h[key]!=name]
            n=len(h)
            if n<20 or (h.neto>0).nunique()<2:
                assert d[prefix+'nfit'].isna().all()
            else:
                assert (d[prefix+'nfit']==n).all()
                assert np.allclose(d[prefix+'p0'],(h.neto>0).mean(),atol=1e-6)
                if tag!='EV':assert np.allclose(d[prefix+'pt0'],h.cola.mean(),atol=1e-6)
    for i,block in df.groupby('i'):
        g=block[block.estimado>0]
        if tag in ('COL','EXT'):g=g[g.pt<=g.pt0]
        sel=g.sort_values(['estimado','ticker'],ascending=[False,True]).ticker.to_list()[:1]
        assert sel==block[block.candidato==1].ticker.to_list(),(i,tag,sel)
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
