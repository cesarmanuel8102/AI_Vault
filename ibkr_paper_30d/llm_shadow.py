"""Paired deterministic-vs-LLM shadow decision registry and scoring.

Implements the measurement core of the pre-registered shadow protocol in
``docs/desafio/Protocolo_Validacion_Paper.md`` section 9 (from
``Evaluacion_LLM_Fase1.md`` section 6):

* Two arms decide on the same eligible cycles: the deterministic family and
  the LLM in shadow.  The LLM arm may say ``NO_TRADE`` -- in shadow that is
  judgement, not disobedience, and it is scored as exactly 0.
* Shadow results live in their own accounting category
  (:data:`SHADOW_CATEGORY`) and **never** contribute to real PnL, family
  quarantine or the statistics injected into the deterministic arm.  This
  module has no broker, order or ledger imports and cannot place orders;
  ``real_pnl_contribution`` is structurally ``0.0`` on every score.
* Scoring is executable: entry/exit at the bid/ask side the decision would
  have crossed, with parameterized commissions (minimum and/or proportional)
  reported at x1 and x2.  A trade whose executable prices are not supplied
  is *indeterminate* -- never fabricated -- and its rate is reported.
* Stage A (viability) and stage B (economy sample size) gates are pure
  functions over recorded decisions/scores.  Stage B here checks only the
  pre-registered minimum of closed trades per arm; the economic
  ``P(net expectancy > 0) >= 0.90`` bootstrap judgement is a separate,
  later computation and is deliberately not approximated here.

Fail-closed rules: corrupt values (non-finite numbers, crossed quotes,
naive timestamps, inconsistent ``NO_TRADE``/timeout states, mismatched
instruments, time travel) raise :class:`ShadowDataError`.  Duplicate
decision/score ids are idempotent when the payload is identical and are
rejected when the same id carries a different payload, so a retry can
never silently rewrite history.

The registry is in-memory only.  Persistence, price collection, token
accounting against a budget and any wiring into the live loop belong to
the caller; nothing here touches capital.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Iterable, Mapping, Optional, Sequence

__all__ = [
    "SHADOW_CATEGORY",
    "STAGE_A_MAX_TIMEOUT_RATE",
    "STAGE_A_MIN_CYCLES",
    "STAGE_A_MIN_SURVIVAL_RATE",
    "STAGE_B_MIN_CLOSED_PER_ARM",
    "Arm",
    "ArmSummary",
    "CostModel",
    "DuplicateDecisionError",
    "ExecutableQuote",
    "PairedSummary",
    "RegisterOutcome",
    "ScoreStatus",
    "ScoredDecision",
    "ShadowDataError",
    "ShadowDecision",
    "ShadowRegistry",
    "Side",
    "StageAResult",
    "StageBResult",
    "evaluate_stage_a",
    "evaluate_stage_b",
    "score_decision",
    "summarize_arm",
    "summarize_paired",
]

#: Accounting category for every score produced here.  It is separate from
#: real fills by construction; consumers must exclude it from real PnL.
SHADOW_CATEGORY = "SHADOW_LLM"

#: Pre-registered stage A thresholds (Evaluacion_LLM_Fase1 section 6).
STAGE_A_MIN_CYCLES = 100
STAGE_A_MIN_SURVIVAL_RATE = 0.90
STAGE_A_MAX_TIMEOUT_RATE = 0.05

#: Pre-registered stage B minimum closed trades per arm.
STAGE_B_MIN_CLOSED_PER_ARM = 60


class ShadowDataError(ValueError):
    """Raised when shadow data is corrupt or inconsistent (fail-closed)."""


class DuplicateDecisionError(ShadowDataError):
    """Raised when an id is re-registered with a different payload."""


class Arm(str, Enum):
    DETERMINISTIC = "DETERMINISTIC"
    LLM_SHADOW = "LLM_SHADOW"


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NO_TRADE = "NO_TRADE"


class ScoreStatus(str, Enum):
    CLOSED = "CLOSED"
    NO_TRADE = "NO_TRADE"
    INDETERMINATE = "INDETERMINATE"


# ---------------------------------------------------------------------------
# Validation helpers (fail-closed; bools are not numbers here)
# ---------------------------------------------------------------------------

def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ShadowDataError(f"{name} must be a non-empty string")
    return value


def _require_finite(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ShadowDataError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ShadowDataError(f"{name} must be a finite number")
    return number


def _require_non_negative_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ShadowDataError(f"{name} must be a non-negative integer")
    return value


def _require_aware(value: object, name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ShadowDataError(f"{name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ShadowDataError(f"{name} must be timezone-aware")
    return value


def _coerce_enum(value: object, enum_type: type[Enum], name: str) -> Enum:
    if isinstance(value, enum_type):
        return value
    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass
    raise ShadowDataError(f"{name} must be one of {[item.value for item in enum_type]}")


# ---------------------------------------------------------------------------
# Core records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ShadowDecision:
    """One arm's decision in one eligible cycle.  Never an order.

    ``accepted`` means the decision survived host validation; ``repairs``
    counts repair rounds it needed.  A timed-out decision cannot also be
    accepted.  ``NO_TRADE`` must carry ``size == 0`` and may omit the
    instrument/reference price; a trade must carry both.
    """

    decision_id: str
    cycle_id: str
    arm: Arm
    sleeve: str
    side: Side
    size: float
    timestamp: datetime
    latency_seconds: float
    instrument: Optional[str] = None
    reference_price: Optional[float] = None
    tokens_input: int = 0
    tokens_output: int = 0
    accepted: bool = True
    timed_out: bool = False
    repairs: int = 0
    method_family: Optional[str] = None

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "decision_id")
        _require_text(self.cycle_id, "cycle_id")
        _require_text(self.sleeve, "sleeve")
        arm = _coerce_enum(self.arm, Arm, "arm")
        side = _coerce_enum(self.side, Side, "side")
        object.__setattr__(self, "arm", arm)
        object.__setattr__(self, "side", side)

        size = _require_finite(self.size, "size")
        if size < 0:
            raise ShadowDataError("size must be >= 0")
        object.__setattr__(self, "size", size)

        _require_aware(self.timestamp, "timestamp")
        latency = _require_finite(self.latency_seconds, "latency_seconds")
        if latency < 0:
            raise ShadowDataError("latency_seconds must be >= 0")
        object.__setattr__(self, "latency_seconds", latency)

        if self.instrument is not None:
            _require_text(self.instrument, "instrument")
        if self.reference_price is not None:
            reference = _require_finite(self.reference_price, "reference_price")
            if reference <= 0:
                raise ShadowDataError("reference_price must be > 0")
            object.__setattr__(self, "reference_price", reference)
        if self.method_family is not None:
            _require_text(self.method_family, "method_family")

        _require_non_negative_int(self.tokens_input, "tokens_input")
        _require_non_negative_int(self.tokens_output, "tokens_output")
        _require_non_negative_int(self.repairs, "repairs")
        if not isinstance(self.accepted, bool) or not isinstance(self.timed_out, bool):
            raise ShadowDataError("accepted and timed_out must be bool")
        if self.timed_out and self.accepted:
            raise ShadowDataError("a timed-out decision cannot be accepted")

        if side is Side.NO_TRADE:
            if size != 0:
                raise ShadowDataError("NO_TRADE must have size == 0")
        else:
            if size <= 0:
                raise ShadowDataError("a trade decision must have size > 0")
            if self.instrument is None:
                raise ShadowDataError("a trade decision must name an instrument")
            if self.reference_price is None:
                raise ShadowDataError("a trade decision must carry a reference_price")

    @property
    def tokens_total(self) -> int:
        return self.tokens_input + self.tokens_output

    @property
    def survived(self) -> bool:
        """Stage A survival: accepted with at most one repair, no timeout."""
        return self.accepted and not self.timed_out and self.repairs <= 1

    def to_dict(self) -> dict:
        return {
            "decision_id": self.decision_id,
            "cycle_id": self.cycle_id,
            "arm": self.arm.value,
            "sleeve": self.sleeve,
            "side": self.side.value,
            "size": self.size,
            "timestamp": self.timestamp.isoformat(),
            "latency_seconds": self.latency_seconds,
            "instrument": self.instrument,
            "reference_price": self.reference_price,
            "tokens_input": self.tokens_input,
            "tokens_output": self.tokens_output,
            "accepted": self.accepted,
            "timed_out": self.timed_out,
            "repairs": self.repairs,
            "method_family": self.method_family,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "ShadowDecision":
        if not isinstance(payload, Mapping):
            raise ShadowDataError("decision payload must be a mapping")
        expected = {
            "decision_id", "cycle_id", "arm", "sleeve", "side", "size",
            "timestamp", "latency_seconds", "instrument", "reference_price",
            "tokens_input", "tokens_output", "accepted", "timed_out",
            "repairs", "method_family",
        }
        unknown = set(payload) - expected
        if unknown:
            raise ShadowDataError(f"unknown decision fields: {sorted(unknown)}")
        missing = {
            "decision_id", "cycle_id", "arm", "sleeve", "side", "size",
            "timestamp", "latency_seconds",
        } - set(payload)
        if missing:
            raise ShadowDataError(f"missing decision fields: {sorted(missing)}")
        raw_timestamp = payload["timestamp"]
        if isinstance(raw_timestamp, str):
            try:
                timestamp = datetime.fromisoformat(raw_timestamp)
            except ValueError as exc:
                raise ShadowDataError("timestamp is not valid ISO-8601") from exc
        else:
            timestamp = raw_timestamp  # validated by the constructor
        return cls(
            decision_id=payload["decision_id"],  # type: ignore[arg-type]
            cycle_id=payload["cycle_id"],  # type: ignore[arg-type]
            arm=payload["arm"],  # type: ignore[arg-type]
            sleeve=payload["sleeve"],  # type: ignore[arg-type]
            side=payload["side"],  # type: ignore[arg-type]
            size=payload["size"],  # type: ignore[arg-type]
            timestamp=timestamp,  # type: ignore[arg-type]
            latency_seconds=payload["latency_seconds"],  # type: ignore[arg-type]
            instrument=payload.get("instrument"),  # type: ignore[arg-type]
            reference_price=payload.get("reference_price"),  # type: ignore[arg-type]
            tokens_input=payload.get("tokens_input", 0),  # type: ignore[arg-type]
            tokens_output=payload.get("tokens_output", 0),  # type: ignore[arg-type]
            accepted=payload.get("accepted", True),  # type: ignore[arg-type]
            timed_out=payload.get("timed_out", False),  # type: ignore[arg-type]
            repairs=payload.get("repairs", 0),  # type: ignore[arg-type]
            method_family=payload.get("method_family"),  # type: ignore[arg-type]
        )


@dataclass(frozen=True)
class ExecutableQuote:
    """Executable bid/ask for one instrument at one instant.

    A crossed or non-positive quote is corrupt data, not a wide market:
    it raises instead of being scored.
    """

    instrument: str
    bid: float
    ask: float
    timestamp: datetime

    def __post_init__(self) -> None:
        _require_text(self.instrument, "instrument")
        bid = _require_finite(self.bid, "bid")
        ask = _require_finite(self.ask, "ask")
        if bid <= 0 or ask <= 0:
            raise ShadowDataError("bid and ask must be > 0")
        if bid > ask:
            raise ShadowDataError("crossed quote: bid > ask")
        object.__setattr__(self, "bid", bid)
        object.__setattr__(self, "ask", ask)
        _require_aware(self.timestamp, "timestamp")


@dataclass(frozen=True)
class CostModel:
    """Parameterized commission: ``max(minimum, rate * notional)`` per side.

    The x2 series doubles the whole commission (minimum and proportional
    alike), matching the doubled-costs convention of the 85/15 evidence.
    """

    min_commission: float = 1.0
    proportional_rate: float = 0.0

    def __post_init__(self) -> None:
        minimum = _require_finite(self.min_commission, "min_commission")
        rate = _require_finite(self.proportional_rate, "proportional_rate")
        if minimum < 0:
            raise ShadowDataError("min_commission must be >= 0")
        if rate < 0 or rate >= 1:
            raise ShadowDataError("proportional_rate must be in [0, 1)")
        object.__setattr__(self, "min_commission", minimum)
        object.__setattr__(self, "proportional_rate", rate)

    def commission(self, notional: float, multiplier: float = 1.0) -> float:
        amount = _require_finite(notional, "notional")
        factor = _require_finite(multiplier, "multiplier")
        if amount < 0:
            raise ShadowDataError("notional must be >= 0")
        if factor <= 0:
            raise ShadowDataError("multiplier must be > 0")
        return factor * max(self.min_commission, self.proportional_rate * amount)


@dataclass(frozen=True)
class ScoredDecision:
    """Outcome of scoring one decision.  Category is always shadow."""

    decision_id: str
    cycle_id: str
    arm: Arm
    status: ScoreStatus
    gross_pnl: Optional[float] = None
    costs_x1: Optional[float] = None
    costs_x2: Optional[float] = None
    net_x1: Optional[float] = None
    net_x2: Optional[float] = None
    entry_price: Optional[float] = None
    exit_price: Optional[float] = None
    opportunity_net: Optional[float] = None
    regret: Optional[float] = None
    indeterminate_reason: Optional[str] = None
    category: str = field(default=SHADOW_CATEGORY)

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "decision_id")
        _require_text(self.cycle_id, "cycle_id")
        object.__setattr__(self, "arm", _coerce_enum(self.arm, Arm, "arm"))
        object.__setattr__(self, "status", _coerce_enum(self.status, ScoreStatus, "status"))
        if self.category != SHADOW_CATEGORY:
            raise ShadowDataError(f"category must be {SHADOW_CATEGORY!r}")
        for name in (
            "gross_pnl", "costs_x1", "costs_x2", "net_x1", "net_x2",
            "entry_price", "exit_price", "opportunity_net", "regret",
        ):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_finite(value, name))
        if self.regret is not None and self.regret < 0:
            raise ShadowDataError("regret must be >= 0")
        if self.status is ScoreStatus.INDETERMINATE:
            if self.net_x1 is not None or self.net_x2 is not None:
                raise ShadowDataError("indeterminate score cannot carry a net result")
            if not self.indeterminate_reason:
                raise ShadowDataError("indeterminate score must state a reason")
        else:
            if self.net_x1 is None or self.net_x2 is None:
                raise ShadowDataError("scored decision must carry net_x1 and net_x2")
            if self.indeterminate_reason is not None:
                raise ShadowDataError("scored decision cannot carry an indeterminate reason")

    @property
    def real_pnl_contribution(self) -> float:
        """Shadow never sums into real PnL, by construction."""
        return 0.0


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def score_decision(
    decision: ShadowDecision,
    entry_quote: Optional[ExecutableQuote] = None,
    exit_quote: Optional[ExecutableQuote] = None,
    cost_model: Optional[CostModel] = None,
    *,
    opportunity_net: Optional[float] = None,
) -> ScoredDecision:
    """Score one decision at executable prices, costs x1 and x2.

    ``BUY`` enters at the ask and exits at the bid; ``SELL`` (short/open
    sell) enters at the bid and exits at the ask.  Commissions apply to
    both legs.  ``NO_TRADE`` scores exactly 0 with no costs.

    Missing entry/exit quotes for a trade, and decisions that were not
    accepted (rejected or timed out), yield an ``INDETERMINATE`` score:
    the observation is counted, never invented.  Corrupt combinations
    (wrong instrument, exit before entry, entry quote before the decision
    instant) raise :class:`ShadowDataError`.

    ``opportunity_net`` is the optional signed net of the reference
    alternative (e.g. the paired arm or the best rejected candidate);
    ``regret = max(0, opportunity_net - net_x1)``.  Regret is a gap
    measure, never a real loss.
    """
    if not isinstance(decision, ShadowDecision):
        raise ShadowDataError("decision must be a ShadowDecision")
    model = cost_model if cost_model is not None else CostModel()
    if not isinstance(model, CostModel):
        raise ShadowDataError("cost_model must be a CostModel")
    reference = None
    if opportunity_net is not None:
        reference = _require_finite(opportunity_net, "opportunity_net")

    def indeterminate(reason: str) -> ScoredDecision:
        return ScoredDecision(
            decision_id=decision.decision_id,
            cycle_id=decision.cycle_id,
            arm=decision.arm,
            status=ScoreStatus.INDETERMINATE,
            opportunity_net=reference,
            indeterminate_reason=reason,
        )

    if decision.timed_out:
        return indeterminate("decision timed out; no executable decision to score")
    if not decision.accepted:
        return indeterminate("decision was not accepted by validation")

    if decision.side is Side.NO_TRADE:
        regret = None if reference is None else max(0.0, reference - 0.0)
        return ScoredDecision(
            decision_id=decision.decision_id,
            cycle_id=decision.cycle_id,
            arm=decision.arm,
            status=ScoreStatus.NO_TRADE,
            gross_pnl=0.0,
            costs_x1=0.0,
            costs_x2=0.0,
            net_x1=0.0,
            net_x2=0.0,
            opportunity_net=reference,
            regret=regret,
        )

    if entry_quote is None or exit_quote is None:
        return indeterminate("executable entry/exit quote not supplied")
    for quote, name in ((entry_quote, "entry_quote"), (exit_quote, "exit_quote")):
        if not isinstance(quote, ExecutableQuote):
            raise ShadowDataError(f"{name} must be an ExecutableQuote")
        if quote.instrument != decision.instrument:
            raise ShadowDataError(
                f"{name} instrument {quote.instrument!r} != decision instrument "
                f"{decision.instrument!r}"
            )
    if entry_quote.timestamp < decision.timestamp:
        raise ShadowDataError("entry quote predates the decision instant")
    if exit_quote.timestamp < entry_quote.timestamp:
        raise ShadowDataError("exit quote predates the entry quote")

    if decision.side is Side.BUY:
        entry_price, exit_price = entry_quote.ask, exit_quote.bid
        gross = (exit_price - entry_price) * decision.size
    else:  # SELL
        entry_price, exit_price = entry_quote.bid, exit_quote.ask
        gross = (entry_price - exit_price) * decision.size

    entry_notional = entry_price * decision.size
    exit_notional = exit_price * decision.size
    costs_x1 = model.commission(entry_notional, 1.0) + model.commission(exit_notional, 1.0)
    costs_x2 = model.commission(entry_notional, 2.0) + model.commission(exit_notional, 2.0)
    net_x1 = gross - costs_x1
    net_x2 = gross - costs_x2
    regret = None if reference is None else max(0.0, reference - net_x1)
    return ScoredDecision(
        decision_id=decision.decision_id,
        cycle_id=decision.cycle_id,
        arm=decision.arm,
        status=ScoreStatus.CLOSED,
        gross_pnl=gross,
        costs_x1=costs_x1,
        costs_x2=costs_x2,
        net_x1=net_x1,
        net_x2=net_x2,
        entry_price=entry_price,
        exit_price=exit_price,
        opportunity_net=reference,
        regret=regret,
    )


# ---------------------------------------------------------------------------
# Registry (idempotent duplicates, conflicting duplicates rejected)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RegisterOutcome:
    decision: ShadowDecision
    created: bool  # False when an identical duplicate was idempotently absorbed


class ShadowRegistry:
    """In-memory paired registry.  Holds decisions and their scores only.

    Re-registering the same ``decision_id`` with an identical payload is
    idempotent (``created=False``); the same id with any different field
    raises :class:`DuplicateDecisionError`.  Scores follow the same rule
    and must reference a registered decision with matching cycle/arm.
    Multiple decisions per (cycle, arm) are allowed: a deterministic
    family may legitimately propose several instruments in one cycle.
    """

    def __init__(self) -> None:
        self._decisions: dict[str, ShadowDecision] = {}
        self._scores: dict[str, ScoredDecision] = {}

    def register(self, decision: ShadowDecision) -> RegisterOutcome:
        if not isinstance(decision, ShadowDecision):
            raise ShadowDataError("decision must be a ShadowDecision")
        existing = self._decisions.get(decision.decision_id)
        if existing is not None:
            if existing == decision:
                return RegisterOutcome(decision=existing, created=False)
            raise DuplicateDecisionError(
                f"decision_id {decision.decision_id!r} already registered "
                "with a different payload"
            )
        self._decisions[decision.decision_id] = decision
        return RegisterOutcome(decision=decision, created=True)

    def record_score(self, score: ScoredDecision) -> RegisterOutcome:
        if not isinstance(score, ScoredDecision):
            raise ShadowDataError("score must be a ScoredDecision")
        decision = self._decisions.get(score.decision_id)
        if decision is None:
            raise ShadowDataError(
                f"score references unregistered decision {score.decision_id!r}"
            )
        if score.cycle_id != decision.cycle_id or score.arm is not decision.arm:
            raise ShadowDataError("score cycle/arm does not match its decision")
        existing = self._scores.get(score.decision_id)
        if existing is not None:
            if existing == score:
                return RegisterOutcome(decision=decision, created=False)
            raise DuplicateDecisionError(
                f"decision_id {score.decision_id!r} already scored "
                "with a different result"
            )
        self._scores[score.decision_id] = score
        return RegisterOutcome(decision=decision, created=True)

    @property
    def decisions(self) -> tuple[ShadowDecision, ...]:
        return tuple(self._decisions.values())

    @property
    def scores(self) -> tuple[ScoredDecision, ...]:
        return tuple(self._scores.values())

    def decision(self, decision_id: str) -> ShadowDecision:
        try:
            return self._decisions[decision_id]
        except KeyError:
            raise ShadowDataError(f"unknown decision_id {decision_id!r}") from None

    def score(self, decision_id: str) -> Optional[ScoredDecision]:
        return self._scores.get(decision_id)

    def __len__(self) -> int:
        return len(self._decisions)


# ---------------------------------------------------------------------------
# Aggregates
# ---------------------------------------------------------------------------

def _percentile(values: Sequence[float], fraction: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = fraction * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[int(rank)]
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


@dataclass(frozen=True)
class ArmSummary:
    arm: Arm
    n_decisions: int
    n_cycles: int
    n_accepted: int
    n_survived: int
    n_timed_out: int
    survival_rate: Optional[float]
    timeout_rate: Optional[float]
    n_closed: int
    n_no_trade: int
    n_indeterminate: int
    n_unscored: int
    indeterminate_rate: Optional[float]
    total_net_x1: float
    total_net_x2: float
    expectancy_per_closed_x1: Optional[float]
    expectancy_per_closed_x2: Optional[float]
    expectancy_per_scored_decision_x1: Optional[float]
    expectancy_per_scored_decision_x2: Optional[float]
    win_rate: Optional[float]
    total_tokens: int
    tokens_per_accepted_decision: Optional[float]
    latency_mean_seconds: Optional[float]
    latency_p50_seconds: Optional[float]
    latency_p95_seconds: Optional[float]
    latency_max_seconds: Optional[float]
    total_regret: Optional[float]
    category: str = SHADOW_CATEGORY

    @property
    def real_pnl_contribution(self) -> float:
        return 0.0


def _validate_decision_score_sets(
    decisions: Sequence[ShadowDecision], scores: Sequence[ScoredDecision]
) -> dict[str, ScoredDecision]:
    by_id: dict[str, ShadowDecision] = {}
    for decision in decisions:
        if not isinstance(decision, ShadowDecision):
            raise ShadowDataError("decisions must be ShadowDecision instances")
        previous = by_id.get(decision.decision_id)
        if previous is not None and previous != decision:
            raise DuplicateDecisionError(
                f"conflicting payloads for decision_id {decision.decision_id!r}"
            )
        by_id[decision.decision_id] = decision
    score_by_id: dict[str, ScoredDecision] = {}
    for score in scores:
        if not isinstance(score, ScoredDecision):
            raise ShadowDataError("scores must be ScoredDecision instances")
        decision = by_id.get(score.decision_id)
        if decision is None:
            raise ShadowDataError(
                f"score references unknown decision {score.decision_id!r}"
            )
        if score.cycle_id != decision.cycle_id or score.arm is not decision.arm:
            raise ShadowDataError("score cycle/arm does not match its decision")
        previous = score_by_id.get(score.decision_id)
        if previous is not None and previous != score:
            raise DuplicateDecisionError(
                f"conflicting scores for decision_id {score.decision_id!r}"
            )
        score_by_id[score.decision_id] = score
    return score_by_id


def summarize_arm(
    decisions: Iterable[ShadowDecision],
    scores: Iterable[ScoredDecision],
    arm: Arm,
) -> ArmSummary:
    """Aggregate one arm.  Expectancy is reported per closed trade and per
    scored decision (the latter counts ``NO_TRADE`` as the 0 it scored);
    indeterminate observations enter neither numerator nor denominator
    but their rate is reported.  Rates are ``None`` on an empty arm --
    never a fabricated 0 or 1.
    """
    arm = _coerce_enum(arm, Arm, "arm")  # type: ignore[assignment]
    all_decisions = list(decisions)
    all_scores = list(scores)
    score_by_id = _validate_decision_score_sets(all_decisions, all_scores)
    # Identical duplicates collapse; conflicting ones already raised.
    unique = {decision.decision_id: decision for decision in all_decisions}
    arm_decisions = [d for d in unique.values() if d.arm is arm]
    arm_scores = [
        score_by_id[d.decision_id] for d in arm_decisions if d.decision_id in score_by_id
    ]

    n = len(arm_decisions)
    n_accepted = sum(1 for d in arm_decisions if d.accepted)
    n_survived = sum(1 for d in arm_decisions if d.survived)
    n_timed_out = sum(1 for d in arm_decisions if d.timed_out)
    closed = [s for s in arm_scores if s.status is ScoreStatus.CLOSED]
    no_trade = [s for s in arm_scores if s.status is ScoreStatus.NO_TRADE]
    indeterminate = [s for s in arm_scores if s.status is ScoreStatus.INDETERMINATE]
    scored = closed + no_trade

    total_net_x1 = sum(s.net_x1 or 0.0 for s in scored)
    total_net_x2 = sum(s.net_x2 or 0.0 for s in scored)
    total_tokens = sum(d.tokens_total for d in arm_decisions)
    latencies = [d.latency_seconds for d in arm_decisions]
    regrets = [s.regret for s in arm_scores if s.regret is not None]

    return ArmSummary(
        arm=arm,
        n_decisions=n,
        n_cycles=len({d.cycle_id for d in arm_decisions}),
        n_accepted=n_accepted,
        n_survived=n_survived,
        n_timed_out=n_timed_out,
        survival_rate=(n_survived / n) if n else None,
        timeout_rate=(n_timed_out / n) if n else None,
        n_closed=len(closed),
        n_no_trade=len(no_trade),
        n_indeterminate=len(indeterminate),
        n_unscored=n - len(arm_scores),
        indeterminate_rate=(len(indeterminate) / len(arm_scores)) if arm_scores else None,
        total_net_x1=total_net_x1,
        total_net_x2=total_net_x2,
        expectancy_per_closed_x1=(
            sum(s.net_x1 or 0.0 for s in closed) / len(closed) if closed else None
        ),
        expectancy_per_closed_x2=(
            sum(s.net_x2 or 0.0 for s in closed) / len(closed) if closed else None
        ),
        expectancy_per_scored_decision_x1=(
            total_net_x1 / len(scored) if scored else None
        ),
        expectancy_per_scored_decision_x2=(
            total_net_x2 / len(scored) if scored else None
        ),
        win_rate=(
            sum(1 for s in closed if (s.net_x1 or 0.0) > 0) / len(closed)
            if closed else None
        ),
        total_tokens=total_tokens,
        tokens_per_accepted_decision=(
            total_tokens / n_accepted if n_accepted else None
        ),
        latency_mean_seconds=(sum(latencies) / len(latencies) if latencies else None),
        latency_p50_seconds=_percentile(latencies, 0.50),
        latency_p95_seconds=_percentile(latencies, 0.95),
        latency_max_seconds=(max(latencies) if latencies else None),
        total_regret=(sum(regrets) if regrets else None),
    )


@dataclass(frozen=True)
class PairedSummary:
    deterministic: ArmSummary
    llm_shadow: ArmSummary
    n_paired_cycles: int
    n_unpaired_cycles: int
    value_added_per_paired_cycle_x1: Optional[float]
    value_added_per_paired_cycle_x2: Optional[float]
    category: str = SHADOW_CATEGORY

    @property
    def real_pnl_contribution(self) -> float:
        return 0.0


def summarize_paired(
    decisions: Iterable[ShadowDecision],
    scores: Iterable[ScoredDecision],
) -> PairedSummary:
    """Both arms plus value added (LLM shadow minus deterministic) per
    cycle where *both* arms have at least one scored (closed or
    ``NO_TRADE``) decision.  Unbalanced arms are reported, not hidden:
    unpaired cycles never enter the value-added mean.
    """
    all_decisions = list(decisions)
    all_scores = list(scores)
    score_by_id = _validate_decision_score_sets(all_decisions, all_scores)
    unique = {decision.decision_id: decision for decision in all_decisions}

    per_cycle: dict[str, dict[Arm, list[ScoredDecision]]] = {}
    for decision in unique.values():
        score = score_by_id.get(decision.decision_id)
        if score is None or score.status is ScoreStatus.INDETERMINATE:
            continue
        per_cycle.setdefault(decision.cycle_id, {}).setdefault(decision.arm, []).append(score)

    paired = {
        cycle: arms for cycle, arms in per_cycle.items()
        if Arm.DETERMINISTIC in arms and Arm.LLM_SHADOW in arms
    }
    all_cycles = {d.cycle_id for d in unique.values()}

    def value_added(field_name: str) -> Optional[float]:
        if not paired:
            return None
        diffs = []
        for arms in paired.values():
            llm = sum(getattr(s, field_name) or 0.0 for s in arms[Arm.LLM_SHADOW])
            det = sum(getattr(s, field_name) or 0.0 for s in arms[Arm.DETERMINISTIC])
            diffs.append(llm - det)
        return sum(diffs) / len(diffs)

    return PairedSummary(
        deterministic=summarize_arm(all_decisions, all_scores, Arm.DETERMINISTIC),
        llm_shadow=summarize_arm(all_decisions, all_scores, Arm.LLM_SHADOW),
        n_paired_cycles=len(paired),
        n_unpaired_cycles=len(all_cycles) - len(paired),
        value_added_per_paired_cycle_x1=value_added("net_x1"),
        value_added_per_paired_cycle_x2=value_added("net_x2"),
    )


# ---------------------------------------------------------------------------
# Pre-registered stage gates (pure functions)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StageAResult:
    passed: bool
    n_cycles: int
    n_decisions: int
    survival_rate: Optional[float]
    timeout_rate: Optional[float]
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class StageBResult:
    passed: bool
    closed_deterministic: int
    closed_llm_shadow: int
    min_closed_per_arm: int
    reasons: tuple[str, ...]


def evaluate_stage_a(
    decisions: Iterable[ShadowDecision],
    *,
    min_cycles: int = STAGE_A_MIN_CYCLES,
    min_survival_rate: float = STAGE_A_MIN_SURVIVAL_RATE,
    max_timeout_rate: float = STAGE_A_MAX_TIMEOUT_RATE,
) -> StageAResult:
    """Stage A viability gate on the LLM shadow arm.

    Passes only with at least ``min_cycles`` distinct eligible cycles,
    survival (accepted with <=1 repair) >= ``min_survival_rate`` and
    timeouts <= ``max_timeout_rate``.  An empty or short block fails
    closed with the reasons listed; thresholds are parameters only so
    tests and future pre-registered versions can state them explicitly --
    changing them after a block starts restarts the block.
    """
    if isinstance(min_cycles, bool) or not isinstance(min_cycles, int) or min_cycles <= 0:
        raise ShadowDataError("min_cycles must be a positive integer")
    for value, name in (
        (min_survival_rate, "min_survival_rate"),
        (max_timeout_rate, "max_timeout_rate"),
    ):
        rate = _require_finite(value, name)
        if rate < 0 or rate > 1:
            raise ShadowDataError(f"{name} must be in [0, 1]")

    all_decisions = list(decisions)
    _validate_decision_score_sets(all_decisions, [])
    unique = {d.decision_id: d for d in all_decisions}
    llm = [d for d in unique.values() if d.arm is Arm.LLM_SHADOW]
    n_cycles = len({d.cycle_id for d in llm})
    survival = (sum(1 for d in llm if d.survived) / len(llm)) if llm else None
    timeouts = (sum(1 for d in llm if d.timed_out) / len(llm)) if llm else None

    reasons: list[str] = []
    if n_cycles < min_cycles:
        reasons.append(f"cycles {n_cycles} < required {min_cycles}")
    if survival is None:
        reasons.append("no LLM shadow decisions recorded")
    elif survival < min_survival_rate:
        reasons.append(f"survival {survival:.3f} < required {min_survival_rate:.3f}")
    if timeouts is not None and timeouts > max_timeout_rate:
        reasons.append(f"timeout rate {timeouts:.3f} > allowed {max_timeout_rate:.3f}")
    return StageAResult(
        passed=not reasons,
        n_cycles=n_cycles,
        n_decisions=len(llm),
        survival_rate=survival,
        timeout_rate=timeouts,
        reasons=tuple(reasons),
    )


def evaluate_stage_b(
    decisions: Iterable[ShadowDecision],
    scores: Iterable[ScoredDecision],
    *,
    min_closed_per_arm: int = STAGE_B_MIN_CLOSED_PER_ARM,
) -> StageBResult:
    """Stage B sample-size gate: >= ``min_closed_per_arm`` closed trades
    in *each* arm.  ``NO_TRADE`` and indeterminate observations do not
    count as closed.  This gate says nothing about profitability; the
    economic bootstrap judgement is separate and later.
    """
    if (
        isinstance(min_closed_per_arm, bool)
        or not isinstance(min_closed_per_arm, int)
        or min_closed_per_arm <= 0
    ):
        raise ShadowDataError("min_closed_per_arm must be a positive integer")
    all_decisions = list(decisions)
    all_scores = list(scores)
    deterministic = summarize_arm(all_decisions, all_scores, Arm.DETERMINISTIC)
    llm = summarize_arm(all_decisions, all_scores, Arm.LLM_SHADOW)
    reasons: list[str] = []
    if deterministic.n_closed < min_closed_per_arm:
        reasons.append(
            f"deterministic closed {deterministic.n_closed} < required {min_closed_per_arm}"
        )
    if llm.n_closed < min_closed_per_arm:
        reasons.append(
            f"llm_shadow closed {llm.n_closed} < required {min_closed_per_arm}"
        )
    return StageBResult(
        passed=not reasons,
        closed_deterministic=deterministic.n_closed,
        closed_llm_shadow=llm.n_closed,
        min_closed_per_arm=min_closed_per_arm,
        reasons=tuple(reasons),
    )
