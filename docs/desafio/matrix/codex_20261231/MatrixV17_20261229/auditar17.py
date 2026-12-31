from control17 import *
from pathlib import Path
from mf_signals_v17 import NAMES
import ast
D=Path('resultado')
D.mkdir(exist_ok=True)
BASE=Path('D:/MatrixV16_20261229')
def check():
    m,q=js('V17.id.json'),js('V17.qc.json')
    assert sha('PROTOCOLO.md')=='388cf372b2eb4249c9b98aa5df1e107dba323c53d0c061ce034dfd6eb8350cf2'==m['protocol']
    assert sha('V17.py')==m['sha256'] and all(sha(k)==h for k,h in m['modules'].items())
    assert all(m[k]==q[k] for k in ['projectId','backtestId']) and q['completed'] and q['status']=='Completed.' and q['progress']==1
    rt=q['runtimeStatistics']
    for k in ['Remaining','invalid','missing','no_universe','stale_universe']: assert int(rt[k])==0,(k,rt[k])
    assert rt['LastDay']=='2026-12-28' and rt['YearDays']=='251,250,252,250,248' and int(rt['signals'])==1174
    for u in '01':
        assert sha('V17.'+u+'.datos').startswith(rt.get('hash'+u) or read('V17.'+u+'.sha256')) and len(read('V17.'+u+'.datos'))==int(rt['size'+u])
    assert sha(BASE/'V16.datos')=='c07dcee7229d518abc6df97e2197149f72e3a35e4d314e73346ec11007cfea2d'
    print('QC',m['projectId'],m['backtestId'],rt['YearDays'],rt['signals'])
    return q,rt
def plan(direct,call,alarm,e,persist,back):
    a=dict.fromkeys(NAMES,'b' if direct else 'w')
    if not alarm:return a
    if not direct:
        if persist:
            a['PersistirAmbos']='-'
            if not call:a['Persistir']='-'
    elif call:
        a.update(Cancelar='-',Esperar='w' if e==1 else '-',Invertir='i',Call33='c',Put33='p')
    else:a.update(Reanudar='w' if back else '-',VetarPut='-',DemorarPut='w')
    return a
