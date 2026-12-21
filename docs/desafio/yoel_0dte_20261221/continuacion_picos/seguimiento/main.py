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
        self.set_start_date(self.start_year, 1, 1)
        self.set_end_date(self.end_year, end_month, end_day)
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
        self.observers={}
        self.runner_checks=0
        self.runner_m5_exits=0
        self.gate_count=0
        self.plan = self.get_parameter("plan")
        self.partials = self.full_targets = self.floor_misses = self.below_cost = self.fee_over = self.runners_target = 0
        self.units_left = self.units_started = 0
        self.worst_buffer = None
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
        self._observe()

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
            cash_in = float(self.portfolio.cash)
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
                "initial_cost": cash_in - float(self.portfolio.cash),
                "scaled": False,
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
            self._record_entry(ticker,self.positions[ticker])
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
            if contract != keep and contract not in self.observers and contract in self.securities:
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
            if not position["scaled"] and pnl >= self.take_profit:
                self._take_block(ticker, position, bid)
            elif position["scaled"] and pnl >= 0.20:
                self.runners_target += 1
                self._close(ticker, "TARGET")
            elif (position["scaled"] and not position.get("runner_checked") and
                  minutes_held >= self.observers[position["contract"]]["tpmin"]+5 and
                  self._quote_snapshot(self.observers[position["contract"]]) is not None):
                position["runner_checked"]=True
                self.runner_checks+=1
                spot_at_tp=self.observers[position["contract"]]["trigger"]["spot"]
                if position["direction"]*(underlying_now-spot_at_tp)<=0:
                    self.runner_m5_exits+=1
                    self._close(ticker,"RUNNER_FADE_5")
                    continue
                # If an existing exit is due on this bar, preserve its priority as in the reference.
                if failure_checkpoint_due and adverse_failure_to_launch_due(minutes_held,pnl,directional_underlying_return,self.failure_minutes,self.failure_min_pnl):
                    self._close(ticker,"FAILURE_EXIT")
                elif self.time.hour==15 and self.time.minute>=55:
                    self._close(ticker,"TIME_EXIT")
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

    def _take_block(self, ticker, pos, bid):
        w=self.observers[pos["contract"]]
        shot=self._quote_snapshot(w)
        w["trigger"]=shot
        w["tpmin"]=int((self.time-w["entry"]).total_seconds()/60)
        w["gate"]=bool(shot and shot["atrmove"]>=0.25 and shot["intrinsic"]>=0.50)
        if not w["gate"]:
            self.full_targets+=1
            self._close(ticker,"TARGET")
            return
        self.gate_count+=1
        n = pos["quantity"]
        symbol = pos["contract"]
        security = self.securities[symbol]
        multiplier = float(security.symbol_properties.contract_multiplier)
        if self.plan == "half":
            qty = (n + 1) // 2
        else:
            goal = pos["initial_cost"] * (1.05 if self.plan == "cost5" else 1.0)
            qty = n
            for k in range(1,n):
                order = MarketOrder(symbol,-k,self.utc_time)
                fee = float(security.fee_model.get_order_fee(OrderFeeParameters(security,order)).value.amount)
                slip = float(security.slippage_model.get_slippage_approximation(security,order))
                # Conservative liquidation fee reserve for the residual, audited against its actual fill.
                reserve = max(2.0,1.30*(n-k))
                if (bid-slip)*k*multiplier-fee >= goal+reserve:
                    qty = k
                    break
        if qty >= n:
            self.full_targets += 1
            self._close(ticker, "TARGET")
            return
        before = float(self.portfolio.cash)
        sell = self.market_order(symbol,-qty,tag="BLOQUE1|"+ticker)
        if sell.status != OrderStatus.FILLED or int(sell.quantity_filled) != -qty:
            raise ValueError("Partial first-block execution; cannot certify result")
        received = float(self.portfolio.cash) - before
        pos["quantity"] -= qty
        pos["scaled"] = True
        pos["reserve"] = max(2.0,1.30*pos["quantity"])
        self.partials += 1
        self.units_left += pos["quantity"]
        self.units_started += n
        excess = received-pos["reserve"]-pos["initial_cost"]
        self.below_cost += int(excess < -0.005)
        self.worst_buffer = excess if self.worst_buffer is None else min(self.worst_buffer,excess)
        if self.plan != "half" and received-pos["reserve"] < goal-0.005:
            self.floor_misses += 1
            self._close(ticker, "FLOOR_MISS")

    def _close(self, ticker, reason):
        position = self.positions.get(ticker)
        if position is None or position["closing"]:
            return
        position["closing"] = True
        before_close = float(self.portfolio.cash)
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
        if int(ticket.quantity_filled) != -position["quantity"]:
            raise ValueError("Quantity left after final fill")
        if position["scaled"]:
            gross = float(ticket.average_fill_price) * position["quantity"] * float(self.securities[position["contract"]].symbol_properties.contract_multiplier)
            final_fee = gross - (float(self.portfolio.cash) - before_close)
            self.fee_over += int(final_fee > position["reserve"]+0.005)
        self.positions.pop(ticker, None)
        # The quote observer releases this subscription after the intraday cutoff.
        self.closed += 1
        if reason == "TARGET":
            self.target_exits += 1
        elif reason == "FAILURE_EXIT":
            self.failure_exits += 1
        else:
            self.time_exits += 1

    def _close_all(self):
        self.pending_signals.clear()
        for context in self.pending_contracts.values():
            self._remove_candidates(context["contracts"])
        self.pending_contracts.clear()
        for ticker in list(self.positions):
            self._close(ticker, "TIME_EXIT")

    def on_end_of_algorithm(self):
        for sym,w in list(self.observers.items()): self._finish_observation(sym,w)
        self.set_runtime_statistic("Runner M5 checks",str(self.runner_checks))
        self.set_runtime_statistic("Runner M5 exits",str(self.runner_m5_exits))
        self.set_runtime_statistic("Gate admitted",str(self.gate_count))
        for label,value in [("Blocks",self.partials),("Full at TP",self.full_targets),("Missed floor",self.floor_misses),
                            ("Below cost at block",self.below_cost),("Reserve exceeded",self.fee_over),("Runners TP20",self.runners_target),
                            ("Runner contracts",self.units_left),("Entry contracts scaled",self.units_started),("Min reserve surplus",self.worst_buffer)]:
            self.set_runtime_statistic(label,str(value))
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

    def _record_entry(self, ticker, p):
        contract = p["contract"]
        sec = self.securities[contract]
        underlying = p["underlying"]
        stop = self.securities[underlying].exchange.hours.get_next_market_close(self.time, False) - timedelta(minutes=5)
        w = dict(contract=contract, underlying=underlying, ticker=ticker, direction=p["direction"],
                 entry=self.time, limit=stop, cost=p["initial_cost"], size=p["quantity"],
                 spot=p["underlying_entry"], benchmark=float(self.securities["SPY"].price),
                 atr=self._atr(list(self.hourly[underlying])), entry_price=p["entry_price"],
                 multiplier=float(sec.symbol_properties.contract_multiplier), observations=0,
                 peak=None, after=None, trigger=None, gate=False)
        self.observers[contract] = w

    def _quote_snapshot(self, w):
        symbol = w["contract"]
        bar = self.current_slice.quote_bars.get(symbol)
        if (bar is None or bar.is_fill_forward or bar.end_time != self.time or
            bar.bid is None or bar.ask is None or bar.last_bid_size <= 0 or bar.last_ask_size <= 0):
            return None
        bid, ask = float(bar.bid.close), float(bar.ask.close)
        if not 0 < bid <= ask: return None
        sec = self.securities[symbol]
        spot = float(self.securities[w["underlying"]].price)
        spy = float(self.securities["SPY"].price)
        sign = w["direction"]
        intr = max(0., sign*(spot-float(symbol.id.strike_price)))
        move = sign*(spot-w["spot"])/w["atr"]
        qty = w["size"]
        order = MarketOrder(symbol,-qty,self.utc_time)
        slip = float(sec.slippage_model.get_slippage_approximation(sec,order))
        fee = float(sec.fee_model.get_order_fee(OrderFeeParameters(sec,order)).value.amount)
        net = (bid-slip)*qty*w["multiplier"]-fee-w["cost"]
        return dict(et=self.time.strftime("%H:%M"), m=int((self.time-w["entry"]).total_seconds()/60),
                    bid=bid, ask=ask, size=int(bar.last_bid_size), spot=spot, spy=spy,
                    atrmove=move, intrinsic=intr/((bid+ask)/2), market=sign*(spy/w["benchmark"]-1),
                    net=net, pct=100*net/w["cost"])

    def _finish_observation(self, symbol, w):
        data=dict(contract=symbol.value, ticker=w["ticker"],entry=w["entry"].isoformat(),cutoff=w["limit"].strftime("%H:%M"),
                  size=w["size"],cost=w["cost"],n=w["observations"],gate=w["gate"],tpmin=w.get("tpmin"),
                  peak=w["peak"],after=w["after"],trigger=w["trigger"],spot0=w["spot"],spy0=w["benchmark"])
        # Split by event to remain below a single log message length limit.
        for tag in ("peak","after","trigger"):
            part=data.pop(tag)
            if part is not None:
                self.log("YTRACE|"+json.dumps(dict(key=symbol.value,entry=data["entry"],kind=tag,obs=part),separators=(",",":")))
        self.log("YTRACE|"+json.dumps(dict(kind="entry",**data),separators=(",",":")))
        del self.observers[symbol]
        if symbol in self.securities and not self.securities[symbol].invested:
            self.remove_security(symbol)

    def _observe(self):
        for symbol,w in list(self.observers.items()):
            if self.time > w["limit"]:
                self._finish_observation(symbol,w)
                continue
            if self.time <= w["entry"]: continue
            shot=self._quote_snapshot(w)
            if shot is None: continue
            if "tpmin" in w and shot["m"]-w["tpmin"] in (5,15,30):
                self.log("STEP|"+json.dumps(dict(contract=symbol.value,entry=w["entry"].isoformat(),
                         lag=shot["m"]-w["tpmin"],obs=shot),separators=(",",":")))
            w["observations"]+=1
            if w["peak"] is None or shot["net"]>w["peak"]["net"]:
                w["peak"]=shot
            if "tpmin" in w and shot["m"]>=w["tpmin"] and (w["after"] is None or shot["net"]>w["after"]["net"]):
                w["after"]=shot
