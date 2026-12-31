from AlgorithmImports import *
from QuantConnect.DataSource import TiingoNews
class CheckNV(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2024,2,20)
        self.set_end_date(2024,2,23)
        self.s=self.add_equity("NVDA",Resolution.MINUTE,fill_forward=False,data_normalization_mode=DataNormalizationMode.RAW).symbol
        self.t=self.add_data(TiingoNews,self.s).symbol
        self.n=self.z=self.a=0
        self.sy=[]
    def on_data(self,d):
        if d.contains_key(self.t):
            it=d[self.t]
            self.n+=int(bool(str(getattr(it,'title','') or it.description)))
        if self.time.second or not d.bars.get(self.s):return
        if self.time.hour==10 and self.time.minute==13:
            for s in self.sy:self.remove_security(s)
            chain=self.option_chain_provider.get_option_contract_list(self.s,self.time)
            s0=d.bars[self.s].close
            chain=[s for s in chain if s.id.date.date()>=self.time.date()]
            self.sy=sorted(chain,key=lambda s:(s.id.date,abs(float(s.id.strike_price)-float(s0))))[:6]
            for s in self.sy:self.add_option_contract(s,Resolution.MINUTE,fill_forward=False)
            self.a+=len(self.sy)
        if self.time.hour==10 and self.time.minute==15:
            self.z+=sum(bool(d.quote_bars.get(s)) for s in self.sy)
    def on_end_of_algorithm(self):
        self.set_runtime_statistic('nObs',str(self.z))
        self.set_runtime_statistic('newsCount',str(self.n))
        self.set_runtime_statistic('subscribed',str(self.a))
