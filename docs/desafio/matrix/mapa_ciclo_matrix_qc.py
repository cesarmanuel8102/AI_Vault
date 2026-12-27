from AlgorithmImports import *
from datetime import timedelta, date
import json, math, calendar
# MAPA CICLO MATRIX 2026-12-27. Prerregistro en panel/.
# ruta=postshock|skewsat|pin|liquidez fase=conteo|dinero, 2026.
# Conteo ciego: JSON sin dinero. Dinero solo si conteo>=12.
# Sin ordenes: episodios shadow valorados NBBO pasivo/cruzado,
# tarifa USD1.30/pata base y x2, riesgo escalado USD100/op.
# Cada episodio registra fase_ciclo; agregados por fase, sin pesos.
FEE=1.30; RISK=100.0
EXIT={"postshock":5,"skewsat":10,"pin":2,"liquidez":5}
class MapaCiclo(QCAlgorithm):
    def initialize(self):
        self.ruta=(self.get_parameter("ruta") or "postshock").lower()
        self.fase=(self.get_parameter("fase") or "conteo").lower()
        if self.ruta not in EXIT: self.ruta="postshock"
        if self.fase not in ("conteo","dinero"): self.fase="conteo"
        self.set_start_date(2026,1,1); self.set_end_date(2027,1,15)
        self.set_cash(100000)
        self.und=self.add_equity("SPY",Resolution.MINUTE).symbol
        o=self.add_option("SPY",Resolution.MINUTE); self.opt=o.symbol
        o.set_filter(-60,60,timedelta(days=2),timedelta(days=45))
        self.vix=self.add_index("VIX",Resolution.MINUTE).symbol
        self.set_warm_up(timedelta(days=70))
        self.session_i=-1; self.cur=None; self.done=None
        self.closes=[]; self.vix_hist=[]; self.skew_hist=[]
        self.pending=[]; self.open_ep=False
        self.n_sessions=0; self.sin=0; self.att=0; self.exe=0; self.chain_n=0
        self.reasons={}; self.missing=0; self.phase_att={}; self.phase_exe={}
        self.agg=[0]+[0.0]*8; self.month={}; self.phase_agg={}; self.sum_scale=0.0
    def _r(self,x): self.reasons[str(x)]=self.reasons.get(str(x),0)+1
    def _iv_atm(self,ch,spot,a,b):
        c=[x for x in ch if x.implied_volatility and a<=(x.expiry.date()-self.time.date()).days<=b]
        return min(c,key=lambda x:abs(x.strike-spot)).implied_volatility if c else None
    def _rv(self):
        if len(self.closes)<21: return None
        r=[math.log(self.closes[i]/self.closes[i-1]) for i in range(len(self.closes)-20,len(self.closes))]
        m=sum(r)/len(r); return math.sqrt(sum((x-m)**2 for x in r)/(len(r)-1)*252)
    def _pick(self,ch,a,b,right,dlo,dhi,dobj):
        exps=sorted({c.expiry for c in ch if a<=(c.expiry.date()-self.time.date()).days<=b})
        if not exps: return None
        e=min(exps,key=lambda x:abs((x.date()-self.time.date()).days-(a+b)/2))
        cs=[c for c in ch if c.expiry==e and c.right==right and c.greeks and c.greeks.delta is not None and dlo<=c.greeks.delta<=dhi]
        return min(cs,key=lambda c:abs(c.greeks.delta-dobj)) if cs else None
    def _wing(self,ch,short,right,sign):
        cs=[c for c in ch if c.expiry==short.expiry and c.right==right and sign*(c.strike-short.strike)>0]
        return min(cs,key=lambda c:abs(abs(c.strike-short.strike)-5.0)) if cs else None
    def _skew(self,ch):
        p=self._pick(ch,28,35,OptionRight.PUT,-0.30,-0.20,-0.25)
        c=self._pick(ch,28,35,OptionRight.CALL,0.20,0.30,0.25)
        if p and c and p.implied_volatility and c.implied_volatility:
            return p.implied_volatility-c.implied_volatility
        return None
    def _phase(self,vix,vrp):
        if vix and vix>=30: return "ruptura"
        if vrp is not None and vrp>=0.04 and self.vix_hist and vix<max(self.vix_hist[-5:]): return "saturacion"
        if vrp is not None and vrp>=0.02: return "expansion"
        return "calma"
    def _signal(self,ch,spot,vix,vrp,skew):
        if self.ruta=="postshock":
            return bool(len(self.vix_hist)>=5 and max(self.vix_hist[-5:])>=24 and vix<=0.90*max(self.vix_hist[-5:]) and vrp is not None and vrp>=0.03)
        if self.ruta=="skewsat":
            return bool(skew is not None and skew>=0.05 and len(self.skew_hist)>=5 and skew<max(self.skew_hist[-5:]))
        if self.ruta=="pin":
            d=self.time.date(); fri=[x for x in range(1,29) if date(d.year,d.month,x).weekday()==4]
            opex=date(d.year,d.month,fri[2]); rv=self._rv()
            return bool(2<=(opex-d).days<=4 and vix and vix<=20 and rv and rv<=0.18)
        return bool(self.time.weekday()==0 and vix and 14<=vix<=28 and vrp is not None and vrp>=0.02)
    def _build(self,ch,phase):
        legs=[]; width=5.0
        if self.ruta in ("postshock","liquidez"):
            s=self._pick(ch,14,21,OptionRight.PUT,-0.20,-0.12,-0.16)
            if not s: self._r(2); return None
            l=self._wing(ch,s,OptionRight.PUT,-1)
            if not l: self._r(3); return None
            width=abs(s.strike-l.strike); legs=[(s,-1),(l,1)]
        elif self.ruta=="skewsat":
            sp=self._pick(ch,28,35,OptionRight.PUT,-0.30,-0.20,-0.25)
            sc=self._pick(ch,28,35,OptionRight.CALL,0.20,0.30,0.25)
            if not sp or not sc: self._r(2); return None
            lp=self._wing(ch,sp,OptionRight.PUT,-1); lc=self._wing(ch,sc,OptionRight.CALL,1)
            if not lp or not lc: self._r(3); return None
            width=max(abs(sp.strike-lp.strike),abs(lc.strike-sc.strike))
            legs=[(sp,-1),(lp,1),(sc,1),(lc,-1)]
        else:
            sp=self._pick(ch,3,7,OptionRight.PUT,-0.20,-0.12,-0.16)
            sc=self._pick(ch,3,7,OptionRight.CALL,0.12,0.20,0.16)
            if not sp or not sc: self._r(2); return None
            lp=self._wing(ch,sp,OptionRight.PUT,-1); lc=self._wing(ch,sc,OptionRight.CALL,1)
            if not lp or not lc: self._r(3); return None
            width=max(abs(sp.strike-lp.strike),abs(lc.strike-sc.strike))
            legs=[(sp,-1),(lp,1),(sc,-1),(lc,1)]
        if any(c.bid_price<=0 or c.ask_price<=0 for c,q in legs): self._r(5); return None
        def flow(mode):
            t=0.0
            for c,q in legs:
                if mode=="cross": px=c.bid_price if q<0 else c.ask_price
                else: px=(c.bid_price+c.ask_price)/2-(0.25*(c.ask_price-c.bid_price)/2)*(1 if q<0 else -1)
                t-=q*px
            return t
        cc,cp=flow("cross"),flow("passive")
        spread=sum(c.ask_price-c.bid_price for c,q in legs)
        if self.ruta=="liquidez" and spread<0.12: self._r(9); return None
        if self.ruta=="skewsat":
            if cc<-1.00 or spread>0.45: self._r(6); return None
            maxloss=(width-cc)*100 if cc>=0 else (width-cc)*100
        else:
            if cc<0.08*width or spread>0.50*cc: self._r(6); return None
            maxloss=(width-cc)*100
        if maxloss<=0: self._r(6); return None
        return {"legs":[(c.symbol,q) for c,q in legs],"cc":cc,"cp":cp,
          "scale":min(1.0,RISK/maxloss),"due":self.session_i+EXIT[self.ruta],
          "month":self.time.strftime("%Y-%m"),"phase":phase}
    def on_data(self,data):
        if self.is_warming_up: return
        now=self.time
        if self.cur!=now.date(): self.cur=now.date(); self.session_i+=1
        if (now.hour,now.minute)==(15,30):
            p=self.securities[self.und].price
            if p>0: self.closes.append(p)
            self._exit(data)
        if (now.hour,now.minute)==(10,30) and self.done!=now.date() and now.date()<=date(2026,12,31):
            self.done=now.date(); self.n_sessions+=1
            ch=data.option_chains.get(self.opt); ch=list(ch) if ch is not None else []
            spot=self.securities[self.und].price; vix=self.securities[self.vix].price or None
            if not ch or spot<=0 or not vix:
                self._r(1); self.sin+=1; return
            self.chain_n+=1
            iv=self._iv_atm(ch,spot,28,35); rv=self._rv()
            vrp=(iv-rv) if iv and rv else None; skew=self._skew(ch)
            phase=self._phase(vix,vrp)
            sig=self._signal(ch,spot,vix,vrp,skew)
            self.vix_hist.append(vix)
            if skew is not None: self.skew_hist.append(skew)
            if self.open_ep: self._r(4); return
            if not sig: self.sin+=1; return
            self.att+=1; self.phase_att[phase]=self.phase_att.get(phase,0)+1
            ep=self._build(ch,phase)
            if ep is None: return
            self.exe+=1; self.phase_exe[phase]=self.phase_exe.get(phase,0)+1
            self.open_ep=True; self.pending.append(ep)
    def _exit(self,data):
        due=[e for e in self.pending if self.session_i>=e["due"]]
        self.pending=[e for e in self.pending if self.session_i<e["due"]]
        if due: self.open_ep=False
        if self.fase!="dinero": return
        mp={}
        ch=data.option_chains.get(self.opt)
        if ch is not None:
            for c in ch: mp[c.symbol]=c
        for ep in due:
            cc=cp=0.0; ok=True
            for sym,q in ep["legs"]:
                c=mp.get(sym); sec=self.securities[sym]
                bid=c.bid_price if c else sec.bid_price; ask=c.ask_price if c else sec.ask_price
                if ask<=0 or bid<0: ok=False; break
                cc+=-q*(ask if q<0 else bid)
                cp+=-q*((bid+ask)/2+(0.25*(ask-bid)/2)*(1 if q<0 else -1))
            if not ok: self.missing+=1; self._r(8); continue
            fee=FEE*len(ep["legs"])
            pas=(ep["cp"]-cp)*100-fee; pas2=(ep["cp"]-cp)*100-2*fee
            cru=(ep["cc"]-cc)*100-fee; cru2=(ep["cc"]-cc)*100-2*fee
            a=self.agg; a[0]+=1; a[1]+=pas; a[2]+=pas2; a[3]+=cru; a[4]+=cru2
            a[5]+=1 if pas>0 else 0; a[6]+=pas*pas; a[7]+=pas*ep["scale"]; a[8]+=pas2*ep["scale"]
            self.sum_scale+=ep["scale"]
            m=self.month.setdefault(ep["month"],[0,0.0,0.0]); m[0]+=1; m[1]+=pas*ep["scale"]; m[2]+=pas2*ep["scale"]
            p=self.phase_agg.setdefault(ep["phase"],[0,0.0,0.0,0]); p[0]+=1; p[1]+=pas; p[2]+=pas2; p[3]+=1 if pas>0 else 0
    def on_end_of_algorithm(self):
        if self.pending and self.fase=="dinero": self.missing+=len(self.pending); self._r(8)
        n=self.agg[0]
        out={"ruta":self.ruta,"fase":self.fase,"anio":2026,"sesiones":self.n_sessions,
          "sin_senal":self.sin,"con_cadena":self.chain_n,"intentadas":self.att,
          "ejecutables":self.exe,"reasons":self.reasons,"pasa_conteo_12":self.exe>=12,
          "phase_att":self.phase_att,"phase_exe":self.phase_exe}
        if self.fase=="dinero":
            out.update({"salidas_ausentes":self.missing,"cerradas":n,
              "media_pasiva":self.agg[1]/n if n else None,"media_pasiva_x2":self.agg[2]/n if n else None,
              "media_cruzada":self.agg[3]/n if n else None,"media_cruzada_x2":self.agg[4]/n if n else None,
              "win_pasiva":self.agg[5]/n if n else None,"total_escalado_pasiva":self.agg[7],
              "total_escalado_pasiva_x2":self.agg[8],"agg":self.agg,
              "agg_month_escalado":self.month,"phase_agg":self.phase_agg})
        key=f"mapa_ciclo_{self.ruta}_{self.fase}_2026.json"
        ok=self.object_store.save(key,json.dumps(out))
        self.log(f"FIN ruta={self.ruta} fase={self.fase} sesiones={self.n_sessions} intentadas={self.att} ejecutables={self.exe} cerradas={n} key={key} guardado={ok}")