def rebuild(q,rt):
    tape=sum([ast.literal_eval(read(f'mf_signals_{y}.py').split('=',1)[1]) for y in range(2022,2027)],[])
    assert len(tape)==1174
    orig=read(BASE/'V16.datos').split('|')
    tr=[];obs=[];matches=set();diffs=[]
    for u,lista in enumerate(['ORI','AMP']):
        lines=read(f'V17.{u}.datos').split('|')
        print(lista,'oportunidades',len(lines))
        ids=[]
        if not u:assert len(lines)==len(orig)==288
        for idx,l in enumerate(lines):
            header,a,b,put,cc,pp=l.split('/')
            k,t,d,tag,strike,e,alarm,persist,back,pk,err,*px=header.split(',')
            if not u:
                h,A,B=orig[idx].split('/')
                old=h.split(',')
                if [k,t,d,tag,strike,e,alarm,a,b]!=old[:6]+[old[13],A,B]:diffs.append([idx,l,orig[idx]])
            i=int(k);ids.append(i)
            day=tape[i][0];direct=int(tag)!=0;call=d=='1'
            e,alarm,persist,back,pk,strike=map(int,[e,alarm,persist,back,pk,strike])
            assert pp=='-' or put!='-'
            assert (put==cc==pp=='-') or (direct and call and alarm and a!='-')
            elig=(a!='-' and (direct or (e==1 and b!='-')))
            meta=dict(lista=lista,i=i,dia=day,ticker=t,original='call' if call else 'put',K=strike,S=int(direct),tag=int(tag),alerta=alarm,persistencia=persist,reanuda=back,confirma=e,putK=pk,estado=err)
            obs.append(dict(**meta,base=int(elig),b=a,w=b,i_put=put,c=cc,p=pp))
            if not elig:continue
            key=(i,t,d,strike)
            if not u:matches.add(key)
            meta['nueva']=int(key not in matches)
            op,s28,s31,s32,s37,s38,s92=map(int,px)
            if s28 and s31 and abs(s31-s28)>1:assert alarm==int(int(d)*(s31-s28)<0)
            if s28 and s37 and abs(s37-s28)>1:assert persist==int(int(d)*(s37-s28)<0) and back==int(int(d)*(s37-s28)>0)
            meta.update({j:v/10000 if v else np.nan for j,v in zip(['apertura','t28','t31','t32','t37','t38','t1132'],[op,s28,s31,s32,s37,s38,s92])})
            slots=dict(zip('bwicp',[a,b,put,cc,pp]))
            for nombre,r in plan(direct,call,alarm,e,persist,back).items():
                val=slots.get(r,'-')
                trade=int(val!='-')
                entry=ask=bid=w=end=lag=0
                if trade:
                    entry=dict(b=632,w=638,i=632,c=633,p=633)[r]
                    ask,bid,w,end,lag=map(int,val.split(','))
                    assert min(ask,bid)>0 and entry<end-lag<=692 and min(w,lag)>=0 and ask<=tape[i][5]+1e-8
                opposite=r in ('i','p')
                dato=dict(**meta,metodo=nombre,ruta=r,trade=trade,tipo='put' if opposite else meta['original'],strike=pk if opposite else strike,
                    entrada=entry,fin=end,demora=lag,prima=ask,sale=bid,ancho=w,neto=bid-ask-2*trade,estres=bid-ask-4*trade-w/2)
                for j,label in enumerate(['all','ex']):
                    if j and t=='NVDA':continue
                    tr.append(dict(**dato,universo=label))
        assert ids==sorted(set(ids))
    if diffs:print('Diferencias',len(diffs),diffs[:2])
    assert not diffs
    pd.DataFrame(obs).to_csv(D/'oportunidades.csv',index=False)
    data=pd.DataFrame(tr)
    for u,lista in enumerate(['ORI','AMP']):
        for j,label in enumerate(['all','ex']):
            sub=data[(data.lista==lista)&(data.universo==label)]
            for k,name in enumerate(NAMES):
                v=sub[(sub.metodo==name)&(sub.trade==1)]
                fields=rt[f'v{u}{j}{k//4}'].split(';')[k%4].split(',')
                assert list(map(int,fields))==[len(v),v.neto.sum(),v.neto.min()],(lista,label,name,fields)
                assert v.dia.is_unique and (10000+v.neto.cumsum()-v.neto>v.prima).all()
    fills(data[(data.universo=='all')&(data.lista=='ORI')],rt,q)
    data.to_csv(D/'libros.csv',index=False)
    return data
