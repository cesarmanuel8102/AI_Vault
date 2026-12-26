from AlgorithmImports import *
import json
class ETFExerciseDistributions(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2020,1,1)
        self.set_end_date(2020,12,31)
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        self.targets=json.loads(self.get_parameter("holdings_dates"))
        self.cashflows=[]
        for name in self.targets:
            self.add_equity(name,Resolution.DAILY,data_normalization_mode=DataNormalizationMode.RAW)
    def on_data(self, data):
        for symbol, div in data.dividends.items():
            day=div.end_time.strftime("%Y%m%d")
            if day in self.targets.get(symbol.value,[]):
                self.cashflows.append([symbol.value,day,str(div.distribution)])
    def on_end_of_algorithm(self):
        self.set_runtime_statistic("Cashflow checks",json.dumps(self.cashflows,separators=(",",":")))
