from collections import defaultdict

class Adjust:
    def __init__(self):
        self.rows=[]
        self.stats={}
    def freeze(self,period):
        pool=defaultdict(lambda:defaultdict(list))
        for t,d,k,p,h,r in self.rows:
            assert t<period
            pool[k,2][d].append(h-p)
            pool[k,h][d].append(r)
        self.stats={}
        for key,by in pool.items():
            self.stats[key]=sum(sum(v)/len(v) for v in by.values()),len(by)
        self.period=period
    def add(self,d,k,p,h,ret):
        self.rows.append((self.period,d,k,p,h,ret))
    def evaluate(self,mode,k,p,by,cap):
        diff,n=self.stats.get((k,2),(0.,0))
        prob=max(0.,min(1.,p+diff/(20+n))) if mode in ('PRO','DOS') else p
        values=list(by)
        if mode in ('PAG','DOS'):
            for h in (0,1):
                total,count=self.stats.get((k,h),(0.,0))
                values[h]=(20*by[h]+total)/(20+count) if count else by[h]
        score=(values[1]*prob+values[0]*(1-prob))*cap
        return float(score),float(prob),n
def short(n):
    return str(round(float(n),6))
