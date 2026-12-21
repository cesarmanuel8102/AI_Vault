from AlgorithmImports import *
from collections import defaultdict,deque
from statistics import mean
from random import Random
import csv,io,json
class Attribution(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025,1,2);self.set_end_date(2025,1,2);self.set_cash(100000);self.add_equity('SPY',Resolution.DAILY)
    def on_end_of_algorithm(self):
        rows=list(csv.DictReader(io.StringIO(self.object_store.read('41378025/preapertura-v1/listas_por_fecha_ticker.csv'))))
        assert len(rows)==454*56
        book={(x['fecha'],x['ticker']):x for x in rows}
        assert len(book)==len(rows)
        fills=[["20250103","CAT",-1,-2991.55],["20250103","TMUS",-1,-2034.675],["20250110","BRK.B",-1,817.18],["20250211","QQQ",1,923.205],["20250312","QQQ",-1,1139.09],["20250312","SPY",-1,107.77],["20250314","AMZN",-1,-4137.12],["20250314","ISRG",-1,-4847.475],["20250314","META",-1,-3384.7],["20250516","DIS",1,71.72],["20250519","QQQ",1,434.475],["20250519","SPY",1,165.2],["20250530","AVGO",1,331.375],["20250530","META",1,587.8],["20250610","QQQ",1,683.5],["20250620","CRM",-1,-3039.24],["20250627","QQQ",1,335.915],["20250711","SPY",1,609.31],["20250711","RTX",1,766.1],["20250711","QQQ",1,299.8],["20250725","WFC",1,41.57],["20250808","XOM",-1,-2121.175],["20250905","UNH",1,1124.96],["20250909","SPY",1,688.2],["20250917","SPY",1,-2422.575],["20251001","QQQ",1,320.42],["20251001","SPY",1,755.235],["20251003","AAPL",1,93.38],["20251003","MCD",-1,-3608.555],["20251010","MCD",-1,137.235],["20251010","PG",-1,747.355],["20251015","USO",-1,-3473.3],["20251024","BRK.B",-1,-633.165],["20251028","IWM",1,213.82],["20251031","WFC",1,881.25],["20251107","AXP",1,-2264.21],["20251107","MU",1,-2432.15],["20251107","ISRG",1,-3753.4],["20251107","TMO",1,-4788.975],["20251114","MRK",1,-1644.255],["20251114","LLY",1,-3054.875],["20260108","IWM",1,172.12],["20260109","AMZN",1,408.66],["20260112","SPY",1,640.5],["20260112","QQQ",1,269.25],["20260130","GOOGL",1,697.85],["20260202","GOOGL",1,777.765],["20260206","PM",1,-6097.8],["20260220","GEV",1,-1754.75],["20260327","XOM",1,746.94],["20260327","PG",-1,-2686.01],["20260408","TSLA",-1,779.175],["20260423","QQQ",1,566.7],["20260429","AMZN",1,-2137.6],["20260501","MS",1,-214.11],["20260508","ORCL",1,844.125],["20260515","GOOGL",1,-3891.81],["20260515","TXN",1,-2076.05],["20260528","IWM",1,264.605],["20260528","QQQ",1,902.79],["20260528","SPY",1,466.395],["20260605","NFLX",-1,500.835],["20260612","META",-1,-1211.0],["20260617","USO",-1,748.99],["20260623","IWM",1,94.415],["20260626","GOOGL",-1,765.975],["20260626","GE",1,-3578.31],["20260626","IWM",1,93.9],["20260713","AMD",1,-1924.75],["20260717","BAC",1,361.195],["20260731","MA",1,-1447.5],["20260814","BAC",1,36.245],["20260821","CAT",-1,-1392.15],["20260821","TXN",-1,-2076.57],["20260911","GE",-1,-2928.8],["20260911","HD",-1,-1714.555],["20260921","AAPL",1,26.05],["20260928","MSFT",1,368.1],["20260930","GLD",-1,257.46],["20260930","IWM",-1,290.315],["20261002","HD",-1,-1123.795],["20261005","AMD",1,322.625],["20261006","GLD",-1,-1097.35],["20261009","GS",-1,-2552.13],["20261019","IWM",-1,493.235]]
        hist=defaultdict(lambda:deque(maxlen=20));v=defaultdict(list)
        for x in sorted(rows,key=lambda x:(x['fecha'],x['ticker'])):
            h=hist[x['ticker']];y=float(x['apertura_exc_pb']) if x['apertura_exc_pb'] else None
            if y is not None and len(h)==20 and all(z is not None for z in h):
                surprise=y-mean(h)
                for arm in ('graf','pre','conf'):
                    if not x['falta_'+arm]:
                        v[x['grupo'],arm,x['fecha'],bool(float(x['elegido_'+arm]))].append(surprise)
            h.append(y)
        for g in ('ETF','TOP50'):
            for arm in ('graf','pre','conf'):
                z=[(day,mean(data)-mean(v[g,arm,day,False])) for (gr,a,day,b),data in sorted(v.items()) if gr==g and a==arm and b and v.get((g,arm,day,False))]
                rng=Random(20261221);boot=[];ds=[value for day,value in z]
                for _ in range(1000):
                    sample=[]
                    while len(sample)<len(ds):
                        i=rng.randrange(len(ds));sample.extend(ds[(i+j)%len(ds)] for j in range(5))
                    boot.append(mean(sample[:len(ds)]))
                boot.sort()
                self.set_runtime_statistic('Timing '+g+arm,json.dumps([len(ds),*[round(i,2) for i in [mean(ds),boot[24],boot[974],mean(val for day,val in z if day[:4]=='2025'),mean(val for day,val in z if day[:4]=='2026')]]]))
            for arm in ('todas','graf','conf','pre','graf_lado','conf_lado','pre_lado'):
                pnl=defaultdict(float);z=[]
                for day,name,side,value in fills:
                    row=book[day,name]
                    if row['grupo']!=g:continue
                    if arm!='todas':
                        key=arm.split('_')[0]
                        if not int(float(row['elegido_'+key] or 0)):continue
                        if arm.endswith('_lado') and int(float(row['lado_pre' if key=='pre' else 'lado_graf'] or 0))!=side:continue
                    z.append(value);pnl[day]+=value
                self.set_runtime_statistic('Opciones '+g+arm,json.dumps([len(z),len(pnl),sum(x>0 for x in z),round(sum(z),2),round(min(z,default=0),2),round(sum(z)-max(pnl.values(),default=0),2)]))
        self.set_runtime_statistic('Evaluated',str(len(fills)))