def stats(data):
    rng=np.random.default_rng(172912)
    weights=rng.multinomial(60,[1/60]*60,50000)
    months=pd.period_range('2022-01','2026-12',freq='M')
    def ci(delta):
        m=delta.groupby(pd.to_datetime(delta.index).to_period('M')).sum().reindex(months,fill_value=0).values
        v=weights @ m
        return np.round(np.percentile(v,[2.5,97.5]),2)
    rows=[];periods=[];alerts=[];matched=[];atrib=[];pri=[]
    for (lista,grupo),p in data.groupby(['lista','universo'],sort=False):
        base=p[p.metodo=='V14-E'].set_index('dia')
        ctl=p[p.metodo=='Cancelar'].set_index('dia')
        common=dict(lista=lista,universo=grupo)
        for name in NAMES:
            v=p[p.metodo==name].set_index('dia')
            assert v.index.equals(base.index)
            delta=v.neto-base.neto
            win=base.neto>0
            loss=base.neto<0
            omit=v.trade==0
            flip=(~omit)&(v.neto<=0)&win
            a,b=ci(delta);c,d=ci(v.estres-base.estres)
            vals=summary(v)
            rows.append(dict(**common,metodo=name,**vals,dif=delta.sum(),dif_estres=(v.estres-base.estres).sum(),omitidas=(win&omit).sum(),cambian=flip.sum(),sacrificadas=(win&(v.neto<=0)).sum(),sustituidas_ganan=(win&(v.neto>0)&(base.ruta!=v.ruta)).sum(),perdedoras_evitadas=(loss&omit).sum(),recuperadas=(loss&(v.neto>0)).sum(),ahorro_perdedoras=delta[loss].sum(),cambio_ganadoras=delta[win].sum(),sin_mejor=delta.sum()-delta.max(),IC025=a,IC975=b,estres025=c,estres975=d,peor_dia=v.neto.idxmin(),peor_activo=v.loc[v.neto.idxmin(),'ticker'],prima_total=v.prima.sum(),minutos=(v.fin-v.entrada).sum(),comisiones=2*vals['n']))
            if name in ['Invertir','Put33','Esperar','Call33','V14-E']:
                inc=v.neto-ctl.neto
                stressed=v.estres-ctl.estres
                mask=(base.original=='call')&(base.S==1)&(base.alerta==1)
                assert not inc[~mask].any()
                a,b=ci(inc);c,d=ci(stressed)
                pri.append(dict(**common,metodo=name,alertas=mask.sum(),ejecutadas=v.trade[mask].sum(),gana=(inc>0).sum(),pierde=(inc<0).sum(),neto=inc.sum(),estres=stressed.sum(),peor=inc.min(),sin_mejor=inc.sum()-inc.max(),IC025=a,IC975=b,estres025=c,estres975=d))
            for year,s in v.groupby(v.index.str[:4]):
                periods.append(dict(**common,metodo=name,year=year,n=s.trade.sum(),neto=s.neto.sum(),dif=delta.loc[s.index].sum(),estres=s.estres.sum()))
            for sym,s in v.groupby('ticker'):
                atrib.append(dict(**common,metodo=name,sym=sym,n=s.trade.sum(),neto=s.neto.sum(),dif=delta.loc[s.index].sum()))
        for (tipo,S,al),g in base.groupby(['original','S','alerta']):
            for flag,x in [('todas',g),('nuevas',g[g.nueva==1])]:
                if not len(x):continue
                def calc(end):
                    ret=(x[end]/x.t32-1)*10000
                    return [ret.count(),(ret<0).sum(),round(ret.mean(),2)]
                n,f,avg=calc('t38');n2,f2,avg2=calc('t1132')
                alerts.append(dict(**common,original=tipo,S=S,alerta=al,muestra=flag,n=len(x),ganan=(x.neto>0).sum(),neto=x.neto.sum(),estres=x.estres.sum(),n38=n,cae38=f,pb38=avg,n1132=n2,cae1132=f2,pb1132=avg2,peor=x.neto.min()))
        for tipo in ['call','put']:
            x=base[(base.S==1)&(base.original==tipo)].copy()
            x['r0']=1e4*(x.t28/x.apertura-1)
            x['r1']=1e4*(x.t38/x.t32-1)
            x['r2']=1e4*(x.t1132/x.t32-1)
            for dia,a in x[x.alerta==1].iterrows():
                y=x[(x.alerta==0)&(x.ticker==a.ticker)].dropna(subset=['r0'])
                if not len(y) or pd.isna(a.r0):continue
                b=y.loc[(y.r0-a.r0).abs().idxmin()]
                matched.append(dict(**common,tipo=tipo,sym=a.ticker,dia=dia,control=b.name,impulso=a.r0,impulso_c=b.r0,ret38=a.r1,ret38_c=b.r1,ret1132=a.r2,ret1132_c=b.r2,neto=a.neto,neto_c=b.neto))
    for k,g in dict(resumen=rows,anual=periods,trayectoria=alerts,pares=matched,por_activo=atrib,contraste=pri).items():
        df=pd.DataFrame(g)
        df.to_csv(D/(k+'.csv'),index=False)
        if k=='resumen':print(df[df.lista=='ORI'][['universo','metodo','n','neto','dif','estres','peor','dd','omitidas','cambian','recuperadas']].to_string(index=False))
        if k=='contraste':print(df[df.metodo=='Invertir'].to_string(index=False))
if __name__=='__main__':
    q,rt=check()
    data=rebuild(q,rt)
    stats(data)

