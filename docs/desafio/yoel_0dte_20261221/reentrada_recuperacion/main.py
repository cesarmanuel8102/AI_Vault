from AlgorithmImports import *
from collections import deque
from datetime import timedelta
import json
from math import sqrt

from first_rebound_core import select_first_rebound
from zero_dte_core import (
    adverse_failure_to_launch_due,
    contract_quantity,
    checkpoint_snapshot,
    failure_to_launch_due,
    friction_within_target,
    quality_signal,
    select_contract_by_delta,
    select_expiry,
)


class YoelZeroDteFirstRebound20261025(QCAlgorithm):
    TICKERS = ['DIA', 'GLD', 'IWM', 'QQQ', 'SPY', 'USO']

    def initialize(self):
        self.start_year = int(self.get_parameter("start_year") or 2025)
        self.end_year = int(self.get_parameter("end_year") or 2026)
        end_month, end_day = (10, 25) if self.end_year == 2026 else (12, 31)
        self.window=self.get_parameter("window")
        self.arm=self.get_parameter("arm")
        if self.window=="recent":
            self.set_start_date(2026,10,26)
            self.set_end_date(2026,12,18)
        else:
            self.set_start_date(2023,1,1)
            self.set_end_date(2024,12,31)
        self.watches={}
        self.counts={k:0 for k in ("eligible_tp","bad_anchor","pulled","cross","censored","no_next_minute","quote_skip","budget_skip","economics_or_capacity","reentered")}
        self.re_ids=[]
        self.data_days={k:set() for k in self.TICKERS}
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.set_benchmark("SPY")
        self.target_delta = float(self.get_parameter("target_delta") or 0.50)
        self.target_dte = int(self.get_parameter("target_dte") or 0)
        self.candidate_limit = 20
        self.take_profit = float(self.get_parameter("take_profit") or 0.35)
        self.max_hold_minutes = int(self.get_parameter("max_hold_minutes") or 0)
        self.failure_minutes = int(self.get_parameter("failure_minutes") or 0)
        self.failure_min_pnl = float(self.get_parameter("failure_min_pnl") or 0)
        self.failure_underlying_adverse = str(self.get_parameter("failure_underlying_adverse") or "false").lower() == "true"
        self.economics_gate = str(self.get_parameter("economics_gate") or "false").lower() == "true"
        self.quality_filter = str(self.get_parameter("quality_filter") or "false").lower() == "true"
        self.trace_mode = str(self.get_parameter("trace_mode") or "false").lower() == "true"
        self.trace_checkpoints = (3, 5, 10, 15, 30)
        if not 0 < self.target_delta < 1:
            raise ValueError("target_delta must be between zero and one")
        if self.target_dte < 0:
            raise ValueError("target_dte must be non-negative")
        if self.take_profit <= 0:
            raise ValueError("take_profit must be positive")

        self.hourly = {}
        self.daily = {}
        self.regimes = {}
        self.used_levels = {}
        self.pending_signals = {}
        self.pending_contracts = {}
        self.positions = {}
        self.signals = self.entries = self.closed = 0
        self.target_exits = self.time_exits = self.failure_exits = 0
        self.quality_skips = 0
        self.no_expiry_skips = self.quote_skips = 0
        self.entry_rejects = self.close_rejects = 0
        self.economics_skips = 0
        self.entry_deltas = []
        self.entry_dtes = []
        self.period_signals = {20: 0, 40: 0, 100: 0, 200: 0}

        for ticker in self.TICKERS:
            security = self.add_equity(ticker, Resolution.MINUTE, data_normalization_mode=DataNormalizationMode.RAW)
            security.set_fee_model(InteractiveBrokersFeeModel())
            symbol = security.symbol
            self.hourly[symbol] = deque(maxlen=220)
            self.daily[symbol] = deque(maxlen=50)
            self.regimes[symbol] = 0
            self.used_levels[symbol] = set()
            consolidator = TradeBarConsolidator(timedelta(hours=1), start_time=timedelta(hours=9, minutes=30))
            consolidator.data_consolidated += lambda sender, bar, selected=symbol: self._on_hourly(selected, bar)
            self.subscription_manager.add_consolidator(symbol, consolidator)
            self.consolidate(symbol, Resolution.DAILY, lambda bar, selected=symbol: self.daily[selected].append(bar))

        self.set_warm_up(timedelta(days=120))
        self.schedule.on(self.date_rules.every_day("SPY"), self.time_rules.before_market_close("SPY", 5), self._close_all)

    @staticmethod
    def _sma(values, period):
        return sum(values[-period:]) / period

    @staticmethod
    def _std(values, period):
        sample = values[-period:]
        mean = sum(sample) / period
        return sqrt(sum((value - mean) ** 2 for value in sample) / period)

    @staticmethod
    def _atr(bars, period=14):
        values = []
        for index in range(len(bars) - period, len(bars)):
            bar = bars[index]
            previous = float(bars[index - 1].close)
            values.append(max(float(bar.high - bar.low), abs(float(bar.high) - previous), abs(float(bar.low) - previous)))
        return sum(values) / len(values)

    def _daily_direction(self, symbol):
        bars = self.daily[symbol]
        if len(bars) < 40:
            return 0
        closes = [float(item.close) for item in bars]
        sma20, sma40 = self._sma(closes, 20), self._sma(closes, 40)
        return 1 if closes[-1] > sma20 > sma40 else (-1 if closes[-1] < sma20 < sma40 else 0)

    def _on_hourly(self, symbol, bar):
        bars = self.hourly[symbol]
        bars.append(bar)
        if self.is_warming_up or len(bars) < 202 or len(self.daily[symbol]) < 40:
            return
        closes = [float(item.close) for item in bars]
        levels = {period: self._sma(closes, period) for period in (20, 40, 100, 200)}
        close = closes[-1]
        direction = 1 if close > levels[20] > levels[40] > levels[100] > levels[200] else (-1 if close < levels[20] < levels[40] < levels[100] < levels[200] else 0)
        if direction != self.regimes[symbol]:
            self.regimes[symbol] = direction
            self.used_levels[symbol].clear()
        ticker = symbol.value
        if direction == 0 or ticker in self.positions or ticker in self.pending_signals or ticker in self.pending_contracts:
            return
        if len(self.positions) + len(self.pending_contracts) >= 10:
            return
        atr = self._atr(list(bars))
        previous = bars[-2]
        avg_volume = sum(float(item.volume) for item in list(bars)[-21:-1]) / 20
        relative_volume = float(bar.volume) / avg_volume if avg_volume else 0
        signal = select_first_rebound(
            direction=direction, daily_direction=self._daily_direction(symbol),
            open=float(bar.open), high=float(bar.high), low=float(bar.low), close=close,
            previous_low=float(previous.low), previous_high=float(previous.high), atr=atr,
            bb_mid=levels[20], bb_mid_previous=self._sma(closes[:-1], 20),
            bb_width=4 * self._std(closes, 20), bb_width_previous=4 * self._std(closes[:-1], 20),
            relative_volume=relative_volume,
            levels=levels, used_levels=self.used_levels[symbol],
        )
        if signal is None:
            return
        close_location = (
            (close - float(bar.low)) / float(bar.high - bar.low)
            if direction > 0 and bar.high > bar.low
            else (float(bar.high) - close) / float(bar.high - bar.low)
            if direction < 0 and bar.high > bar.low
            else 0
        )
        if self.quality_filter and not quality_signal(
            direction, float(bar.open), float(bar.high), float(bar.low), close, relative_volume
        ):
            self.quality_skips += 1
            return
        period = signal["period"]
        self.used_levels[symbol].add(period)
        self.signals += 1
        self.period_signals[period] += 1
        self.pending_signals[ticker] = {
            "underlying": symbol,
            "direction": direction,
            "period": period,
            "created": self.time,
            "relative_volume": relative_volume,
            "close_location": close_location,
            "level_price": float(levels[period]),
            "signal_low": float(bar.low),
            "signal_high": float(bar.high),
        }

    def on_data(self, data):
        for split in data.splits.values():
            symbol = split.symbol
            if symbol in self.hourly and split.split_factor != 1:
                self.hourly[symbol].clear()
                self.daily[symbol].clear()
                self.used_levels[symbol].clear()
                self.regimes[symbol] = 0
        if self.is_warming_up:
            return
        self._subscribe_contracts()
        self._enter_ready_contracts(data)
        self._manage_positions()
        self._follow_reentries()
        for sym in self.hourly:
            if self._fresh_equity(sym) is not None:self.data_days[sym.value].add(self.time.date())

    def _subscribe_contracts(self):
        for ticker, signal in list(self.pending_signals.items()):
            underlying = signal["underlying"]
            spot = float(self.securities[underlying].price)
            if spot <= 0 or not self.is_market_open(underlying):
                continue
            right = OptionRight.CALL if signal["direction"] > 0 else OptionRight.PUT
            contracts = self.option_chain_provider.get_option_contract_list(underlying, self.time)
            directional = [item for item in contracts if item.id.option_right == right]
            expiry = select_expiry([item.id.date.date() for item in directional], self.time.date(), self.target_dte)
            if expiry is None:
                self.no_expiry_skips += 1
                self.pending_signals.pop(ticker, None)
                continue
            expiry_contracts = [item for item in directional if item.id.date.date() == expiry]
            candidates = sorted(
                expiry_contracts,
                key=lambda item: abs(float(item.id.strike_price) - spot),
            )[:self.candidate_limit]
            for contract in candidates:
                security = self.add_option_contract(contract, Resolution.MINUTE)
                security.set_fee_model(InteractiveBrokersFeeModel())
                security.set_slippage_model(ConstantSlippageModel(0.01))
                security.price_model = OptionPriceModels.QuantLib.crank_nicolson_fd()
            self.pending_contracts[ticker] = {**signal, "contracts": candidates, "subscribed": self.time}
            self.pending_signals.pop(ticker, None)

    def _enter_ready_contracts(self, data):
        contract_data_by_symbol = {
            contract_data.symbol: contract_data
            for chain in data.option_chains.values()
            for contract_data in chain
        }
        for ticker, context in list(self.pending_contracts.items()):
            candidates = []
            for contract in context["contracts"]:
                contract_data = contract_data_by_symbol.get(contract)
                delta = float(contract_data.greeks.delta) if contract_data is not None else None
                candidates.append({
                    "symbol": contract,
                    "delta": delta,
                    "bid": float(contract_data.bid_price) if contract_data is not None else 0,
                    "ask": float(contract_data.ask_price) if contract_data is not None else 0,
                })
            selected = select_contract_by_delta(candidates, self.target_delta)
            if selected is None:
                if self.time - context["subscribed"] > timedelta(minutes=30):
                    self.quote_skips += 1
                    self._remove_candidates(context["contracts"])
                    self.pending_contracts.pop(ticker, None)
                continue
            contract = selected["symbol"]
            ask, bid = float(selected["ask"]), float(selected["bid"])
            if self.economics_gate and not friction_within_target(ask, self.take_profit):
                self.economics_skips += 1
                self._remove_candidates(context["contracts"])
                self.pending_contracts.pop(ticker, None)
                continue
            quantity = contract_quantity(float(self.portfolio.cash), float(self.portfolio.total_portfolio_value), ask)
            if quantity < 1:
                self.quote_skips += 1
                self._remove_candidates(context["contracts"])
                self.pending_contracts.pop(ticker, None)
                continue
            entry_dte = (contract.id.date.date() - self.time.date()).days
            tag = (
                f"ENTRY|{ticker}|D{self.target_delta:.2f}|DTE{entry_dte}|MA{context['period']}"
                f"|RV{context['relative_volume']:.2f}|CL{context['close_location']:.2f}"
            )
            before_buy=float(self.portfolio.cash)
            ticket = self.market_order(contract, quantity, tag=tag)
            if ticket.status != OrderStatus.FILLED:
                self.entry_rejects += 1
                if ticket.status not in (OrderStatus.CANCELED, OrderStatus.INVALID):
                    ticket.cancel("ENTRY_NOT_FILLED")
                self._remove_candidates(context["contracts"])
                self.pending_contracts.pop(ticker, None)
                continue
            self._remove_candidates(context["contracts"], keep=contract)
            self.positions[ticker] = {
                **context,
                "contract": contract,
                "quantity": int(ticket.quantity_filled),
                "cash_cost":before_buy-float(self.portfolio.cash),
                "entry_price": float(ticket.average_fill_price),
                "entry_delta": abs(float(selected["delta"])),
                "entry_dte": entry_dte,
                "entry_time": self.time,
                "entry_date": self.time.date(),
                "underlying_entry": float(self.securities[context["underlying"]].price),
                "traced_checkpoints": set(),
                "failure_checked": False,
                "closing": False,
            }
            self.entry_deltas.append(abs(float(selected["delta"])))
            self.entry_dtes.append(entry_dte)
            self.entries += 1
            if self.trace_mode:
                self.debug("TRACE|" + json.dumps({
                    "type": "entry",
                    "ticker": ticker,
                    "time": self.time.isoformat(),
                    "direction": context["direction"],
                    "period": context["period"],
                    "entry_price": float(ticket.average_fill_price),
                    "entry_delta": abs(float(selected["delta"])),
                    "entry_dte": entry_dte,
                    "quantity": int(ticket.quantity_filled),
                    "relative_volume": round(context["relative_volume"], 6),
                    "close_location": round(context["close_location"], 6),
                    "level_price": context["level_price"],
                    "signal_low": context["signal_low"],
                    "signal_high": context["signal_high"],
                    "underlying_entry": self.positions[ticker]["underlying_entry"],
                    "estimated_roundtrip_friction": round(0.033 / float(ticket.average_fill_price), 6),
                }, separators=(",", ":")))
            self.pending_contracts.pop(ticker, None)

    def _remove_candidates(self, contracts, keep=None):
        for contract in contracts:
            if contract != keep and contract in self.securities and all(w["contract"]!=contract for w in self.watches.values()):
                self.remove_security(contract)

    def _manage_positions(self):
        for ticker, position in list(self.positions.items()):
            if position["closing"]:
                continue
            bid = float(self.securities[position["contract"]].bid_price)
            if bid <= 0 or position["entry_price"] <= 0:
                continue
            self._trace_position(ticker, position, bid)
            pnl = bid / position["entry_price"] - 1
            underlying_now = float(self.securities[position["underlying"]].price)
            directional_underlying_return = position["direction"] * (underlying_now / position["underlying_entry"] - 1)
            minutes_held = (self.time - position["entry_time"]).total_seconds() / 60
            failure_checkpoint_due = (
                self.failure_minutes > 0
                and not position["failure_checked"]
                and minutes_held >= self.failure_minutes
            )
            if failure_checkpoint_due:
                position["failure_checked"] = True
            if pnl >= self.take_profit:
                self._close(ticker, "TARGET")
            elif failure_checkpoint_due and (
                adverse_failure_to_launch_due(
                    minutes_held,
                    pnl,
                    directional_underlying_return,
                    self.failure_minutes,
                    self.failure_min_pnl,
                )
                if self.failure_underlying_adverse
                else failure_to_launch_due(
                    minutes_held,
                    pnl,
                    self.failure_minutes,
                    self.failure_min_pnl,
                )
            ):
                self._close(ticker, "FAILURE_EXIT")
            elif self.max_hold_minutes > 0 and self.time - position["entry_time"] >= timedelta(minutes=self.max_hold_minutes):
                self._close(ticker, "TIME_EXIT")
            elif self.time.date() > position["entry_date"] or (self.time.hour == 15 and self.time.minute >= 55):
                self._close(ticker, "TIME_EXIT")

    def _trace_position(self, ticker, position, bid):
        if not self.trace_mode:
            return
        elapsed = (self.time - position["entry_time"]).total_seconds() / 60
        option = self.securities[position["contract"]]
        underlying_now = float(self.securities[position["underlying"]].price)
        invalidation = position["signal_low"] if position["direction"] > 0 else position["signal_high"]
        snapshot = checkpoint_snapshot(
            position["entry_price"], bid, float(option.ask_price),
            position["underlying_entry"], underlying_now, position["direction"],
            position["level_price"], invalidation,
        )
        if snapshot is None:
            return
        for checkpoint in self.trace_checkpoints:
            if elapsed < checkpoint or checkpoint in position["traced_checkpoints"]:
                continue
            position["traced_checkpoints"].add(checkpoint)
            record = {
                "type": "checkpoint",
                "ticker": ticker,
                "entry_time": position["entry_time"].isoformat(),
                "time": self.time.isoformat(),
                "checkpoint": checkpoint,
                **snapshot,
            }
            self.debug("TRACE|" + json.dumps(record, separators=(",", ":")))

    def _close(self, ticker, reason):
        position = self.positions.get(ticker)
        if position is None or position["closing"]:
            return
        position["closing"] = True
        before_sell=float(self.portfolio.cash)
        ticket = self.market_order(position["contract"], -position["quantity"], tag=f"{reason}|{ticker}|D{position['entry_delta']:.2f}|DTE{position['entry_dte']}|MA{position['period']}")
        if ticket.status != OrderStatus.FILLED:
            self.close_rejects += 1
            position["closing"] = False
            return
        if self.trace_mode:
            self.debug("TRACE|" + json.dumps({
                "type": "exit", "ticker": ticker,
                "entry_time": position["entry_time"].isoformat(),
                "time": self.time.isoformat(), "reason": reason,
                "exit_price": float(ticket.average_fill_price),
            }, separators=(",", ":")))
        self.positions.pop(ticker, None)
        proceeds=float(self.portfolio.cash)-before_sell
        watch=(reason=="TARGET" and not position.get("reentry") and self._watch_tp(ticker,position,proceeds))
        if not watch:self.remove_security(position["contract"])
        self.closed += 1
        if reason == "TARGET":
            self.target_exits += 1
        elif reason == "FAILURE_EXIT":
            self.failure_exits += 1
        else:
            self.time_exits += 1

    def _close_all(self):
        for ticker in list(self.watches):
            self.counts["censored"]+=1
            self._drop_watch(ticker)
        self.pending_signals.clear()
        for context in self.pending_contracts.values():
            self._remove_candidates(context["contracts"])
        self.pending_contracts.clear()
        for ticker in list(self.positions):
            self._close(ticker, "TIME_EXIT")

    def on_end_of_algorithm(self):
        for key,value in self.counts.items():self.set_runtime_statistic("R "+key,str(value))
        self.set_runtime_statistic("Reentry ids",",".join(self.re_ids) or "none")
        for key,days in self.data_days.items():
            self.set_runtime_statistic("Coverage "+key, str(len(days))+"/"+str(min(days,default=""))+"/"+str(max(days,default="")))

        self.set_runtime_statistic("Target Delta", f"{self.target_delta:.2f}")
        self.set_runtime_statistic("Target DTE", str(self.target_dte))
        average_delta = sum(self.entry_deltas) / len(self.entry_deltas) if self.entry_deltas else 0
        average_dte = sum(self.entry_dtes) / len(self.entry_dtes) if self.entry_dtes else 0
        self.set_runtime_statistic("Average Entry Delta", f"{average_delta:.4f}")
        self.set_runtime_statistic("Average Entry DTE", f"{average_dte:.2f}")
        self.set_runtime_statistic("Take Profit", f"{self.take_profit:.2%}")
        self.set_runtime_statistic("Max Hold Minutes", str(self.max_hold_minutes))
        self.set_runtime_statistic("Failure Minutes", str(self.failure_minutes))
        self.set_runtime_statistic("Failure Minimum PnL", f"{self.failure_min_pnl:.2%}")
        self.set_runtime_statistic("Failure Underlying Adverse", str(self.failure_underlying_adverse))
        self.set_runtime_statistic("Economics Gate", str(self.economics_gate))
        self.set_runtime_statistic("Economics Skips", str(self.economics_skips))
        self.set_runtime_statistic("Quality Filter", str(self.quality_filter))
        self.set_runtime_statistic("Trace Mode", str(self.trace_mode))
        self.set_runtime_statistic("Signals", str(self.signals))
        self.set_runtime_statistic("Entries", str(self.entries))
        self.set_runtime_statistic("Closed", str(self.closed))
        self.set_runtime_statistic("Target Exits", str(self.target_exits))
        self.set_runtime_statistic("Time Exits", str(self.time_exits))
        self.set_runtime_statistic("Failure Exits", str(self.failure_exits))
        self.set_runtime_statistic("Quality Skips", str(self.quality_skips))
        self.set_runtime_statistic("No 0DTE Skips", str(self.no_expiry_skips))
        self.set_runtime_statistic("Quote Skips", str(self.quote_skips))
        self.set_runtime_statistic("Entry Rejects", str(self.entry_rejects))
        self.set_runtime_statistic("Close Rejects", str(self.close_rejects))
        for period, count in self.period_signals.items():
            self.set_runtime_statistic(f"MA{period} Signals", str(count))

    def _fresh_equity(self,sym):
        b=self.current_slice.bars.get(sym)
        return b if b is not None and not b.is_fill_forward and b.end_time==self.time else None

    def _drop_watch(self,ticker):
        w=self.watches.pop(ticker,None)
        if not w:return
        sym=w["contract"]
        if ticker not in self.pending_contracts and not self.securities[sym].invested:
            self.remove_security(sym)

    def _watch_tp(self,ticker,old,sale):
        bar=self._fresh_equity(old["underlying"])
        if bar is None:
            self.counts["bad_anchor"]+=1
            return False
        if ticker in self.watches:self._drop_watch(ticker)
        close=self.securities[old["underlying"]].exchange.hours.get_next_market_close(self.time,False)-timedelta(minutes=5)
        if self.time>=close:return False
        self.watches[ticker]=dict(old, anchor=float(bar.close), sold=self.time, deadline=close,
            gain=sale-old["cash_cost"],prev=None,prev_adverse=False,due=None,pulled=False)
        self.counts["eligible_tp"]+=1
        return True

    def _follow_reentries(self):
        for ticker,w in list(self.watches.items()):
            if self.time<=w["sold"]:continue
            if self.time>=w["deadline"] or ticker in self.positions or ticker in self.pending_contracts or ticker in self.pending_signals:
                self.counts["censored"]+=1
                self._drop_watch(ticker)
                continue
            if w["due"] is not None:
                if self.time==w["due"]:
                    self._reenter(ticker,w)
                else:self.counts["no_next_minute"]+=1
                self._drop_watch(ticker)
                continue
            bar=self._fresh_equity(w["underlying"])
            if bar is None:continue
            move=w["direction"]*(float(bar.close)-w["anchor"])
            if move<0 and not w["pulled"]:
                self.counts["pulled"]+=1
                w["pulled"]=True
            if move>=0 and w["prev_adverse"] and w["prev"]==self.time-timedelta(minutes=1):
                w["due"]=self.time+timedelta(minutes=1)
                self.counts["cross"]+=1
            w["prev"]=self.time
            w["prev_adverse"]=move<0

    def _reenter(self,ticker,w):
        if self.arm=="cash":return
        sym=w["contract"]
        if sym.id.date.date()!=self.time.date():raise RuntimeError("DTE")
        bar=self.current_slice.quote_bars.get(sym)
        if (bar is None or bar.is_fill_forward or bar.end_time!=self.time or bar.ask is None or bar.bid is None
            or not 0<float(bar.bid.close)<=float(bar.ask.close) or bar.last_ask_size<=0 or bar.last_bid_size<=0):
            self.counts["quote_skip"]+=1
            return
        ask=float(bar.ask.close)
        if not friction_within_target(ask,self.take_profit) or len(self.positions)+len(self.pending_contracts)>=10:
            self.counts["economics_or_capacity"]+=1
            return
        sec=self.securities[sym]
        budget=min(float(self.portfolio.cash),w["cash_cost"] if self.arm=="primary" else w["gain"])
        qty=min(w["quantity"],int(bar.last_ask_size))
        mult=float(sec.symbol_properties.contract_multiplier)
        while qty>0:
            order=MarketOrder(sym,qty,self.utc_time)
            fee=float(sec.fee_model.get_order_fee(OrderFeeParameters(sec,order)).value.amount)
            slip=float(sec.slippage_model.get_slippage_approximation(sec,order))
            reserve=max(2.,1.30*qty)
            if (ask+slip)*qty*mult+fee+reserve<=budget:break
            qty-=1
        if qty<1:
            self.counts["budget_skip"]+=1
            return
        start=float(self.portfolio.cash)
        buy=self.market_order(sym,qty,tag="REENTRY|"+ticker)
        if buy.status!=OrderStatus.FILLED or int(buy.quantity_filled)!=qty:
            raise RuntimeError("Uncertified reentry fill")
        cost=start-float(self.portfolio.cash)
        if cost+reserve>budget+.02:raise RuntimeError("Budget exceeded")
        self.re_ids.append(str(buy.order_id))
        self.positions[ticker]=dict(w, reentry=True,quantity=qty,entry_time=self.time,entry_date=self.time.date(),
                    entry_price=float(buy.average_fill_price),underlying_entry=float(self.securities[w["underlying"]].price),
                    cash_cost=cost,failure_checked=False,closing=False,traced_checkpoints=set())
        self.counts["reentered"]+=1
