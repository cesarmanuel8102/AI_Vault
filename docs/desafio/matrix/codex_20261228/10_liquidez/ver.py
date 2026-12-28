from auditar import *
def stamp(event):
    return pd.Timestamp(event['time'],unit='s',tz='UTC').tz_convert('America/New_York')
def minute(t):return t.hour*60+t.minute
def proposal_table():
    panel=pd.read_csv('ref/panel.csv')
    sc={int(t.split()[0]):t.split() for t in js('ref/SCAN.logs.json')}
    proposals=[];rows=[]
    for line in js('LIQ.log.json'):
        i,reason,base,pick,actual,trigger,end,seen,again=line.split()
        i=int(i)
        ref=panel.loc[i]
        prev=sc[i]
        assert reason==prev[2] and base==prev[3],(i,line,prev)
        traded=prev[4]
        good={}
        def quote(kind,values,when,prior=None):
            bid,ask,nb,na,v,p,flag=values.split(',')
            b,a=int(bid),int(ask)
            assert min(int(nb),int(na),b)>0 and b<=a
            gap=a-b
            if flag=='pass':
                assert gap<=10 and gap<=.025*(a+b)+1.e-7 and int(v)>0 and float(p)+1.e-7>=gap+2
                if prior is not None:assert gap<=2*max(1,prior)
            rows.append(dict(i=i,dia=ref.dia,ticker=ref.ticker,inst=kind,hora=when,bid=b/100,ask=a/100,nb=nb,na=na,vol=v,pronostico=float(p),motivo=flag))
            return flag,gap,float(p)
        checks={}
        if seen!='-':
            for item in seen.split(';'):
                kind,x=item.split(',',1)
                flag,gap,p=quote(kind,x,'10:31')
                checks[kind]=flag
                if flag=='pass':good[kind]=(gap,p)
        assert (not good and pick=='CASH') or (pick in good and good[pick][1]>=max(y[1] for y in good.values())-1.e-6)
        fail='none' if base=='CASH' else checks.get(base,'no_quote')
        if again!='-':
            flag,gap,p=quote(pick,again,'10:32',good[pick][0])
            assert (actual==pick)==(flag=='pass')
            fail=flag
        elif actual!='CASH':raise ValueError('sin revalidación')
        elif pick!='CASH':fail=reason if reason!='ok' else 'no_entry'
        proposals.append(dict(i=i,dia=ref.dia,ticker=ref.ticker,grupo=ref.grupo,SCAN=traded,LIQ=actual,primera=base,filtrada=pick,motivo=fail,h3=int(trigger),salida=int(end)))
    p=pd.DataFrame(proposals).set_index('i').sort_index()
    assert (p.dia.min(),p.dia.max())==('2024-01-02','2026-12-24') and p.dia.is_unique and p.grupo.value_counts().to_dict()=={'P':105,'S':644}
    assert len(p)==749 and p.index.is_unique and (p.SCAN!='CASH').sum()==148
    r=js('LIQ.qc.json')['runtimeStatistics']
    assert r['countRows']=='4322' and r['countLabels']=='881'
    save(p.reset_index(),'senales');save(pd.DataFrame(rows),'filtro')
    return p
def refs(k):
    pre='ref/' if k=='SCAN' else ''
    info=js(pre+k+'.id.json');q=js(pre+k+'.qc.json');rt=q['runtimeStatistics']
    assert info['sha256']==sha(pre+k+'.py')
    assert info['protocol']==sha(pre+'PROTOCOLO.md')
    assert all(sha(f)==h for f,h in info['modules'].items())
    assert rt['LastDay']=='2026-12-24' and (k=='AUD' or rt['missing']=='0')
    assert q['completed'] and q['progress']==1 and all(q[z]==info[z] for z in ('projectId','backtestId'))
    assert rt['Remaining']==rt['invalid']=='0' and usd(rt['Holdings'])==0.
    orders=js(pre+k+'.orders.json')
    assert len({x['id'] for x in orders})==len(orders)==int(q['statistics']['Total Orders'])
    return orders,q,dict(arm=k,proyecto=info['projectId'],backtestId=info['backtestId'],sha256=info['sha256'],ordenes=len(orders),equity=usd(q['statistics']['End Equity']),abiertas=rt['Remaining'])
