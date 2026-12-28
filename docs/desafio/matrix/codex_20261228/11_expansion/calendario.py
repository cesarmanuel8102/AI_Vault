from prep import *
s=read('incidencia2/wide.in').replace("        if self.time.year<2024:return []","""        effective=self.time
        if effective.year<2023 or (effective.year==2023 and effective.month<12):return []
        from datetime import timedelta
        exchange=self.securities[self.us['SPY']].exchange.hours
        while not exchange.is_date_open(effective):effective+=timedelta(days=1)
        if effective.year<2024:return []""").replace("self.univ_day=self.time.date()","self.univ_day=effective.date()\n        self.univ_source=self.time.date()")
s=s.replace('            if u[\'pick\'] is None:continue',"""            if u['pick'] is None:
                if u['reason']!='ok':failure='atm'
                elif not u['valid']:failure='unavailable'
                elif not u.get('seen'):failure='model'
                else:failure=u['seen'][0].split(',')[-1]
                self.why[failure]+=1
                continue""")
s=s.replace('        self.c[\'vacant\']+=1',"        self.c['vacant']+=1\n        self.c['considered']+=len(self.more)")
Path('wide.in').write_text(s,encoding='utf8')
g=read('incidencia2/amp.py.in').replace("        self.univ_day=None","        self.univ_day=None\n        self.why=Counter()\n        self.univ_source=None")
g=g.replace("            if self.univ_day!=self.day:", "            if self.univ_source and self.univ_source>self.day:raise RuntimeError('future snapshot')\n            if self.univ_day!=self.day:")
g=g.replace("        for key in 'vacant shortA","        self.set_runtime_statistic('Why',str(dict(self.why)))\n        for key in 'considered vacant shortA")
g=g.replace("len(self.more),','.join(t.value for t in self.univ) or '-'))","len(self.more),','.join(t.value for t in self.univ) or '-')+' '+str(self.univ_source)+' '+str(self.univ_day))")
Path('amp.py.in').write_text(g,encoding='utf8')

