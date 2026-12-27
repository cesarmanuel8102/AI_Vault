from AlgorithmImports import *
from datetime import timedelta, date
import json, math
# MATRIX V3 PAGADOR-PRIMERO 2026-12-27
# Prerregistro: PREREGISTRO_MATRIX_V3_PAGADOR_PRIMERO_2026-12-27.md
# Parametros: ruta=seguro|term, fase=conteo|dinero (2026).
# seguro: put spread SPY corta delta -0.10..-0.16 (obj -0.13), DTE 14-21,
#   larga USD5 debajo; senal IV30-RV20>=0.04 y VIX 14-32; salida +5 sesiones.
# term: calendar puts SPY corta frontal delta -0.35..-0.45 DTE 7-14, larga
#   trasera mismo strike DTE 28-42; senal IVfrente-IVtrasera>=0.03 y VIX>=16;
#   salida +3 sesiones.
# Conteo CIEGO: solo denominador (sesiones, sin senal, intentadas,
# ejecutables, motivos, cobertura); el JSON no lleva campos de dinero.
# Dinero (solo si conteo>=12): PnL shadow pasivo/cruzado, costes
# USD1.30/pata base y x2 (x2 duplica tarifa; horquilla va en precio
# cruzado), escala a riesgo USD100/op. Sin ordenes, sin logs por op,
# agregados derivados -> Object Store JSON, una linea FIN.

FEE_LEG = 1.30
RISK_BUDGET = 100.0
CFG = {  # salida_sesiones
 "seguro": 5, "term": 3}