def limited(k):
    out={};rs=[]
    for line in js(k+'.log.json'):
        j,kind,state,trig,exit_req,*path=line.split()
        quotes={}
        for pt in path:
            tm,val=pt.split(':')
            if val=='-':continue
            b,a,nb,na=map(int,val.split(','))
            assert min(b,nb,na)>=1 and b<=a
            quotes[int(tm)]=(b/100,a/100)
            rs.append(dict(arm=k,i=int(j),t=int(tm),bid=b/100,ask=a/100,nb=nb,na=na))
        out[int(j)]=(kind,state,int(trig),int(exit_req),quotes)
    save(pd.DataFrame(rs),'cotizaciones_'+k)
    return out
def check(k,p):
    orders,q,m=refs(k);rt=q['runtimeStatistics']
    lim=k in ('LIM','BOTH')
    ref='SCAN' if k in ('LIM','SCAN') else 'LIQ'
    plans=p[p[ref]!='CASH']
    panel=pd.read_csv('ref/panel.csv')
    path=limited(k) if lim else {}
    if lim:
        # LEAN reemplaza la etiqueta al cancelar. Identificar por fecha ET y contrato
        # del brazo de referencia, y verificar la orden por cotización y límite.
        by_day={r.dia:i for i,r in plans.iterrows()}
        assert len(by_day)==len(plans)
        orig=js(('ref/' if ref=='SCAN' else '')+ref+'.orders.json')
        symbols={int(o['tag'].split('|')[1]):o['symbol']['id'] for o in orig if o['quantity']==1}
        for o in orders:
            i=by_day[str(pd.Timestamp(o['time']).tz_convert('America/New_York').date())]
            assert symbols[i]==o['symbol']['id']
            if o['tag']=='timeout or H3':
                assert o['events'][-1]['status']=='canceled' and o['type']==1 and abs(o['quantity'])==1
                o['tag']=('B' if o['quantity']==1 else 'S')+'|'+str(i)+'|'+plans.loc[i,ref]
            assert int(o['tag'].split('|')[1])==i
    groups=defaultdict(list)
    for o in sorted(orders,key=lambda x:x['id']):groups[int(o['tag'].split('|')[1])].append(o)
    assert set(groups)==set(plans.index)
    if lim:
        assert set(groups)==set(path) and rt['countRows']=='4322' and rt['countLabels']=='881'
    trades=[];events=[];nfail=0;nforce=0
    for i,os in groups.items():
        z=panel.loc[i];kind=p.loc[i,ref]
        assert kind in ('ATM','ITM')
        if lim:assert path[i][0]==kind
        filled=[];fees=0.;pnl=0.;mid=0.;cost=0.;canceled=[];tags=[]
        for o in os:
            side,j,g=o['tag'].split('|')
            assert int(j)==i and g==kind
            tags.append(side)
            sym=o['symbol']['value']
            m0=re.search(r'(\d{6})([CP])\d{8}$',sym)
            assert m0 and m0[1]==z.dia.replace('-','')[2:] and (1 if m0[2]=='C' else -1)==z.lado
            assert sym.split()[0]==('META' if z.ticker=='FB' else z.ticker)
            sent=pd.Timestamp(o['time']).tz_convert('America/New_York');t=minute(sent)
            assert str(sent.date())==z.dia
            buy=side in ('B','E')
            assert o['quantity']==(1 if buy else -1)
            if buy:assert t==632
            fs=[e for e in o['events'] if e['status'].lower() in ('filled','partiallyfilled')]
            event=dict(arm=k,i=i,dia=z.dia,id=o['id'],tipo=side,contrato=sym,enviado=t,estado=o['events'][-1]['status'])
            if side in ('B','S'):
                assert lim
                entry=path[i][4]
                if side=='S':assert t==(path[i][3]//100)*60+path[i][3]%100
                b0,a0=entry[t]
                limpx=float(o['limitPrice'])
                event.update(limite=limpx,bid_envio=b0,ask_envio=a0)
                assert same(limpx,(round((b0+a0)*100)+(0 if buy else 1))//2/100),(k,i,limpx,b0,a0)
                if not fs:
                    assert event['estado'].lower()=='canceled'
                    ce=stamp(o['events'][-1]);ct=minute(ce)
                    assert t<ct<=t+2
                    event['cierre']=ct
                    canceled.append(side)
                    for u in range(t+1,ct+1):
                        if u in entry:assert (entry[u][1]>=limpx if buy else entry[u][0]<=limpx),(k,i,t,u,limpx,entry[u])
                    events.append(event)
                    continue
            assert len(fs)==1
            e=fs[0];ft=stamp(e);u=minute(ft);px=e['fillPrice']
            assert e['fillQuantity']==o['quantity'] and same(e['orderFeeAmount'],1) and str(ft.date())==z.dia
            if side in ('B','S'):
                assert t<u<=t+2 and same(px,limpx)
                b,a=entry[u]
                assert a<limpx if buy else b>limpx
                if buy and path[i][2]:assert u<=path[i][2]//100*60+path[i][2]%100
            else:
                a=o['orderSubmissionData']['askPrice'];b=o['orderSubmissionData']['bidPrice']
                assert t==u and a>=b>0 and same(px,a if buy else b),(k,i,px,a,b)
                if lim:assert side=='X' and 'S' in canceled and t>=events[-1]['cierre']
            event.update(cierre=u,precio=px,bid_fill=b,ask_fill=a)
            events.append(event);filled.append((side,sym,u,px))
            fees+=1
            mid+=(1 if not buy else -1)*50*(a+b)
            pnl+=(1 if not buy else -1)*100*px
            cost+=50*(a-b)
        if not filled:
            assert lim and tags==['B'] and canceled==['B'] and path[i][1]=='not_filled'
            nfail+=1
            continue
        assert len(filled)==2 and filled[0][1]==filled[1][1] and filled[1][2]>filled[0][2]
        if lim:
            assert path[i][1]=='done' and tags in (['B','S'],['B','S','X'])
            nforce+=int(tags[-1]=='X')
        else:assert tags==['E','X']
        assert filled[0][3]*100<=z.D+1.e-6
        trades.append(dict(arm=k,i=i,dia=z.dia,mes=z.dia[:7],anio=z.dia[:4],ticker=z.ticker,grupo=z.grupo,inst=kind,contrato=filled[0][1],entrada=filled[0][2],salida=filled[1][2],compra=filled[0][3],venta=filled[1][3],fin=filled[1][0],medio=mid,ejecucion=mid-pnl,fee=fees,neto=pnl-fees,tension=pnl-2*fees-cost))
    t=pd.DataFrame(trades)
    assert same(t.neto.sum()+10000,m['equity']) and same(t.fee.sum(),-usd(rt['Fees']))
    assert len(t)+nfail==len(groups)
    if lim:
        assert len(t)==int(rt['buys']) and nfail==int(rt['expired']) and nforce==int(rt['cross']) and len(t)-nforce==int(rt['passive'])
    m.update(intentos=len(groups),canceladas=nfail,cierres=len(t),forzadas=nforce)
    print(k,m['intentos'],nfail,len(t),nforce,round(t.neto.sum(),2),round(t.neto.min(),2),round(t.tension.sum(),2))
    return t,pd.DataFrame(events),m
if __name__=='__main__':
    p=proposal_table()
    for k in ('SCAN','LIQ','LIM','BOTH'):
        if k in ('SCAN','LIQ') or Path(k+'.log.json').exists():check(k,p)
