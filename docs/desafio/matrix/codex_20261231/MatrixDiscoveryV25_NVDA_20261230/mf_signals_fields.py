from math import log,sqrt,exp,pi,erf
import numpy as np
import mf_signals_econ as E
NA=np.nan
MARKETS=('NVDA','QQQ','SMH','SPY','AMD','AVGO','INTC','MSFT','AAPL','AMZN','TSLA','TSM')
def fivebar(bar):
    return sum(v[1] for v in bar)
def snap(b,t,j,side,K,keys,left,path,sizes,clock,news):
    m=t+j;s=b['NVDA'][m][0];r=b['NVDA'];s0=r[t][0]
    o=1 if side==1 else -1 if side==2 else (1 if s>=sum(K)/len(K) else -1)
    z={};rel=[];returns={}
    def ret(sym,h,at=m):
        a=b[sym]
        return 1e4*log(a[at][0]/a[at-h][0]) if at in a and at-h in a else NA
    for sym in MARKETS:
        for h in (5,15,30):
            y=ret(sym,h);returns[sym,h]=y
            z[sym+str(h)]=y
            if sym in MARKETS[:4]:z['abs_'+sym+str(h)]=abs(y)
        if sym in MARKETS[:4]:
            a=b[sym]
            v=1e4*log(a[m][0]/a[571][2]) if m in a and 571 in a else NA
            z['desde_open_'+sym]=v;z['abs_open_'+sym]=abs(v)
            z['sigma30_'+sym]=np.std([ret(sym,1,h) for h in range(m-29,m+1)])
        if sym!='NVDA':
            z['rel_'+sym]=o*(ret('NVDA',5)-ret(sym,5))
            if sym in MARKETS[1:7]:
                z['rel15_'+sym]=o*(ret('NVDA',15)-ret(sym,15))
                if sym in MARKETS[1:4]:
                    z['rel_sesion_'+sym]=o*(z['desde_open_NVDA']-z['desde_open_'+sym])
            if sym in ('QQQ','SMH','AMD','AVGO'):rel.append(ret(sym,5))
    refs=('QQQ','SMH','AMD','AVGO')
    z['dispersion']=np.std(rel);z['lider_previo']=(o if side!=4 else (1 if m-5 in r and r[m-5][0]>=sum(K)/len(K) else -1))*(ret('NVDA',5,m-5)-np.median([ret(k,5,m-5) for k in refs]))
    z['lider']=o*(ret('NVDA',5)-np.median(rel))
    z['amplitud']=np.mean([np.sign(ret(k,5)) for k in MARKETS[4:]])
    for sym in ('SMH','QQQ','AMD'):
        for lag in (5,10):
            z['rel_lag'+str(lag)+sym]=o*(ret('NVDA',5,m-lag)-ret(sym,5,m-lag))
    prices=np.array([r[k][0] if k in r else NA for k in range(m-30,m+1)])
    v=np.array([r[k][1] if k in r else NA for k in range(m-29,m+1)])
    dr=np.diff(np.log(prices))*1e4
    z['velocidad']=o*ret('NVDA',5)/5
    z['aceleracion']=o*(ret('NVDA',5)-ret('NVDA',5,m-5))/25
    z['trayecto']=o*1e4*log(s/s0)
    z['sigma10']=np.std(dr[-10:]);z['abs_media']=np.mean(abs(dr))
    z['subidas30']=np.mean(dr>0) if np.isfinite(dr).all() else NA
    z['rango30']=(s-min(prices))/max(1e-10,np.ptp(prices))
    z['eficiencia']=abs(np.sum(dr[-15:]))/max(np.abs(dr[-15:]).sum(),1e-8)
    z['rev_spot']=np.max(o*(prices[-16:]-s))*1e4/s
    z['vol_slot']=log(1+v[-5:].sum())-log(1+np.median(clock[m])) if len(clock[m])>=10 else NA
    z['cambio_vol']=log(1+v[-5:].sum())-log(1+v[-10:-5].sum())
    for h in (5,10,15,30):
        u=v[-h:];w=dr[-h:]
        z['vol_firmado'+str(h)]=o*(np.sign(w)@u)/max(u.sum(),1)
        z['realizada'+str(h)]=np.linalg.norm(w)
        z['vol_ratio'+str(h)]=u.sum()/max(1,v.sum()) if h!=30 else log(1+v.sum())
        z['vwap'+str(h)]=o*1e4*log(s*u.sum()/(u@prices[-h:])) if u.sum()>0 else NA
    x=np.array([ret('SMH',1,k) for k in range(m-29,m+1)])
    z['beta30']=np.mean((x-x.mean())*(dr-dr.mean()))/np.var(x) if np.var(x)>0 else NA
    z['sesgo15']=o*np.sign(dr[-15:]).mean()
    z['continuidad_spot']=sum(o*ret('NVDA',5,m-k)>0 for k in (0,5,10)) if np.isfinite(dr[-15:]).all() else NA
    bid,ask=path[j];mid=(bid+ask)/2
    origin=sum(path[0])/2
    z['bid_rel']=bid/origin;z['medio_rel']=mid/origin;z['ask_rel']=ask/origin
    z['prima_spot']=mid/(100*s);z['spread']=(ask-bid)/mid;z['friccion']=(ask-bid+2*len(keys))/mid
    z['pnl1']=(bid-path[1][1]-2*len(keys))/origin if 1 in path else NA
    z['pnl6']=(bid-path[6][1]-2*len(keys))/origin if 6 in path else NA
    hist=[(path[k][0],k) for k in range(6,j+1) if k in path]
    hi,peak=max(hist)
    z['retroceso']=(hi-bid)/origin;z['edad_pico']=j-peak
    z['rec_bid']=(bid-min(hist)[0])/origin
    z['bid15']=(bid-path[j-15][0])/origin if j-15 in path else NA
    def mm(h):return sum(path[h])/2 if h in path else NA
    z['curva_prima']=(mid-2*mm(j-5)+mm(j-10))/origin
    z['prima5']=(mid-mm(j-5))/origin;z['bid5']=(bid-path[j-5][0])/origin if j-5 in path else NA
    z['continuidad_prima']=sum(mm(j-k)>mm(j-k-5) for k in (0,5,10)) if all(j-k in path for k in (0,5,10,15)) else NA
    for a,c in enumerate((j//3,2*j//3,j)):
        l=(0,j//3,2*j//3)[a]
        z['bid_tramo'+str(a+1)]=(path[c][0]-path[l][0])/origin if l in path and c in path else NA
        z['spot_tramo'+str(a+1)]=o*ret('NVDA',c-l,t+c)
    def pressure(h):
        if h not in sizes:return NA
        return np.mean([(u[2]-u[3])/(u[2]+u[3]) for u in sizes[h]])
    z['presion']=pressure(j)
    z['presion5']=np.mean([pressure(h) for h in range(j-4,j+1)])
    for key,ii in [('tam_bid',2),('tam_ask',3),('vol_opcion',4)]:
        z[key]=log(1+sum(u[ii] for u in sizes[j]))
    minutes=left-j
    vals=[];intr=0
    for key,k,q in zip(keys,K,sizes[j]):
        call=key in ('c','C','U','I');sign=1 if call else -1
        p=E.mid(q);intr+=max(sign*(s-k),0.)
        sig=E.varfit(s,k,sign,p)
        if sig is None:continue
        d=log(s/k)/sig+sig/2;pdf=exp(-.5*d*d)/sqrt(2*pi)
        tau=sqrt(minutes/(252*390));vega=s*pdf*tau
        vals.append([sig/tau,.5*sign*(1+erf(sign*d/sqrt(2))),pdf/(s*sig),vega,-s*pdf*sig/2/minutes])
    z['extrinseco']=1-100*intr/mid
    z['dist_strike']=o*(s-np.mean(K))/s
    a=np.array(vals) if len(vals)==len(keys) else np.full((1,5),NA)
    iv,delta,gamma,vega,theta=a.T
    z['iv']=iv.mean();z['iv_vega']=(iv@vega)/vega.sum() if vega.sum()>0 else NA
    z['delta']=delta.sum();z['gamma']=gamma.sum();z['vega']=vega.sum();z['theta']=theta.sum()
    z['iv_real']=z['iv']-np.std(dr[-15:])*sqrt(252*390)/1e4
    dx=s-r[m-5][0] if m-5 in r else NA
    z['impacto_delta']=delta.sum()*dx*100/mid
    z['impacto_gamma']=.5*gamma.sum()*dx*dx*100/mid
    z['impacto_theta']=theta.sum()*500/mid
    z['resto_prima']=(mid-mm(j-5))/mid-z['impacto_delta']-z['impacto_gamma']-z['impacto_theta']
    z['titulares_hora'],z['titulares_dia'],z['resultados'],z['chips']=news(j)
    return z
