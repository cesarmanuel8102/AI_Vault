from ref.auditar import D,save,signals,refdata,verify,labels,parse
from prep import *
import pandas as pd,numpy as np
D.mkdir(exist_ok=True)
names='V4 V11R A S E SE M SM EM SEM fS fE fSE fM fSM fEM fSEM min2 min3 fORB fPropio fFamilia'.split()
def fetch():
    rt=js('V13.qc.json')['runtimeStatistics']
    assert sha('V13.datos').startswith(rt['mtHash']) and len(read('V13.datos'))==int(rt['chars'])
    assert sha('ref/V12.datos').startswith(js('ref/V12.qc.json')['runtimeStatistics']['mtHash'])
    lines=read('V13.datos').split('|');old=read('ref/V12.datos').split('|')
    assert len(lines)==len(old)==203
    days={}
    for li,ll in zip(lines,old):
        i,*ts=li.split(';')
        u,*xx=ll.split(';')
        assert i==u and len(ts)==len(xx)
        i=int(i)
        pool=[]
        for item,prev in zip(ts,xx):
            k,*v=item.split(',')
            v=list(map(int,v))
            assert len(v) in (15,20)
            f,d,y,z,tag,orb,*other=v
            r=parse(prev)
            assert k==r['k'] and d in (-1,1) and (f&7)==r['flags'] and [y/1e6,z/1e6]==r['y'] and r['valid']==(len(v)==20)
            one,two,three=other[:3],other[3:6],other[6:9]
            row=dict(ticker=k,i=i,dia=signals[i][0],flags=f,original=bool(f&1),tipo='call' if d>0 else 'put',tag=tag,orb=orb,valid=r['valid'],R=r['y'],propio=one,fam=[two,three])
            if r['valid']:
                neto,prima,sp,hm,late=other[9:]
                assert neto==r['h'] and prima>0 and hm>=634 and late>=0
                row.update(h3=neto,prima=prima,estres=neto-2-sp/2,minuto=hm,demora=late)
            pool.append(row)
        assert sum(r['original'] for r in pool)==1
        days[i]=pool
    assert len(days)==203 and sum(map(len,days.values()))==629
    print('Historial V13',rt['learn13'])
    return days
def decision(t):
    b,=[r for r in t if r['original']]
    best=lambda w:min(t,key=lambda r:(-sum(r[a] for a in w),-r['score'],r['ticker']))
    rank=[best(w) for w in ['','S','E','SE','M','SM','EM','SEM']]
    top=rank[-1]
    result=[b,b if b['score']>0 else None]+rank+[b if all(b[a] for a in w) else None for w in (name[1:] for name in names[10:17])]
    result+=[top if top['votos']>=v else None for v in [2,3]]+[b if b['orb']>=1 else None,b if b['solo'] else None,b if b['familia'] else None]
    assert len(result)==22
    return result
def positive(t):
    n,usd,h=t
    return int(n>=5 and usd>0 and h>0)
def build(days,j):
    lab=labels[j];recs=[];candidates=[]
    rt=js('V13.qc.json')['runtimeStatistics']
    for i,raw in days.items():
        b,=[r for r in raw if r['original']]
        if j and b['ticker']=='NVDA':continue
        t=[]
        for r0 in raw:
            if j and r0['ticker']=='NVDA':continue
            r=dict(r0)
            u,v=r.pop('propio'),r.pop('fam')[j]
            s,e,m=int(r['tag']!=0),int(r['orb']==2),positive(u if u[0]>=5 else v)
            r.update(score=r.pop('R')[j],S=s,E=e,M=m,votos=s+e+m,n_propio=u[0],usd_propio=u[1],toques_propio=u[2],n_pares=v[0],usd_pares=v[1],toques_pares=v[2],solo=positive(u),familia=positive(v),fuente='propio' if u[0]>=5 else 'pares' if v[0]>=5 else 'escaso')
            t.append(r)
        pp=decision(t)
        for k,flag in [(2,2),(9,8),(1,32)]:
            assert [p for p in t if p['flags']&(flag<<j)]==([pp[k]] if pp[k] else [])
        candidates.extend(t)
        for name,p in zip(names,pp):
            active=bool(p and p['valid'])
            recs.append(dict(muestra=lab,i=i,dia=b['dia'],mes=b['dia'][:7],year=b['dia'][:4],metodo=name,original=b['ticker'],ticker=p['ticker'] if p else '-',tipo=p['tipo'] if p else '-',score=p['score'] if p else None,seleccion=int(bool(p)),trade=int(active),neto=p['h3'] if active else 0,**{k:p[k] if active else 0 for k in ['prima','estres','minuto','demora']}))
    df=pd.DataFrame(recs);c=pd.DataFrame(candidates)
    save(df,'detalle_'+lab);save(c,'ofertas_'+lab)
    for m,name in enumerate(names):
        sub=df[(df.metodo==name)&(df.trade==1)]
        a=rt['arms'+str(j)+str(m//4)].split(';')[m%4]
        assert list(map(int,a.split(',')))==[len(sub),sub.neto.sum(),sub.neto.min() if len(sub) else 0],(name,a)
    old=pd.read_csv('ref/detalle12_'+lab+'.csv')
    for name in ['V4','V11R','A']:
        for k in ['i','ticker','neto','estres','trade','prima','minuto']:
            x=df[df.metodo==name]
            y=old[old.metodo==name]
            vals=x[k]
            if name=='V11R' and k=='ticker':
                assert (x.loc[x.score.isna(),'trade']==0).all()
                vals=vals.where(vals!='-',x.original)
            assert vals.tolist()==y[k].tolist(),(lab,name,k)
    return df,c
def run():
    refdata()
    verify('V12ref','ref/V12','ref/PROTOCOLO12.md')
    native=verify('V13','V13','PROTOCOLO.md')
    days=fetch()
    assert native.side.cumsum().isin([0,1]).all()
    for j in [0,1]:
        df,c=build(days,j)
        if not j:
            sub=df[(df.metodo=='SEM')&(df.trade==1)].set_index('i')
            g=native.groupby('i')
            assert (g.flujo.sum()==sub.neto).all() and (g.side.size()==2).all()
            assert (g.prima.first()==sub.prima).all() and (g.minute.last()==sub.minuto).all()
            assert (sub.neto-2-g.anchura.sum()/2==sub.estres).all()
            assert (g.sym.first().str[-9].map({'C':'call','P':'put'})==sub.tipo).all()
            assert (g.sym.first().str[:-15].str.strip().replace({'META':'FB'})==sub.ticker.replace({'META':'FB'})).all()
        original=pd.read_csv(D/'ordenes_V4.csv')
        filt=df.query("metodo=='fS' and trade==1").set_index('i')
        t=original[original.i.isin(filt.index)].groupby('i')
        assert (t.side.size()==2).all() and (t.flujo.sum()==filt.neto).all()
        assert (t.prima.first()==filt.prima).all() and (t.minute.last()==filt.minuto).all()
        assert (t.sym.first().str[-9].map({'C':'call','P':'put'})==filt.tipo).all()
        assert (filt.neto-2-t.anchura.sum()/2==filt.estres).all()
        save(filt.assign(contrato=t.sym.first(),flujoV4=t.flujo.sum()).reset_index(),'prueba_filtro_'+labels[j])
        print(labels[j],len(c),c.valid.sum(),'OK',len(filt),t.flujo.sum().sum())
if __name__=='__main__':run()
