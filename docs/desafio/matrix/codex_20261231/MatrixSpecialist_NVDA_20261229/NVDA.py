from AlgorithmImports import *
import mf_signals_model as lab
from collections import Counter,defaultdict
import numpy as np,hashlib
def flat(a):
    return ','.join(str(int(x)) if x==int(x) else str(round(float(x),7)) for x in a)

class MatrixSpecialistNVDA(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,1,1)
        self.set_end_date(2026,12,28)
        self.set_cash(10000)
        self.set_time_zone('America/New_York')
        self.syms={s:self.add_equity(s,Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol for s in lab.ALL}
        self.days_=Counter()
        self.count_=Counter()
        self.cover_=defaultdict(lambda:[0]*9)
        self.current_=None
        self.q_=None
        self.rows_=[]
        self.model_=None
        self.audit_=[]
        self.month_=defaultdict(lambda:np.zeros(70))
        self.slot_=defaultdict(lambda:np.zeros(70))
        self.first_=set()
        self.pending_={}
        self.seen_=set()
        self.hash_=hashlib.sha256()
    def nextday_(self,day):
        self.finishday_()
        self.current_=day
        self.days_[day.year]+=1
        self.bars_={s:{} for s in lab.ALL}
        self.seen_=set()
        self.market_close_=self.securities[self.syms['SPY']].exchange.hours.get_next_market_close(self.time,False)
        assert self.market_close_.date()==day
        self.close_=self.market_close_.hour*60+self.market_close_.minute
        self.date_=day.year*10000+day.month*100+day.day
        self.monthcode_=self.date_//100
        q=day.year*4+(day.month-1)//3
        if self.q_!=q:
            self.q_=q
            self.rows_=[r for r in self.rows_ if r[0]>=q-8]
            if day.year>=2022:
                self.model_,stat=lab.train(self.rows_,q)
                assert stat[-1]<self.date_
                self.audit_.append('F,'+flat([q,self.date_,*stat]))
    def finishday_(self):
        if self.current_ is None:return
        for i,m in enumerate(lab.SLOTS):
            if m not in self.seen_:
                for s in lab.ALL:
                    z=self.cover_[self.current_.year,s,i]
                    z[0]+=1
                    z[1 if m+60>self.close_ else 2]+=1
        for s,i in self.pending_:
            self.cover_[self.current_.year,s,i][4]+=1
        self.pending_.clear()
    def begin_(self,data,m):
        i=lab.SLOTS.index(m)
        good={}
        for s in lab.ALL:
            z=self.cover_[self.current_.year,s,i];z[0]+=1
            if m+60>self.close_:
                z[1]+=1
                continue
            b=self.bars_[s]
            good[s]=571 in b and all(k in b for k in range(m-30,m+1))
            if not good[s]:z[2]+=1
            quote=data.quote_bars.get(self.syms[s])
            if quote is not None and not quote.is_fill_forward and quote.end_time==self.time and quote.bid is not None and quote.ask is not None and 0<float(quote.bid.close)<=float(quote.ask.close) and min(quote.last_bid_size,quote.last_ask_size)>0:
                z[6]+=1
            if good[s]:z[7]+=1
        if m+60>self.close_:return
        for j,s in enumerate(lab.ASSETS):
            if not good[s]:continue
            z=self.cover_[self.current_.year,s,i]
            if not all(good[k] for k in lab.CTX):
                z[3]+=1
                continue
            x=lab.transform(self.bars_,s,m,i)
            pred=lab.forecast(self.model_,x,i) if j==0 and self.model_ is not None else None
            self.pending_[s,i]=(j,x,pred,self.bars_[s][m][0])
    def end_(self,m):
        i=lab.SLOTS.index(m-60)
        for s in lab.ASSETS:
            record=self.pending_.pop((s,i),None)
            if not record:continue
            j,x,pred,price=record
            z=self.cover_[self.current_.year,s,i]
            b=self.bars_[s]
            if not all(k in b for k in range(m-59,m+1)):
                z[4]+=1
                continue
            prices=[b[k][0] for k in range(m-59,m+1)]
            y=lab.labels(price,prices)
            z[5]+=1
            self.rows_.append((self.q_,j,i,self.date_,x,y))
            if pred is not None:
                up,mag,event,dur,cens,h,d,tie=y
                v=[1,up,mag,event,dur,cens,h,int(d>0),tie,int(mag>400)]
                for p in pred:v.extend(lab.metrics(p,y))
                assert len(v)==70 and np.isfinite(v).all()
                self.month_[self.monthcode_]+=v
                self.slot_[i]+=v
                self.count_['n']+=1
                line='X,'+flat([self.date_,lab.SLOTS[i],price,prices[-1],*y]+[c for p in pred for c in p])
                self.hash_.update((line+'\n').encode())
                if self.q_ not in self.first_:
                    self.first_.add(self.q_)
                    self.audit_.append(line)
    def on_data(self,data):
        m=self.time.hour*60+self.time.minute
        if m<571 or m>915:return
        day=self.time.date()
        if self.current_!=day:self.nextday_(day)
        if m in self.seen_:
            self.count_['duplicates']+=1
            return
        self.seen_.add(m)
        for s,symbol in self.syms.items():
            a=data.bars.get(symbol)
            if a is None:continue
            if a.is_fill_forward or a.end_time!=self.time or a.close<=0 or a.open<=0:
                self.count_['rejected']+=1
                continue
            self.bars_[s][m]=(float(a.close),int(a.volume),float(a.open))
        if m in lab.SLOTS:self.begin_(data,m)
        if m-60 in lab.SLOTS:self.end_(m)
    def on_end_of_algorithm(self):
        self.finishday_()
        assert len(self.month_)==60 and len(self.first_)==20
        lines=self.audit_[:]
        for m,t in sorted(self.month_.items()):lines.append('M,'+flat([m,*t]))
        for i,t in sorted(self.slot_.items()):lines.append('S,'+flat([i,*t]))
        for (y,s,i),z in sorted(self.cover_.items()):
            assert z[0]==self.days_[y]
            if s in lab.ASSETS:assert z[0]==sum(z[1:6])
            lines.append('C,%d,%s,%d,'%(y,s,i)+flat(z[:8]))
        total=sum(self.month_.values())
        assert np.allclose(total,sum(self.slot_.values()))
        self.set_runtime_statistic('nObs',str(self.count_['n']))
        self.set_runtime_statistic('daysMS',flat([self.days_[y] for y in range(2020,2027)]))
        self.set_runtime_statistic('dupsMS',str(self.count_['duplicates']))
        self.set_runtime_statistic('badMS',str(self.count_['rejected']))
        self.set_runtime_statistic('predMS','p'+str(int(self.hash_.hexdigest()[:13],16)))
        for j,model in enumerate(lab.MODELS):
            p=total[10+j*12:22+j*12]
            self.set_runtime_statistic('model'+model,flat([p[0]/total[0],p[1]/total[0],p[2]/total[0],p[3]/total[0],p[4]/total[0],p[5]/total[3]]))
        raw='|'.join(lines)
        self.set_runtime_statistic('lenMS',str(len(raw)))
        self.set_runtime_statistic('digestMS','m'+str(int(hashlib.sha256(raw.encode()).hexdigest()[:13],16)))
        for j in range(0,len(raw),800):
            self.log('MSNV %04d '%(j//800)+raw[j:j+800])

