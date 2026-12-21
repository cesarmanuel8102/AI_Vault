from AlgorithmImports import *
from datetime import datetime,timedelta
from collections import defaultdict
from schedule_data import SIGNALS
import json

class VehicleQuotes(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2022,2,22)
        self.set_end_date(2026,12,18)
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        self.eq={t:self.add_equity(t,Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW).symbol for t in sorted({c.split()[0] for _,c,_ in SIGNALS})}
        self.pre=defaultdict(list)
        self.events=defaultdict(list)
        self.drop=defaultdict(list)
        self.ctx={}
        self.nlegs=0
        for i,c,legs in SIGNALS:
            tm=datetime.fromisoformat(legs[0][0])
            self.pre[tm-timedelta(minutes=2)].append((i,c))
            for t,q in legs:self.events[datetime.fromisoformat(t)].append((i,q))
            self.drop[datetime.fromisoformat(legs[-1][0])+timedelta(minutes=1)].append(i)

    def quote(self,data,s):
        bar=data.quote_bars.get(s) if s else None
        if not bar or bar.is_fill_forward or bar.end_time!=self.time or not bar.bid or not bar.ask:return None
        b,a=float(bar.bid.close),float(bar.ask.close)
        if not 0<b<=a:return None
        return [b,a,int(bar.last_bid_size),int(bar.last_ask_size)]

    def on_data(self,data):
        tm=self.utc_time.replace(tzinfo=None)
        for i,c in self.pre.get(tm,[]):
            t,occ=c.split()
            eq=self.eq[t]
            spot=self.securities[eq].price
            chain=list(self.option_chain_provider.get_option_contract_list(eq,self.time))
            right=OptionRight.CALL if occ[6]=='C' else OptionRight.PUT
            tomorrow=self.time.date()+timedelta(days=1)
            one=[s for s in chain if s.id.option_right==right and s.id.date.date()==tomorrow]
            cand=sorted(one,key=lambda s:(abs(float(s.id.strike_price)-spot),float(s.id.strike_price)))[:20]
            z=next((s for s in chain if s.value==c),None)
            subs=cand+([z] if z else [])
            for s in subs:
                sec=self.add_option_contract(s,Resolution.MINUTE)
                sec.price_model=OptionPriceModels.QuantLib.crank_nicolson_fd()
            self.ctx[i]=dict(eq=eq,z=z,cand=cand,subs=subs,n=len(one),chain=len(chain),right=right)
        if tm in self.events:
            contracts={x.symbol:x for chain in data.option_chains.values() for x in chain}
            def delta(s):
                v=float(contracts[s].greeks.delta) if s in contracts else 0
                return v if 0<abs(v)<=1 else None
            for i,q in self.events[tm]:
                h=self.ctx[i]
                if q>0:
                    z=h['z']
                    d0=delta(z)
                    opts=[]
                    for s in h['cand']:
                        quote=self.quote(data,s)
                        d=delta(s)
                        if quote and min(quote[2:])>0 and d and d*(1 if h['right']==OptionRight.CALL else -1)>0:
                            opts.append((abs(abs(d)-.70),float(s.id.strike_price),s,d))
                    best=min(opts) if opts else None
                    h['one']=best[2] if best else None
                    self.log('SEL|'+json.dumps([i,h['chain'],h['n'],len(opts),d0,h['one'].value if best else None,best[3] if best else None]))
                self.log('LEG|'+json.dumps([i,tm.isoformat(),q,self.quote(data,h['eq']),self.quote(data,h['one']),self.quote(data,h['z'])],separators=(',',':')))
                self.nlegs+=1
        for i in self.drop.get(tm,[]):
            for s in self.ctx.pop(i)['subs']:self.remove_security(s)

    def on_end_of_algorithm(self):
        self.set_runtime_statistic('Observed legs',str(self.nlegs))

