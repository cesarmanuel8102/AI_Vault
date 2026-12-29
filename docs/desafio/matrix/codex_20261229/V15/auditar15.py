from ordenes import *
names=[''.join(k for j,k in enumerate('RQAP') if m&(1<<j)) or 'V14-E' for m in range(16)]+['D','DV','W36','W38','A38','QA38','E39','E40','A37','A38alt']
principal=['V14-E','R','Q','A','P','RQAP']
times=[632,636,637,638,639,640,641]
def readrows():
    rt=js('V15.qc.json')['runtimeStatistics']
    assert sha('V15.datos').startswith(rt['mtHash']) and int(rt['chars'])==len(read('V15.datos'))
    out={}
    for part in read('V15.datos').split('|'):
        v,*p=part.split('/')
        i,k,d,tag,vol,a,b,c,e,sign,*pred=v.split(',')
        assert len(p)==7 and len(pred)==6
        tr={}
        for t,f in zip(times,p):
            if f=='-':continue
            ask,bid,w,m,l=map(int,f.split(','))
            assert min(ask,bid)>0 and min(w,l)>=0 and m>t and t<m-l<=692
            tr[t]=dict(entrada=t,prima=ask,sale=bid,ancho=w,fin=m,demora=l,neto=bid-ask-2,estres=bid-ask-4-w/2)
        assert int(i) not in out
        out[int(i)]=dict(ticker=k,d=int(d),tag=int(tag),vol=float(vol),A=int(a),AQ=int(b),E=int(c),EQ=int(e),sign=int(sign),pred=[None if f=='x' else int(f)/1e6 for f in pred],tr=tr)
    assert len(out)==203 and sorted(out)==list(out)
    print(rt['learn15'])
    return out,rt
def regress(hist,x,d):
    if len(hist)<20 or sum(a[1]==d for a in hist)<5:return [None]*3
    a,b,y=np.array(hist).T
    z=(a-a.mean())/(a.std() or 1)
    new=(x-a.mean())/(a.std() or 1)
    values=[]
    for n in [4,2,3]:
        X=np.column_stack((np.ones(len(hist)),b,z,b*z))[:,:n]
        penalties=np.diag([0]+[5]*(n-1))
        beta=np.linalg.solve(X.T@X+penalties,X.T@y)
        values.append(round(np.dot(beta,[1,d,new,new*d][:n]),6))
    return values
def choose(r,key,pred):
    s=bool(r['tag'])
    tr=r['tr']
    if key in names[16:]:
        if key in ['D','DV']:
            score=pred[1 if key=='D' else 2]
            if score!=None and score<=0:return 0
            return 632 if s else 638 if r['E']==1 else 0
        if s:return 632
        if key.startswith('W'):return int(key[1:])+600
        if key=='A38':return 638 if r['A']==1 else 0
        if key=='QA38':return 638 if r['AQ']==1 else 0
        t=638 if key[0]=='E' else 636
        return 600+int(key[1:3]) if t in tr and r[key[0]]==1 else 0
    if 'R' in key and pred[0]!=None and pred[0]<=0:return 0
    if s:return 632
    t=636 if 'A' in key else 638
    feat=('A' if t==636 else 'E')+('Q' if 'Q' in key else '')
    if r[feat]!=1:return 0
    if 'P' not in key:return t
    if t not in tr:return 0
    return next((v for v in (t+1,t+2) if v in tr and tr[v]['prima']<tr[t]['prima']),0)
def controls():
    u=verify('V4','ref/TRES','ref/PROTOCOLO4.md')
    old=verify('V14','ref/V14','ref/PROTOCOLO.md')
    assert sha('ref/V14.datos').startswith(js('ref/V14.qc.json')['runtimeStatistics']['mtHash'])
    assert (u.groupby('i').size()==2).all()
    return u.groupby('i'),old.groupby('i')
