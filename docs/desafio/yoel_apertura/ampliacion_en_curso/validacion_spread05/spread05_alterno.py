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
        self.use_fills=self.get_parameter("mode")=="fill"
        windows={"original":((2025,1,1),(2026,10,25)), "recent":((2026,10,26),(2026,12,18)), "replica":((2023,1,1),(2024,12,31))}
        windows["extra"]=((2022,1,1),(2022,12,31))
        self.early_minutes={"m2":(2,),"m5":(5,),"m2m5":(2,5)}[self.get_parameter("checks")]
        windows["new"]=((2020,1,1),(2026,12,18))
        first=self.get_parameter("first")
        last=self.get_parameter("last")
        column=int(self.get_parameter("column"));self.arm="todos"
        prefix=self.get_parameter("rank_project")
        self.picks={};self.pickids={}
        ranges=self.get_parameter("segments").split(",")
        for segment in ranges:
            rows=json.loads(self.object_store.read(prefix+"/"+segment+".json"))
            for day,rec in rows.items():
                if first<=day<=last:
                    assert day not in self.picks
                    self.picks[day],self.pickids[day]=rec[column][:2]
        required=int(self.get_parameter("days"))
        assert len(self.picks)==required
        assert self.picks
        self.TICKERS=sorted(set(self.picks.values())-{""})
        start=(int(first[:4]),int(first[4:6]),int(first[6:]))
        end=(int(last[:4]),int(last[4:6]),int(last[6:]))
        self.set_runtime_statistic("Ranked sessions",str(len(self.picks)))
        self.set_start_date(*start)
        self.set_end_date(*end)
        self.regime_number={}
        self.last_attempt={}
        self.retry_signals=0
        self.recovered=[]
        self.thin=0
        self.max_spread_ask = float(self.get_parameter("max_spread_ask"))
        assert 0 < self.max_spread_ask < 1
        self.spread_skips = 0
        self.alt_min = float(self.get_parameter("min_alt_delta"))
        self.alt_max = float(self.get_parameter("max_alt_delta"))
        assert 0 < self.alt_min < self.alt_max < 1
        self.substitutions = 0
        self.no_depth=0
        self.allocation=float(self.get_parameter("allocation"))
        assert self.use_fills and self.allocation in (.10,.20,1.)
        self.liquidity_used={}
        self.partial_exits=self.sell_orders=self.capped=self.depth_skips=0
        self.spent_fractions=[]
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
        self.counts={"Physical settlements":0,"Residual expirations":0}
        self.signals = self.entries = self.closed = 0
        self.target_exits = self.time_exits = self.failure_exits = 0
        self.quality_skips = 0
        self.no_expiry_skips = self.quote_skips = 0
        self.entry_rejects = self.close_rejects = 0
        self.economics_skips = 0
        self.entry_deltas = []
        self.entry_dtes = []
        self.period_signals = {20: 0, 40: 0, 100: 0, 200: 0}

        self.calendar=self.add_equity("SPY",Resolution.MINUTE,data_normalization_mode=DataNormalizationMode.RAW).symbol
        self.id_skips=0
        self.members={};subscriptions={}
        for membership_key in self.get_parameter("membership").split(","):
            membership=json.loads(self.object_store.read(membership_key))
            ids={i:s for s,i in membership["sids"].items()}
            active={}
            for day,(adds,drops) in sorted(membership["changes"].items()):
                if day>last:break
                for i,n in drops:active.pop(i,None)
                for i,n in adds:active[i]=n
                if day>=first:
                    assert day not in self.members
                    self.members[day]={ids[i]:n for i,n in active.items()}
                    subscriptions.update(self.members[day])
        assert set(self.picks)==set(self.members)
        for sid,ticker in sorted(subscriptions.items()):
            underlying=Symbol(SecurityIdentifier.parse(sid),ticker)
            security = self.add_security(underlying, Resolution.MINUTE)
            security.set_data_normalization_mode(DataNormalizationMode.RAW)
            security.set_fee_model(InteractiveBrokersFeeModel())
            symbol = security.symbol
            self.hourly[symbol] = deque(maxlen=220)
            self.daily[symbol] = deque(maxlen=50)
            self.regimes[symbol] = 0
            self.regime_number[symbol]=0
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
            self.regime_number[symbol]+=1
            self.regimes[symbol] = direction
            self.used_levels[symbol].clear()
        ticker = symbol.value
        day=self.time.strftime("%Y%m%d")
        if self.members.get(day,{}).get(str(symbol.id))!=ticker:
            return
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
        regime=self.regime_number[symbol]
        key=(symbol,regime,period)
        prior=self.last_attempt.get(key)
        if prior is not None:
            assert self.time>prior["created"]
            self.retry_signals+=1
        self.last_attempt[key]={"created":self.time, "status":"NO_FILL"}
        if not self.use_fills:self.used_levels[symbol].add(period)
        self.signals += 1
        self.period_signals[period] += 1
        self.pending_signals[ticker] = {
            "underlying": symbol,
            "regime_key":key,
            "previous_attempt":prior,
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
        self._settled()
        for split in data.splits.values():
            symbol = split.symbol
            if symbol in self.hourly and split.split_factor != 1:
                self.hourly[symbol].clear()
                self.daily[symbol].clear()
                self.used_levels[symbol].clear()
                self.regime_number[symbol]+=1
                self.regimes[symbol] = 0
        if self.is_warming_up:
            return
        self._subscribe_contracts()
        self._enter_ready_contracts(data)
        self._manage_positions()

    def _subscribe_contracts(self):
        for ticker, signal in list(self.pending_signals.items()):
            underlying = signal["underlying"]
            spot = float(self.securities[underlying].price)
            if spot <= 0 or not self.is_market_open(underlying):
                continue
            day=self.time.strftime("%Y%m%d")
            selected=self.picks[day]
            if selected==ticker and str(underlying.id)!=self.pickids[day]:
                self.id_skips+=1;self.pending_signals.pop(ticker);continue
            if self.arm!="todos" and (not selected or (self.arm=="elegido")!=(selected==ticker)):
                self.pending_signals.pop(ticker)
                continue
            right = OptionRight.CALL if signal["direction"] > 0 else OptionRight.PUT
            contracts = self.option_chain_provider.get_option_contract_list(underlying, self.time)
            directional = [item for item in contracts if item.id.option_right == right]
            expiry = select_expiry([item.id.date.date() for item in directional], self.time.date(), self.target_dte)
            if expiry is None:
                self.last_attempt[signal["regime_key"]]["status"]="NO_0DTE"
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

    def _alternative(self, original, candidates, budget):
        eligible = []
        for candidate in candidates:
            contract = candidate["symbol"]
            delta = candidate["delta"]
            if contract == original or delta is None:
                continue
            if not self.alt_min <= abs(delta) <= self.alt_max:
                continue
            if not 0 < candidate["bid"] <= candidate["ask"]:
                continue
            bar, depth = self._depth(contract)
            if depth <= 0:
                continue
            bid, ask = float(bar.bid.close), float(bar.ask.close)
            width = (ask - bid) / ask
            if ask - bid > self.max_spread_ask * ask + 1e-10:
                continue
            if self.economics_gate and not friction_within_target(candidate["ask"], self.take_profit):
                continue
            qty, wanted = self._size_for_budget(contract, max(ask, candidate["ask"]), depth, budget)
            if qty < 1:
                continue
            assert contract.underlying == original.underlying
            assert contract.id.option_right == original.id.option_right
            assert contract.id.date == original.id.date
            key = (abs(abs(delta) - self.target_delta), width, -depth, float(contract.id.strike_price))
            eligible.append((key, candidate, bar, depth, qty, wanted))
        return min(eligible, key=lambda row: row[0])[1:] if eligible else None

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
            cash=float(self.portfolio.cash)
            available=min(cash,float(self.portfolio.total_portfolio_value))
            budget=self.allocation*available
            quote,depth=self._depth(contract)
            quantity,wanted=self._size_for_budget(contract,max(ask,float(quote.ask.close)) if depth>0 else ask,depth,budget)
            if quantity==0 and depth<=0:self.depth_skips+=1
            if quantity < 1:
                self.quote_skips += 1
                self._remove_candidates(context["contracts"])
                self.pending_contracts.pop(ticker, None)
                continue
            assert quote is not None and depth >= quantity > 0
            best_bid, best_ask = float(quote.bid.close), float(quote.ask.close)
            original = contract
            original_bid, original_ask = best_bid, best_ask
            if best_ask - best_bid > self.max_spread_ask * best_ask + 1e-10:
                replacement = self._alternative(original, candidates, budget)
                if replacement is None:
                    self.spread_skips += 1
                    self.last_attempt[context["regime_key"]]["status"] = "WIDE_SPREAD"
                    self._remove_candidates(context["contracts"])
                    self.pending_contracts.pop(ticker, None)
                    continue
                selected, quote, depth, quantity, wanted = replacement
                contract = selected["symbol"]
                best_bid, best_ask = float(quote.bid.close), float(quote.ask.close)
            assert best_ask - best_bid <= self.max_spread_ask * best_ask + 1e-10
            entry_dte = (contract.id.date.date() - self.time.date()).days
            tag = (
                f"ENTRY|{ticker}|D{self.target_delta:.2f}|DTE{entry_dte}|MA{context['period']}"
                f"|RV{context['relative_volume']:.2f}|CL{context['close_location']:.2f}"
            )
            day=self.time.strftime("%Y%m%d")
            pick=self.picks[day]
            assert self.arm=="todos" or (pick and (self.arm=="elegido")==(pick==ticker))
            assert self.members[day].get(str(context["underlying"].id))==ticker
            tag+="|RANK="+(pick or "NONE")+"|SIGNAL="+context["created"].isoformat()
            tag += f"|DEPTH={int(quote.last_bid_size)},{int(quote.last_ask_size)},{int(depth)}"
            tag += f"|BBO={best_bid:.8f},{best_ask:.8f}"
            if contract != original:
                tag += f"|ORIG={original.value}|REF={original_bid:.8f},{original_ask:.8f}"
                tag += f"|ALT={abs(float(selected['delta'])):.8f}"
            ticket = self.market_order(contract, quantity, tag=tag)
            if ticket.status != OrderStatus.FILLED:
                if ticket.quantity_filled!=0 or ticket.status not in (OrderStatus.INVALID,OrderStatus.CANCELED):
                    raise RuntimeError("Ambiguous entry order")
                self.entry_rejects += 1
                if ticket.status not in (OrderStatus.CANCELED, OrderStatus.INVALID):
                    ticket.cancel("ENTRY_NOT_FILLED")
                self._remove_candidates(context["contracts"])
                self.pending_contracts.pop(ticker, None)
                continue
            if int(ticket.quantity_filled)!=quantity:raise RuntimeError("Unconfirmed entry")
            if contract != original:
                self.substitutions += 1
            self._consume(contract,ticket,quote)
            spent=cash-float(self.portfolio.cash)
            if spent>budget+.02 or float(self.portfolio.cash)<-.02:raise RuntimeError("Allocated cash exceeded")
            self.spent_fractions.append(spent/available)
            if wanted>depth:self.capped+=1
            if self.use_fills and self.regime_number[context["underlying"]]==context["regime_key"][1]:
                self.used_levels[context["underlying"]].add(context["period"])
            if context["previous_attempt"] is not None:
                prior=context["previous_attempt"]
                assert prior["status"]!="FILLED"
                self.recovered.append(str(ticket.order_id))
                self.log("NEWBOUNCE|"+json.dumps(dict(order_id=ticket.order_id,ticker=ticker,period=context["period"],prior=prior["created"].isoformat(),prior_reason=prior["status"],signal=context["created"].isoformat(),fill=self.time.isoformat())))
            self.last_attempt[context["regime_key"]]["status"]="FILLED"
            q=data.quote_bars.get(contract)
            if q is None or q.is_fill_forward or q.end_time!=self.time or q.last_ask_size<=0:
                self.no_depth+=1
            elif quantity>q.last_ask_size:self.thin+=1
            self._remove_candidates(context["contracts"], keep=contract)
            self.positions[ticker] = {
                **context,
                "contract": contract,
                "quantity": int(ticket.quantity_filled),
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
            if contract != keep and contract in self.securities:
                self.remove_security(contract)

    def _manage_positions(self):
        for ticker, position in list(self.positions.items()):
            if position["closing"]:
                self._close(ticker,position["reason"])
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
            if pnl >= self.take_profit and self._depth(position["contract"])[1]>0:
                self._close(ticker, "TARGET")
            elif minutes_held in self.early_minutes and self._early_exit(ticker,position,int(minutes_held),directional_underlying_return):
                self._close(ticker,"FAILURE_EXIT")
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

    def _early_exit(self,ticker,position,minute,directional_return):
        quote,_=self._depth(position["contract"])
        move=float(quote.bid.close)/position["entry_price"]-1 if quote is not None else None
        triggered=move is not None and move<=-0.25 and directional_return<0
        self.log("CHECK|"+json.dumps([position["contract"].value,self.utc_time.isoformat(),minute,move,directional_return,triggered],separators=(",",":")))
        return triggered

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

    def _depth(self, symbol):
        bar = self.current_slice.quote_bars.get(symbol)
        if (bar is None or bar.end_time != self.time or bar.is_fill_forward
            or bar.bid is None or bar.ask is None or not 0 < float(bar.bid.close) <= float(bar.ask.close)):
            return None, 0
        depth = min(int(bar.last_bid_size), int(bar.last_ask_size))
        previous_time, used = self.liquidity_used.get(symbol, (None, 0))
        return bar, max(0, depth - (used if previous_time == self.time else 0))

    def _consume(self, symbol, ticket, bar):
        _, available = self._depth(symbol)
        qty = abs(int(ticket.quantity_filled))
        if qty <= 0 or qty > available:
            raise RuntimeError("Simulated quantity exceeds quote")
        previous, used = self.liquidity_used.get(symbol, (None, 0))
        self.liquidity_used[symbol] = (self.time, qty + (used if previous == self.time else 0))
        self.log("BOOK|"+json.dumps([ticket.order_id, symbol.value, self.utc_time.isoformat(),
            int(ticket.quantity_filled), float(ticket.average_fill_price), float(bar.bid.close),
            float(bar.ask.close), int(bar.last_bid_size), int(bar.last_ask_size),available],separators=(",",":")))

    def _size_for_budget(self, contract, ask, depth, budget):
        sec=self.securities[contract]
        mult=float(sec.symbol_properties.contract_multiplier)
        estimate=MarketOrder(contract,1,self.utc_time)
        slip=float(sec.slippage_model.get_slippage_approximation(sec,estimate))
        price=(ask+slip)*mult
        wanted=int(budget/price) if price>0 else 0
        qty=min(wanted,depth)
        while qty>0:
            order=MarketOrder(contract,qty,self.utc_time)
            fee=float(sec.fee_model.get_order_fee(OrderFeeParameters(sec,order)).value.amount)
            if price*qty+fee<=budget:break
            qty-=1
        return qty,wanted

    def _settled(self):
        for ticker,p in list(self.positions.items()):
            if self.time.date() <= p["entry_date"]:
                continue
            if self.portfolio[p["contract"]].quantity:
                continue
            equity_qty=int(self.portfolio[p["underlying"]].quantity)
            if equity_qty:
                if not self.is_market_open(p["underlying"]):
                    continue
                ticket=self.market_order(p["underlying"],-equity_qty,tag="SETTLEMENT|"+ticker)
                if int(ticket.quantity_filled)!=-equity_qty:
                    raise RuntimeError("Unresolved physical settlement "+ticker)
                self.counts["Physical settlements"]+=1
            self.counts["Residual expirations"]+=1
            self.log("EXPIRY|"+str((ticker,p["contract"].value,p["quantity"],equity_qty)))
            self.positions.pop(ticker)
            self.closed+=1

    def _close(self,ticker,reason):
        p=self.positions.get(ticker)
        if p is None:return
        symbol=p["contract"]
        if p["entry_date"]!=self.time.date() or not self.is_market_open(p["underlying"]):return
        if not p["closing"]:
            p["closing"]=True
            p["reason"]=reason
        bar,capacity=self._depth(symbol)
        if capacity<=0:return
        qty=min(p["quantity"],capacity)
        sell=self.market_order(symbol,-qty,tag=p["reason"]+"|"+ticker)
        if sell.status!=OrderStatus.FILLED or int(sell.quantity_filled)!=-qty:raise RuntimeError("Unconfirmed sell")
        self._consume(symbol,sell,bar)
        p["quantity"]-=qty
        self.sell_orders+=1
        if p["quantity"]:
            if not p.get("had_partial",False):
                self.partial_exits+=1
                p["had_partial"]=True
            return
        self.positions.pop(ticker)
        self.remove_security(symbol)
        self.closed+=1
        if p["reason"]=="TARGET":self.target_exits+=1
        elif p["reason"]=="FAILURE_EXIT":self.failure_exits+=1
        else:self.time_exits+=1



    def _close_all(self):
        self.pending_signals.clear()
        for context in self.pending_contracts.values():
            self._remove_candidates(context["contracts"])
        self.pending_contracts.clear()
        for ticker in list(self.positions):
            self._close(ticker, "TIME_EXIT")

    def on_end_of_algorithm(self):
        self.set_runtime_statistic("Spread skips", str(self.spread_skips))
        self.set_runtime_statistic("Substitutions", str(self.substitutions))
        self.set_runtime_statistic("SID skips", str(self.id_skips))
        self._settled()
        for k,v in self.counts.items():self.set_runtime_statistic(k,str(v))
        if self.positions or self.entries!=self.closed:raise RuntimeError("Unresolved positions")
        for label,value in [("Capped entries",self.capped),("Zero depth skips",self.depth_skips),
            ("Exits in blocks",self.partial_exits),("Sell orders",self.sell_orders),("Mean spent pct",100*sum(self.spent_fractions)/max(1,len(self.spent_fractions))),
            ("Max spent pct",100*max(self.spent_fractions,default=0))]:
            self.set_runtime_statistic(label,str(round(value,5)))
        self.set_runtime_statistic("Recovered order IDs",",".join(self.recovered) or "none")
        self.set_runtime_statistic("Repeated qualifying signals",str(self.retry_signals))
        self.set_runtime_statistic("Entry exceeds displayed ask size",str(self.thin))
        self.set_runtime_statistic("Fresh entry depth unavailable",str(self.no_depth))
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
