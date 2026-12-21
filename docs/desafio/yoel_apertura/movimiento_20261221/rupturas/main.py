from AlgorithmImports import *
from collections import defaultdict
from random import Random
from statistics import mean
import io,csv,json
class FollowOrFade(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025,1,2);self.set_end_date(2025,1,2);self.set_cash(100000);self.add_equity('SPY',Resolution.DAILY)
    def on_end_of_algorithm(self):
        rows=list(csv.DictReader(io.StringIO(self.object_store.read('41378025/preapertura-v1/listas_por_fecha_ticker.csv'))))
        assert len(rows)==454*56
        for group in ('TOP50','ETF'):
            z=[x for x in rows if x['grupo']==group and float(x['elegido_graf'] or 0)==1]
            all_days=sorted({x['fecha'] for x in rows})
            for event in ('sostiene','revierte','sin_cruce'):
                cohort=[x for x in z if x['ruptura']==event]
                byday=defaultdict(list)
                both=[]
                for x in cohort:
                    if not x['espera_pnl_largo'] or not x['espera_pnl_corto']:continue
                    align=int(float(x['lado_graf']))*(1 if event!='revierte' else -1)
                    key='largo' if align>0 else 'corto';opp='corto' if align>0 else 'largo'
                    cash=float(x['espera_capital_'+key]);pn=float(x['espera_pnl_'+key]);op=float(x['espera_pnl_'+opp]);oc=float(x['espera_capital_'+opp])
                    byday[x['fecha']].append(10000*pn/cash)
                    both.append((x['fecha'],pn,op,10000*pn/cash,10000*op/oc))
                daily=[mean(byday[d]) if byday.get(d) else 0. for d in all_days]
                rng=Random(121);boot=[]
                for _ in range(1000):
                    vals=[]
                    while len(vals)<len(daily):
                        i=rng.randrange(len(daily));vals.extend(daily[(i+j)%len(daily)] for j in range(5))
                    boot.append(mean(vals[:len(daily)]))
                boot.sort()
                def m(k,y=None):
                    vs=[v[k] for v in both if not y or v[0][:4]==y];return round(mean(vs),2) if vs else None
                row=[len(cohort),len(both),len(byday),m(1),m(2),round(mean(daily),2),round(boot[24],2),round(boot[974],2),m(3,'2025'),m(3,'2026')]
                self.set_runtime_statistic(group+event,json.dumps(row))
        self.set_runtime_statistic('Evaluated',str(len(rows)))

