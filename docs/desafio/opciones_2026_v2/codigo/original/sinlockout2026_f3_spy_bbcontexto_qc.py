# SIN LOCKOUT + DINERO 2026 - orden Csar 2026-12-20.
# Pre-registro PREREGISTRO_SIN_LOCKOUT_DINERO_2026_2026-12-20.md
# Senal identica a frec2026; lockout eliminado; una posicion a la vez;
# TP+50 mitad, trailing-20, +100, stop-50, salida vto-2.
from AlgorithmImports import *
from datetime import timedelta, date

VARIANT = "F3_SPY_VERTICAL_BBCONTEXTO_SINLOCKOUT"
TICKER = "SPY"
BB_CONTEXTO = True
TRADE_START = date(2026, 1, 1)
TRADE_END = date(2026, 12, 18)
PRESUPUESTO = 1500.0

class DineroSinLockout2026(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025, 6, 1)
        self.set_end_date(2026, 12, 18)
        self.set_cash(10000)
        self.und = self.add_equity(TICKER, Resolution.MINUTE).symbol
        opt = self.add_option(TICKER, Resolution.MINUTE)
        self.opt = opt.symbol
        opt.set_filter(-30, 30, timedelta(days=5), timedelta(days=17))
        self.daily = []
        self.cur = None
        self.evaluado = None
        self.pos = None
        self.n_ops = 0
        self.salidas = {}
        self.pnl_aprox = 0.0
        self.dias_senal_posicion = 0
        self.n_senales = 0
        self.n_dias_score = 0
        self.vetos = {}
        self.debitos = []
        self.spreads = []
        hist = self.history(self.und, 320, Resolution.DAILY)
        if hist is not None and not hist.empty:
            for idx, row in hist.iterrows():
                ts = idx[1] if isinstance(idx, tuple) else idx
                self.daily.append((ts.date(), float(row["open"]), float(row["high"]),
                                   float(row["low"]), float(row["close"]),
                                   float(row["volume"])))
        self.debug(f"INIT_DINERO variante={VARIANT} ticker={TICKER} dias_semilla={len(self.daily)}")

    def _veto(self, motivo):
        self.vetos[motivo] = self.vetos.get(motivo, 0) + 1

    def _roll_day(self, now, bar):
        if self.cur is not None and self.cur[0] != now.date():
            if not self.daily or self.cur[0] > self.daily[-1][0]:
                self.daily.append(tuple(self.cur))
            self.cur = None
        if self.cur is None:
            self.cur = [now.date(), float(bar.open), float(bar.high),
                        float(bar.low), float(bar.close), float(bar.volume)]
        else:
            self.cur[2] = max(self.cur[2], float(bar.high))
            self.cur[3] = min(self.cur[3], float(bar.low))
            self.cur[4] = float(bar.close)
            self.cur[5] += float(bar.volume)

    def _score(self, spot):
        closes = [d[4] for d in self.daily]
        if len(closes) < 205:
            return None
        def ma(n): return sum(closes[-n:]) / n
        ma20, ma40, ma100, ma200 = ma(20), ma(40), ma(100), ma(200)
        s1 = 1 if ma20 > ma40 else (-1 if ma20 < ma40 else 0)
        s2 = 1 if ma100 > ma200 else (-1 if ma100 < ma200 else 0)
        techo = max(d[2] for d in self.daily[-20:])
        piso = min(d[3] for d in self.daily[-20:])
        s3 = 1 if spot > techo else (-1 if spot < piso else 0)
        vols = [d[5] for d in self.daily]
        vol_ok = vols[-1] > 1.2 * (sum(vols[-20:]) / 20)
        atrs = []
        for i in range(1, len(self.daily)):
            h, l, pc = self.daily[i][2], self.daily[i][3], self.daily[i-1][4]
            atrs.append(max(h - l, abs(h - pc), abs(l - pc)))
        atr14 = sum(atrs[-14:]) / 14
        hist_atr = [sum(atrs[j-14:j]) / 14 for j in range(14, len(atrs) + 1)]
        med = sorted(hist_atr[-60:])[len(hist_atr[-60:]) // 2]
        atr_ok = atr14 > med
        ult120 = sorted(hist_atr[-120:])
        atr_p70 = ult120[min(len(ult120) - 1, int(0.70 * len(ult120)))]
        direccion = 1 if spot > ma20 else (-1 if spot < ma20 else 0)
        s4 = direccion if (vol_ok and atr_ok) else 0
        serie = closes[-14:] + [spot]
        gains = sum(max(serie[i+1] - serie[i], 0) for i in range(14)) / 14
        losses = sum(max(serie[i] - serie[i+1], 0) for i in range(14)) / 14
        rsi = 100.0 if losses == 0 else 100 - 100 / (1 + gains / losses)
        s5 = 1 if 55 <= rsi <= 75 else (-1 if 25 <= rsi <= 45 else 0)
        def ancho(serie_bb):
            m = sum(serie_bb) / len(serie_bb)
            sd = (sum((x - m) ** 2 for x in serie_bb) / len(serie_bb)) ** 0.5
            return 4 * sd / m if m else 0
        bb_w = ancho(closes[-19:] + [spot])
        anchos = [ancho(closes[i-19:i+1]) for i in range(19, len(closes))]
        bb_med = sorted(anchos[-60:])[len(anchos[-60:]) // 2] if anchos else bb_w
        return dict(score=s1+s2+s3+s4+s5, s=(s1, s2, s3, s4, s5),
                    atr14=atr14, atr_p70=atr_p70, rsi=rsi,
                    bb_w=bb_w, bb_med=bb_med)

    def _evaluar(self, data, now, spot):
        sc = self._score(spot)
        if sc is None:
            self._veto("sin_historia"); return
        if abs(sc["score"]) < 2:
            self._veto("score"); return
        self.n_dias_score += 1
        if sc["atr14"] < sc["atr_p70"]:
            self._veto("altavol"); return
        if BB_CONTEXTO and sc["bb_w"] <= sc["bb_med"]:
            self._veto("bb_contexto_ancho"); return
        if self.pos:
            self.dias_senal_posicion += 1
            self._veto("posicion_abierta"); return
        direccion = 1 if sc["score"] > 0 else -1
        chain = data.option_chains.get(self.opt)
        if chain is None:
            self._veto("sin_cadena"); return
        right = OptionRight.CALL if direccion > 0 else OptionRight.PUT
        pool = [c for c in chain if c.right == right
                and 7 <= (c.expiry.date() - now.date()).days <= 15
                and c.bid_price > 0 and c.ask_price > 0
                and c.greeks is not None and c.greeks.delta]
        if not pool:
            self._veto("sin_contratos"); return
        expiry = min({c.expiry for c in pool},
                     key=lambda e: abs((e.date() - now.date()).days - 14))
        pool = [c for c in pool if c.expiry == expiry]
        larga = min(pool, key=lambda c: abs(abs(c.greeks.delta) - 0.50))
        corta_pool = [c for c in pool if c.symbol != larga.symbol]
        if not corta_pool:
            self._veto("sin_pata_corta"); return
        corta = min(corta_pool, key=lambda c: abs(abs(c.greeks.delta) - 0.25))
        debito = float(larga.ask_price) - float(corta.bid_price)
        ancho_spread = abs(float(larga.strike) - float(corta.strike))
        spread_larga = float(larga.ask_price) - float(larga.bid_price)
        spread_corta = float(corta.ask_price) - float(corta.bid_price)
        if debito <= 0 or debito >= 0.8 * ancho_spread:
            self._veto("debito_no_ejecutable"); return
        if spread_larga > 0.30 or spread_corta > 0.30:
            self._veto("spread_pata"); return
        pares = int(PRESUPUESTO // (debito * 100 * 2))
        if pares < 1:
            self._veto("presupuesto_pares"); return
        self.n_senales += 1
        self.debitos.append(debito)
        self.spreads.append(spread_larga + spread_corta)
        n = 2 * pares
        self.market_order(larga.symbol, n)
        self.market_order(corta.symbol, -n)
        self.pos = dict(sym=larga.symbol, sym_short=corta.symbol, qty=n,
                        debito=debito, dir=direccion, expiry=expiry.date(),
                        max_bid=debito, tp_hecho=False, fecha=now.date(),
                        score=sc["score"])
        self.n_ops += 1
        self.debug(f"ENTRY {now} variante={VARIANT} dir={direccion} "
                   f"score={sc['score']} spot={spot:.2f} Klong={larga.strike} "
                   f"Kshort={corta.strike} exp={expiry.date()} debito={debito:.2f} "
                   f"ancho={ancho_spread:.2f} pares={pares} "
                   f"spread_larga={spread_larga:.2f} spread_corta={spread_corta:.2f} "
                   f"bb_w={sc['bb_w']:.4f} bb_med={sc['bb_med']:.4f}")


    def _bid_actual(self, data):
        chain = data.option_chains.get(self.opt)
        if chain:
            largo = corto = None
            for c in chain:
                if c.symbol == self.pos["sym"]:
                    largo = float(c.bid_price)
                if c.symbol == self.pos["sym_short"]:
                    corto = float(c.ask_price)
            if largo is not None and corto is not None:
                return largo - corto
        return None

    def _salir(self, now, bid, motivo, qty=None):
        q = qty if qty is not None else self.pos["qty"]
        self.salidas[motivo] = self.salidas.get(motivo, 0) + 1
        if bid is not None:
            self.pnl_aprox += (bid - self.pos["debito"]) * q * 100
        self.debug(f"EXIT {now} motivo={motivo} qty={q} bid={bid} "
                   f"debito={self.pos['debito']:.2f} max_bid={self.pos['max_bid']:.2f} "
                   f"tp_hecho={self.pos['tp_hecho']}")
        self.market_order(self.pos["sym"], -q)
        self.market_order(self.pos["sym_short"], q)
        if qty is None:
            self.pos = None
        else:
            self.pos["qty"] -= q

    def _gestionar(self, data, now):
        if not self.pos:
            return
        abiertas = [h for h in self.portfolio.values()
                    if h.quantity != 0 and h.type == SecurityType.OPTION]
        if not abiertas:
            self.debug(f"POS_CERRADA_EXTERNA {now} pos={self.pos}")
            self.salidas["cerrada_externa"] = self.salidas.get("cerrada_externa", 0) + 1
            self.pos = None; return
        bid = self._bid_actual(data)
        dias = (self.pos["expiry"] - now.date()).days
        if now.date() >= TRADE_END and (now.hour, now.minute) >= (15, 30):
            self._salir(now, bid, "cierre_fin_medicion"); return
        if dias <= 2 and (now.hour, now.minute) >= (15, 30):
            self._salir(now, bid, "temporal_vto-2"); return
        if bid is None or bid <= 0:
            return
        if bid > self.pos["max_bid"]:
            self.pos["max_bid"] = bid
        debito = self.pos["debito"]
        if not self.pos["tp_hecho"]:
            if bid >= 1.5 * debito:
                mitad = self.pos["qty"] // 2
                self.pos["tp_hecho"] = True
                self.pos["max_bid"] = bid
                self._salir(now, bid, "tp_+50%_mitad", qty=mitad)
            elif bid <= 0.5 * debito:
                self._salir(now, bid, "stop_-50%")
        else:
            if bid >= 2.0 * debito:
                self._salir(now, bid, "tp_+100%")
            elif bid <= 0.8 * self.pos["max_bid"]:
                self._salir(now, bid, "trailing_-20%")

    def on_order_event(self, e):
        if e.status == OrderStatus.FILLED:
            self.debug(f"FILL {self.time} {e.symbol} qty={e.fill_quantity} "
                       f"px={e.fill_price} fee={e.order_fee}")
        elif e.status in (OrderStatus.INVALID, OrderStatus.CANCELED):
            self.debug(f"ORDER_EVENT {self.time} {e.symbol} status={e.status} msg={e.message}")

    def on_data(self, data):
        now = self.time
        bar = data.bars.get(self.und)
        if bar is None:
            return
        self._roll_day(now, bar)
        shares = self.portfolio[self.und].quantity
        abiertas = any(h.quantity != 0 and h.type == SecurityType.OPTION
                       for h in self.portfolio.values())
        if shares != 0 and not abiertas and not self.pos:
            self.debug(f"ASSIGNMENT_CLEANUP {now} {TICKER} qty={shares}")
            self.market_order(self.und, -shares)
        self._gestionar(data, now)
        if (TRADE_START <= now.date() <= TRADE_END
                and (now.hour, now.minute) == (10, 30)
                and self.evaluado != now.date()):
            self.evaluado = now.date()
            self._evaluar(data, now, float(bar.close))

    def on_end_of_algorithm(self):
        def mediana(xs):
            return sorted(xs)[len(xs) // 2] if xs else 0
        resid = [(str(h.symbol), h.quantity) for h in self.portfolio.values()
                 if h.quantity != 0]
        self.debug(f"FIN_DINERO variante={VARIANT} senales_ejecutables={self.n_senales} "
                   f"ops={self.n_ops} dias_score={self.n_dias_score} "
                   f"dias_senal_con_posicion={self.dias_senal_posicion} "
                   f"vetos={self.vetos} salidas={self.salidas} "
                   f"debito_mediano={mediana(self.debitos):.2f} "
                   f"spread_total_mediano={mediana(self.spreads):.2f} "
                   f"pnl_aprox={self.pnl_aprox:.2f} "
                   f"equity={self.portfolio.total_portfolio_value:.2f} "
                   f"residuales={resid}")
