from AlgorithmImports import *
import json
class SettlementDividends(QCAlgorithm):
    def initialize(self):
        self.targets=json.loads(self.get_parameter("checks_by_sid"))
        self.cashflows=[]
        years=[int(day[:4]) for name,days in self.targets.values() for day in days]
        self.set_start_date(min(years),1,1)
        self.set_end_date(max(years),12,31)
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        for sid,(ticker,days) in self.targets.items():
            symbol=Symbol(SecurityIdentifier.parse(sid),ticker)
            security=self.add_security(symbol,Resolution.DAILY)
            security.set_data_normalization_mode(DataNormalizationMode.RAW)
    def on_data(self,data):
        for symbol,div in data.dividends.items():
            target=self.targets.get(str(symbol.id))
            day=div.end_time.strftime("%Y%m%d")
            if target and day in target[1]:
                self.cashflows.append([target[0],day,str(div.distribution)])
    def on_end_of_algorithm(self):
        self.set_runtime_statistic("Cashflow checks",json.dumps(self.cashflows,separators=(",",":")))
