from AlgorithmImports import *
from collections import defaultdict
from statistics import mean
import json

class ReviewOpening(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025,1,2);self.set_end_date(2025,1,2);self.set_cash(100000)
        self.add_equity("SPY",Resolution.DAILY)
        data=json.loads(self.object_store.read("41378051/result.json"))
        self.rows=data['symbols'];daily=data['daily']
        assert len(self.rows)==sum(x[4] for x in daily)
        self.set_runtime_statistic("Evaluated",str(int(sum(x[3] for x in daily))))
        self.set_runtime_statistic("Complete",str(len(self.rows)))
    def on_end_of_algorithm(self):
        for g in ('ACC','ETF'):
            for label in ('full','2025','2026'):
                z=[x for x in self.rows if x[2]==g and (label=='full' or x[0][:4]==label)]
                groups=defaultdict(list)
                for day,name,_,hot,side,reached,event,ret,net in z:groups[day,hot].append((reached,event=='F',ret,net))
                sums=[]
                for hot in (False,True):
                    v=[t for (day,h),items in groups.items() if h==hot for t in items]
                    pn=[t[3] for t in v if t[3] is not None]
                    sums.append([len(v),round(100*mean(x[0] for x in v),2),round(100*mean(x[1] for x in v),2),round(mean(x[2] for x in v),2),len(pn),round(mean(pn),2),round(sum(pn),2)])
                diffs=[]
                for day in sorted({x[0] for x in z}):
                    a,b=groups[day,True],groups[day,False]
                    if a and b:
                        diffs.append([mean(t[k] for t in a)-mean(t[k] for t in b) for k in (0,1,2)])
                di=[round(mean(t[k] for t in diffs)*(100 if k<2 else 1),2) for k in (0,1,2)]
                self.set_runtime_statistic(g+label,json.dumps([*sums,len(diffs),di]))