def build(days,j,rt,v,old,live):
    lab=labels[j]
    ref=pd.read_csv('ref/senales_'+lab+'.csv').set_index('i')
    det=pd.read_csv('ref/detalle_'+lab+'.csv')
    h=[[],[]];sig=[];rec=[];legs=[]
    for i,r in days.items():
        if j and r['ticker']=='NVDA':continue
        tr=r['tr']
        if 632 not in tr:
            assert i not in ref.index and not tr
            continue
        b=ref.loc[i]
        s=int(bool(r['tag']))
        assert r['ticker']==b.ticker and s==b.S and r['d']==(1 if b.tipo=='call' else -1)
        assert s or r['E']==b.E
        assert tr[632]['neto']==b.original and tr[632]['prima']==b.prima32
        pred=r['pred'][j*3:j*3+3]
        expected=regress(h[s],r['vol'],r['d'])
        for a,y in zip(pred,expected):
            assert a==y or (a!=None and y!=None and abs(a-y)<1.1e-6)
        targets=dict(sentido=None if r['sign']==-1 else r['sign'],positivo=int(tr[641]['neto']>0) if 641 in tr else None)
        base=dict(muestra=lab,i=i,dia=b.dia,year=b.year,mes=b.mes,ticker=b.ticker,contrato=b.contrato,tipo=b.tipo,S=s,**targets)
        sig.append(dict(**base,log_vol=r['vol'],A=r['A'],AQ=r['AQ'],E=r['E'],EQ=r['EQ'],n=len(h[s]),R=pred[0],D=pred[1],DV=pred[2]))
        for t,l in tr.items():legs.append(dict(**base,**l))
        for key in names:
            t=choose(r,key,pred)
            assert t<=640
            info=tr[t] if t in tr else dict(entrada=0,prima=0,sale=0,ancho=0,fin=0,demora=0,neto=0,estres=0)
            rec.append(dict(**base,metodo=key,intento=t,trade=int(t in tr),**info))
        t=632 if s else 638
        if t in tr:h[s].append((r['vol'],r['d'],tr[t]['neto']))
    df=pd.DataFrame(rec);g=pd.DataFrame(sig);z=pd.DataFrame(legs)
    assert list(g.i)==list(ref.index)
    for key,bk in [('V14-E','E'),('E39','E39'),('W38','Espera')]:
        x=df[df.metodo==key].set_index('i')
        y=det[det.metodo==bk].set_index('i')
        for k in ['trade','neto','estres','entrada','prima','sale','fin']:
            assert (x[k]==y[k]).all(),(lab,key,k,x[x[k]!=y[k]].index)
    for k,key in enumerate(names):
        y=df[(df.metodo==key)&(df.trade==1)]
        check=list(map(int,rt['arms'+str(j)+str(k//4)].split(';')[k%4].split(',')))
        assert check==[len(y),y.neto.sum(),y.neto.min() if len(y) else 0],(lab,key,check)
        assert (10000+y.neto.cumsum()-y.neto-y.prima-1>=0).all()
    if not j:
        for gr,frame in [(v,z[z.entrada==632]),(old,df[(df.metodo=='V14-E')&(df.trade==1)]),(live,df[(df.metodo=='RQAP')&(df.trade==1)])]:
            x=frame.set_index('i')
            assert gr.size().index.equals(x.index) and (gr.size()==2).all()
            for y,key in [(gr.flujo.sum(),'neto'),(gr.prima.first(),'prima'),(gr.prima.last(),'sale'),(gr.minute.first(),'entrada'),(gr.minute.last(),'fin'),(gr.sym.first(),'contrato'),(gr.anchura.sum(),'ancho')]:
                assert (y==x[key]).all(),key
    for name,t in [('senales',g),('trayectorias',z),('detalle',df)]:save(t,name+'_'+lab)
    print(lab,len(ref),len(z),'OK',g[['sentido','positivo']].count().to_dict())
def main():
    v,old=controls()
    live=verify('V15','V15','PROTOCOLO.md').groupby('i')
    days,rt=readrows()
    for j in (0,1):build(days,j,rt,v,old,live)
if __name__=='__main__':main()