class MatrixV3(QCAlgorithm):
    def initialize(self):
        self.ruta = (self.get_parameter("ruta") or "seguro").lower()
        self.fase = (self.get_parameter("fase") or "conteo").lower()
        if self.ruta not in CFG: self.ruta = "seguro"
        if self.fase not in ("conteo", "dinero"): self.fase = "conteo"
        self.set_start_date(2026, 1, 1); self.set_end_date(2027, 1, 15)
        self.set_cash(100000)
        self.und = self.add_equity("SPY", Resolution.MINUTE).symbol
        o = self.add_option("SPY", Resolution.MINUTE)
        self.opt = o.symbol
        o.set_filter(-60, 60, timedelta(days=5), timedelta(days=45))
        self.vix = self.add_index("VIX", Resolution.MINUTE).symbol
        self.set_warm_up(timedelta(days=60))
        self.session_i = -1; self.cur_date = None; self.done_today = None
        self.closes = []
        self.pending = []; self.open_ep = False
        self.n_sessions = 0; self.sin_senal = 0; self.attempted = 0
        self.executable = 0; self.con_cadena = 0
        self.reasons = {}; self.missing_exit = 0
        # agg: [n, sum_pas, sum_pas2, sum_cru, sum_cru2, wins_pas,
        #       sum_sq_pas, sum_esc_pas, sum_esc_pas2]
        self.agg = [0] + [0.0] * 8; self.agg_month = {}
        self.sum_scale = 0.0

    def _reason(self, r): self.reasons[str(r)] = self.reasons.get(str(r), 0) + 1

    def _atm_iv(self, chain, spot, dmin, dmax):
        c = [x for x in chain if x.implied_volatility
             and dmin <= (x.expiry.date() - self.time.date()).days <= dmax]
        return min(c, key=lambda x: abs(x.strike - spot)).implied_volatility if c else None

    def _rv20(self):
        if len(self.closes) < 21: return None
        r = [math.log(self.closes[i] / self.closes[i - 1])
             for i in range(len(self.closes) - 20, len(self.closes))]
        m = sum(r) / len(r); var = sum((x - m) ** 2 for x in r) / (len(r) - 1)
        return math.sqrt(var * 252)

    def _pick(self, chain, dmin, dmax, dlo, dhi, dobj):
        """Put con delta en [dlo,dhi] (negativos) mas cercano a dobj,
        vencimiento mas cercano al centro de [dmin,dmax]."""
        exps = sorted({c.expiry for c in chain
                       if dmin <= (c.expiry.date() - self.time.date()).days <= dmax})
        if not exps: return None
        mid = (dmin + dmax) / 2.0
        e = min(exps, key=lambda x: abs((x.date() - self.time.date()).days - mid))
        cs = [c for c in chain if c.expiry == e and c.right == OptionRight.PUT
              and c.greeks and c.greeks.delta is not None
              and dlo <= c.greeks.delta <= dhi]
        if not cs: return None
        return min(cs, key=lambda c: abs(c.greeks.delta - dobj))

    def _signal(self, chain, spot):
        vix = self.securities[self.vix].price or None
        if self.ruta == "seguro":
            iv30 = self._atm_iv(chain, spot, 28, 35); rv = self._rv20()
            return bool(iv30 and rv and iv30 - rv >= 0.04
                        and vix and 14 <= vix <= 32)
        iv_f = self._atm_iv(chain, spot, 7, 14)
        iv_b = self._atm_iv(chain, spot, 28, 42)
        return bool(iv_f and iv_b and iv_f - iv_b >= 0.03
                    and vix and vix >= 16)

    def _build(self, chain, spot):
        legs = []  # (symbol, qty, contrato)
        if self.ruta == "seguro":
            short = self._pick(chain, 14, 21, -0.16, -0.10, -0.13)
            if short is None: self._reason(2); return None
            longs = [c for c in chain if c.expiry == short.expiry
                     and c.right == OptionRight.PUT and c.strike < short.strike]
            if not longs: self._reason(3); return None
            longl = min(longs, key=lambda c: abs(abs(short.strike - c.strike) - 5.0))
            width = abs(short.strike - longl.strike)
            legs = [(short.symbol, -1, short), (longl.symbol, 1, longl)]
        else:
            short = self._pick(chain, 7, 14, -0.45, -0.35, -0.40)
            if short is None: self._reason(2); return None
            backs = [c for c in chain if c.right == OptionRight.PUT
                     and c.strike == short.strike
                     and 28 <= (c.expiry.date() - self.time.date()).days <= 42]
            if not backs: self._reason(3); return None
            longl = min(backs, key=lambda c: abs(
                (c.expiry.date() - self.time.date()).days - 35))
            width = None
            legs = [(short.symbol, -1, short), (longl.symbol, 1, longl)]
        if any(c.bid_price <= 0 or c.ask_price <= 0 for _, _, c in legs):
            self._reason(5); return None
        def flujo(mode):
            # positivo = credito neto recibido al abrir
            tot = 0.0
            for _, qty, c in legs:
                if mode == "cross":
                    px = c.bid_price if qty < 0 else c.ask_price
                else:
                    px = (c.bid_price + c.ask_price) / 2.0 \
                        - (0.25 * (c.ask_price - c.bid_price) / 2.0) * (1 if qty < 0 else -1)
                tot -= qty * px
            return tot
        cred_c, cred_p = flujo("cross"), flujo("passive")
        spread_tot = sum(c.ask_price - c.bid_price for _, _, c in legs)
        if self.ruta == "seguro":
            if cred_c < 0.08 * width: self._reason(6); return None
            if spread_tot > 0.50 * cred_c: self._reason(7); return None
            maxloss = (width - cred_c) * 100.0
        else:
            debito_c = -cred_c
            if debito_c <= 0 or debito_c > 3.00: self._reason(6); return None
            if spread_tot > 0.50 * debito_c: self._reason(7); return None
            maxloss = debito_c * 100.0
        if maxloss <= 0: self._reason(6); return None
        return {"legs": [(s, q) for s, q, _ in legs],
                "cred_c": cred_c, "cred_p": cred_p, "maxloss": maxloss,
                "scale": min(1.0, RISK_BUDGET / maxloss),
                "due": self.session_i + CFG[self.ruta],
                "month": self.time.strftime("%Y-%m")}

    def on_data(self, data):
        if self.is_warming_up: return
        now = self.time
        if self.cur_date != now.date():
            self.cur_date = now.date(); self.session_i += 1
        if (now.hour, now.minute) == (15, 30):
            p = self.securities[self.und].price
            if p > 0: self.closes.append(p)
            self._exit_due(data)
        if (now.hour, now.minute) == (10, 30) and self.done_today != now.date() \
           and now.date() <= date(2026, 12, 31):
            self.done_today = now.date(); self.n_sessions += 1
            chain = data.option_chains.get(self.opt)
            chain = list(chain) if chain is not None else []
            spot = self.securities[self.und].price
            if not chain or spot <= 0:
                self._reason(1); self.sin_senal += 1; return
            self.con_cadena += 1
            if self.open_ep:
                self._reason(4); return  # episodio abierto: denominador
            if not self._signal(chain, spot):
                self.sin_senal += 1; return
            self.attempted += 1
            ep = self._build(chain, spot)
            if ep is None: return
            self.executable += 1
            # Sin solapar en ambas fases: el conteo refleja episodios
            # realmente tomables, no senales diarias repetidas.
            self.open_ep = True
            self.pending.append(ep)

    def _exit_due(self, data):
        # En conteo tambien se libera el episodio al vencer el plazo,
        # sin valorar dinero.
        due = [e for e in self.pending if self.session_i >= e["due"]]
        self.pending = [e for e in self.pending if self.session_i < e["due"]]
        if due: self.open_ep = False
        if self.fase != "dinero": return
        chains = {}
        ch = data.option_chains.get(self.opt)
        if ch is not None:
            for c in ch: chains[c.symbol] = c
        for ep in due:
            cost_c = cost_p = 0.0; ok = True
            for sym, qty in ep["legs"]:
                c = chains.get(sym); sec = self.securities[sym]
                bid = c.bid_price if c else sec.bid_price
                ask = c.ask_price if c else sec.ask_price
                if ask <= 0 or bid < 0: ok = False; break
                px_c = ask if qty < 0 else bid
                px_p = (bid + ask) / 2.0 + (0.25 * (ask - bid) / 2.0) * (1 if qty < 0 else -1)
                cost_c += -qty * px_c; cost_p += -qty * px_p
            if not ok:
                self.missing_exit += 1; self._reason(8); continue
            fee = FEE_LEG * len(ep["legs"])
            pas = (ep["cred_p"] - cost_p) * 100 - fee
            pas2 = (ep["cred_p"] - cost_p) * 100 - 2 * fee
            cru = (ep["cred_c"] - cost_c) * 100 - fee
            cru2 = (ep["cred_c"] - cost_c) * 100 - 2 * fee
            a = self.agg; a[0] += 1; a[1] += pas; a[2] += pas2
            a[3] += cru; a[4] += cru2
            a[5] += 1 if pas > 0 else 0; a[6] += pas * pas
            a[7] += pas * ep["scale"]; a[8] += pas2 * ep["scale"]
            self.sum_scale += ep["scale"]
            m = self.agg_month.setdefault(ep["month"], [0, 0.0, 0.0])
            m[0] += 1; m[1] += pas * ep["scale"]; m[2] += pas2 * ep["scale"]

    def on_end_of_algorithm(self):
        if self.pending:
            if self.fase == "dinero":
                self.missing_exit += len(self.pending); self._reason(8)
            self.pending = []
        n = self.agg[0]
        resumen = {"ruta": self.ruta, "fase": self.fase, "anio": 2026,
          "sesiones": self.n_sessions, "sin_senal": self.sin_senal,
          "con_cadena": self.con_cadena,
          "cobertura_cadena": (self.con_cadena / self.n_sessions
                               if self.n_sessions else None),
          "intentadas": self.attempted, "ejecutables": self.executable,
          "reasons": self.reasons, "pasa_conteo_12": self.executable >= 12}
        if self.fase == "dinero":
            resumen.update({"salidas_ausentes": self.missing_exit,
              "cerradas": n,
              "media_pasiva": self.agg[1] / n if n else None,
              "media_pasiva_x2": self.agg[2] / n if n else None,
              "media_cruzada": self.agg[3] / n if n else None,
              "media_cruzada_x2": self.agg[4] / n if n else None,
              "win_pasiva": self.agg[5] / n if n else None,
              "total_escalado_pasiva": self.agg[7],
              "total_escalado_pasiva_x2": self.agg[8],
              "escala_media": self.sum_scale / n if n else None,
              "agg": self.agg, "agg_month_escalado": self.agg_month})
        key = f"matrix_v3_{self.ruta}_{self.fase}_2026.json"
        ok = self.object_store.save(key, json.dumps(resumen))
        self.log(f"FIN ruta={self.ruta} fase={self.fase} "
                 f"sesiones={self.n_sessions} sin_senal={self.sin_senal} "
                 f"intentadas={self.attempted} ejecutables={self.executable} "
                 f"cerradas={n} key={key} guardado={ok}")
