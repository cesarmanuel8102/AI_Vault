from AlgorithmImports import *
from math import sqrt, log, exp
from statistics import stdev


class OpeningScreen:
    def prepare_day(self):
        if self.is_warming_up: return
        self.day_checked = self.time.date()
        self.sday += 1
        self.day_slice = set(self.members[self.time.strftime('%Y%m%d')])
        self.routes = {}
        self.approved = set()
        self.probes = {}
        for ticker in sorted(self.day_slice - self.core):
            sym = self.syms[ticker]
            today = self.time.date()
            cs = self.option_chain_provider.get_option_contract_list(sym,self.time)
            eligible = [c for c in cs if c.id.date.date()==today]
            if eligible:
                self.routes[ticker] = eligible
                self.slisted += 1

    def add_probes(self):
        if self.is_warming_up: return
        for ticker,cs in self.routes.items():
            sym = self.syms[ticker]
            bars = list(self.daily[sym])[-21:]
            spot = float(self.securities[sym].price)
            if spot<=0 or len(bars)<21 or min(float(b.close) for b in bars)<=0:continue
            rv = stdev(log(float(b.close)/float(a.close)) for a,b in zip(bars,bars[1:]))
            for right,sign in ((OptionRight.CALL,1),(OptionRight.PUT,-1)):
                # Prior 20-day daily realized vol locates two plausible 0.70-delta strikes per side.
                target=spot*exp(-sign*.5244*rv)
                probes=sorted((c for c in cs if c.id.option_right==right),
                              key=lambda c:(abs(float(c.id.strike_price)-target),float(c.id.strike_price)))[:2]
                for contract in probes:
                    sec=self.add_option_contract(contract,Resolution.MINUTE,fill_forward=False)
                    sec.price_model=OptionPriceModels.QuantLib.crank_nicolson_fd()
                    self.probes[contract]=(ticker,sign)

    def read_open(self,data):
        if not self.probes or self.time.hour!=9 or not 32<=self.time.minute<=35:return
        for chain in data.option_chains.values():
            for cd in chain:
                key=self.probes.get(cd.symbol)
                if not key or key in self.approved:continue
                bar=data.quote_bars.get(cd.symbol)
                if not self.valid_quote(bar) or not .55<=abs(float(cd.greeks.delta))<=.85:continue
                if self.estimated_cost(float(cd.bid_price),float(cd.ask_price))<=self.take_profit:
                    self.approved.add(key)

    def release_probes(self):
        if self.is_warming_up:return
        self.sopen+=len(self.approved)
        self.sopen_names+=len({t for t,d in self.approved})
        for sym in list(self.probes):
            self.remove_security(sym)
        self.probes={}

    def valid_quote(self,bar):
        return (bar is not None and not bar.is_fill_forward and bar.end_time==self.time
                and bar.bid is not None and bar.ask is not None and 0<float(bar.bid.close)<=float(bar.ask.close)
                and bar.last_bid_size>0 and bar.last_ask_size>0)

    def estimated_cost(self,bid,ask):
        if not 0<bid<=ask:return float('inf')
        qty=max(1,int(min(float(self.portfolio.cash),float(self.portfolio.total_portfolio_value))*.1/(ask*100)))
        return ((ask-bid)+.01*(ask+bid)+2*max(1.,.65*qty)/(100*qty))/ask
