"""Progressive, evidence-based size penalization for a method family.

Replacement (behind an interface, not yet wired into the live path) for the
binary ``n >= 5 and net < 0`` quarantine in ``economic_feedback.py``.  See
``Verdad_Economica_Spec.md`` section 7:

* size factor ``f = clamp(floor, 1, P(expectancy > 0))`` with ``floor = 0.25``;
* with fewer than ``minimum_evidence`` closed lots there is no evidence, so
  ``f = 1``: noise neither penalizes nor rewards;
* the factor is a pure function of the closed-lot net PnL series, so it is
  re-evaluated at every close and rises again on its own when the evidence
  improves -- there is no manual "un-quarantine" step;
* a family is only ever stopped completely (``f = 0``) for safety reasons,
  never for statistics: cumulative loss at or beyond a configured hard
  threshold, or an explicit invalidation of the family fiche;
* every decision carries ``n``, the uncertainty interval and ``f`` so each
  change is auditable.

``P(expectancy > 0)`` and the interval come from a deterministic percentile
bootstrap of the lot mean (fixed seed, standard library only): the same
series always yields the same decision, which makes restarts and replays
idempotent.  Money is :class:`~decimal.Decimal` throughout; the bootstrap
works on exact ``Decimal`` sums and only the final probability is a float.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterable, Sequence

__all__ = [
    "AuditRecord",
    "ProgressiveQuarantineConfig",
    "QuarantineDecision",
    "QuarantineStatus",
    "audit_trail",
    "evaluate_family",
    "evaluate_prefixes",
    "scaled_notional",
]


class QuarantineStatus(str, Enum):
    """Why a factor has the value it has."""

    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    EVIDENCE_BASED = "EVIDENCE_BASED"
    HARD_STOP_LOSS = "HARD_STOP_LOSS"
    HARD_STOP_INVALIDATED = "HARD_STOP_INVALIDATED"


@dataclass(frozen=True)
class ProgressiveQuarantineConfig:
    """Tunables fixed before a family starts measuring.

    ``hard_loss_threshold_usd`` is a positive magnitude: the family stops
    when its cumulative net PnL is ``<= -hard_loss_threshold_usd``.  ``None``
    disables the loss stop (invalidation can still stop the family); the
    threshold itself is an owner decision, not something this module picks.
    """

    minimum_evidence: int = 10
    floor: Decimal = Decimal("0.25")
    hard_loss_threshold_usd: Decimal | None = None
    bootstrap_iterations: int = 2000
    bootstrap_seed: int = 20261217
    interval_level: Decimal = Decimal("0.95")

    def __post_init__(self) -> None:
        if isinstance(self.minimum_evidence, bool) or self.minimum_evidence < 1:
            raise ValueError("minimum_evidence must be a positive integer")
        floor = _finite_decimal(self.floor, "floor")
        if floor <= 0 or floor > 1:
            raise ValueError("floor must be in (0, 1]; statistics never block fully")
        object.__setattr__(self, "floor", floor)
        if self.hard_loss_threshold_usd is not None:
            threshold = _finite_decimal(
                self.hard_loss_threshold_usd, "hard_loss_threshold_usd"
            )
            if threshold <= 0:
                raise ValueError("hard_loss_threshold_usd must be positive")
            object.__setattr__(self, "hard_loss_threshold_usd", threshold)
        if (
            isinstance(self.bootstrap_iterations, bool)
            or self.bootstrap_iterations < 100
        ):
            raise ValueError("bootstrap_iterations must be at least 100")
        level = _finite_decimal(self.interval_level, "interval_level")
        if level <= 0 or level >= 1:
            raise ValueError("interval_level must be in (0, 1)")
        object.__setattr__(self, "interval_level", level)


@dataclass(frozen=True)
class QuarantineDecision:
    """One evaluation of one family, with everything needed to audit it."""

    family_id: str
    closed_lots: int
    cumulative_net_pnl_usd: Decimal
    mean_net_pnl_usd: Decimal | None
    probability_expectancy_positive: float | None
    interval_low_usd: Decimal | None
    interval_high_usd: Decimal | None
    size_factor: Decimal
    status: QuarantineStatus
    reason: str

    @property
    def evidence_sufficient(self) -> bool:
        return self.probability_expectancy_positive is not None

    @property
    def stopped(self) -> bool:
        return self.size_factor == 0


@dataclass(frozen=True)
class AuditRecord:
    """Serializable record of a factor change (``n``, interval, ``f``)."""

    family_id: str
    closed_lots: int
    cumulative_net_pnl_usd: str
    mean_net_pnl_usd: str | None
    probability_expectancy_positive: float | None
    interval_low_usd: str | None
    interval_high_usd: str | None
    size_factor: str
    previous_size_factor: str | None
    status: str
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "family_id": self.family_id,
            "closed_lots": self.closed_lots,
            "cumulative_net_pnl_usd": self.cumulative_net_pnl_usd,
            "mean_net_pnl_usd": self.mean_net_pnl_usd,
            "probability_expectancy_positive": (
                self.probability_expectancy_positive
            ),
            "interval_low_usd": self.interval_low_usd,
            "interval_high_usd": self.interval_high_usd,
            "size_factor": self.size_factor,
            "previous_size_factor": self.previous_size_factor,
            "status": self.status,
            "reason": self.reason,
        }


def _finite_decimal(value: Any, name: str) -> Decimal:
    """Coerce exact money inputs; reject floats, bools and non-finite values.

    A float PnL has already lost exactness before it reaches the ledger, so
    accepting one silently would fabricate precision.  Callers pass
    ``Decimal`` (or an exact ``int``/``str``) from the ledger.
    """

    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"{name} must be Decimal/int/str, not {type(value).__name__}")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{name} is not a valid decimal: {value!r}") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _validated_series(lot_net_pnl_usd: Iterable[Any]) -> tuple[Decimal, ...]:
    if isinstance(lot_net_pnl_usd, (str, bytes)):
        raise ValueError("lot_net_pnl_usd must be a sequence of lot PnL values")
    return tuple(
        _finite_decimal(value, f"lot_net_pnl_usd[{index}]")
        for index, value in enumerate(lot_net_pnl_usd)
    )


def _bootstrap_mean_distribution(
    series: Sequence[Decimal], config: ProgressiveQuarantineConfig
) -> list[Decimal]:
    """Deterministic bootstrap of the lot mean, sorted ascending."""

    n = len(series)
    rng = random.Random(config.bootstrap_seed)
    means: list[Decimal] = []
    for _ in range(config.bootstrap_iterations):
        total = Decimal(0)
        for _ in range(n):
            total += series[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    return means


def _percentile(sorted_values: Sequence[Decimal], fraction: Decimal) -> Decimal:
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = fraction * (len(sorted_values) - 1)
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * weight


def evaluate_family(
    family_id: str,
    lot_net_pnl_usd: Iterable[Any],
    *,
    config: ProgressiveQuarantineConfig | None = None,
    invalidated: bool = False,
    invalidation_reason: str = "",
) -> QuarantineDecision:
    """Evaluate the size factor for one family from its closed-lot PnL.

    Pure function of the series (plus config and the explicit invalidation
    flag): replaying the same closes after a restart reproduces the same
    decision.  Safety stops are checked before evidence sufficiency, so a
    hard loss stops the family even with ``n < minimum_evidence``; statistics
    alone can never take the factor below ``config.floor``.
    """

    family = str(family_id or "").strip()
    if not family:
        raise ValueError("family_id must be non-empty")
    cfg = config if config is not None else ProgressiveQuarantineConfig()
    series = _validated_series(lot_net_pnl_usd)
    n = len(series)
    cumulative = sum(series, Decimal(0))
    mean = cumulative / n if n else None

    if invalidated:
        detail = str(invalidation_reason or "").strip()
        return QuarantineDecision(
            family_id=family,
            closed_lots=n,
            cumulative_net_pnl_usd=cumulative,
            mean_net_pnl_usd=mean,
            probability_expectancy_positive=None,
            interval_low_usd=None,
            interval_high_usd=None,
            size_factor=Decimal(0),
            status=QuarantineStatus.HARD_STOP_INVALIDATED,
            reason=(
                "explicit fiche invalidation"
                + (f": {detail}" if detail else "")
            ),
        )
    if (
        cfg.hard_loss_threshold_usd is not None
        and cumulative <= -cfg.hard_loss_threshold_usd
    ):
        return QuarantineDecision(
            family_id=family,
            closed_lots=n,
            cumulative_net_pnl_usd=cumulative,
            mean_net_pnl_usd=mean,
            probability_expectancy_positive=None,
            interval_low_usd=None,
            interval_high_usd=None,
            size_factor=Decimal(0),
            status=QuarantineStatus.HARD_STOP_LOSS,
            reason=(
                f"cumulative net PnL {cumulative} <= "
                f"-hard_loss_threshold_usd {-cfg.hard_loss_threshold_usd}"
            ),
        )
    if n < cfg.minimum_evidence:
        return QuarantineDecision(
            family_id=family,
            closed_lots=n,
            cumulative_net_pnl_usd=cumulative,
            mean_net_pnl_usd=mean,
            probability_expectancy_positive=None,
            interval_low_usd=None,
            interval_high_usd=None,
            size_factor=Decimal(1),
            status=QuarantineStatus.INSUFFICIENT_EVIDENCE,
            reason=(
                f"n={n} < minimum_evidence={cfg.minimum_evidence}: "
                "no evidence, no penalization"
            ),
        )

    means = _bootstrap_mean_distribution(series, cfg)
    positive = sum(1 for value in means if value > 0)
    probability = positive / len(means)
    tail = (Decimal(1) - cfg.interval_level) / 2
    interval_low = _percentile(means, tail)
    interval_high = _percentile(means, Decimal(1) - tail)
    raw = Decimal(str(probability))
    factor = min(Decimal(1), max(cfg.floor, raw))
    return QuarantineDecision(
        family_id=family,
        closed_lots=n,
        cumulative_net_pnl_usd=cumulative,
        mean_net_pnl_usd=mean,
        probability_expectancy_positive=probability,
        interval_low_usd=interval_low,
        interval_high_usd=interval_high,
        size_factor=factor,
        status=QuarantineStatus.EVIDENCE_BASED,
        reason=(
            f"f=clamp({cfg.floor},1,P(expectancy>0)={probability:.4f}) "
            f"from n={n} closed lots"
        ),
    )


def evaluate_prefixes(
    family_id: str,
    lot_net_pnl_usd: Iterable[Any],
    *,
    config: ProgressiveQuarantineConfig | None = None,
    invalidated_from_close: int | None = None,
    invalidation_reason: str = "",
) -> tuple[QuarantineDecision, ...]:
    """Re-evaluate after every close: decision ``i`` uses the first ``i+1`` lots.

    ``invalidated_from_close`` is the 1-based close count from which an
    explicit invalidation applies (``None`` = never).
    """

    series = _validated_series(lot_net_pnl_usd)
    if invalidated_from_close is not None and invalidated_from_close < 1:
        raise ValueError("invalidated_from_close is 1-based and must be >= 1")
    return tuple(
        evaluate_family(
            family_id,
            series[: index + 1],
            config=config,
            invalidated=(
                invalidated_from_close is not None
                and index + 1 >= invalidated_from_close
            ),
            invalidation_reason=invalidation_reason,
        )
        for index in range(len(series))
    )


def audit_trail(
    family_id: str,
    lot_net_pnl_usd: Iterable[Any],
    *,
    config: ProgressiveQuarantineConfig | None = None,
    invalidated_from_close: int | None = None,
    invalidation_reason: str = "",
) -> tuple[AuditRecord, ...]:
    """One auditable record per factor/status change, in close order.

    The first close is always recorded (previous factor ``None``) so the
    trail explains the factor from the start; later closes appear only when
    the factor or the status actually changes.
    """

    decisions = evaluate_prefixes(
        family_id,
        lot_net_pnl_usd,
        config=config,
        invalidated_from_close=invalidated_from_close,
        invalidation_reason=invalidation_reason,
    )
    records: list[AuditRecord] = []
    previous: QuarantineDecision | None = None
    for decision in decisions:
        changed = previous is None or (
            decision.size_factor != previous.size_factor
            or decision.status is not previous.status
        )
        if changed:
            records.append(
                AuditRecord(
                    family_id=decision.family_id,
                    closed_lots=decision.closed_lots,
                    cumulative_net_pnl_usd=str(decision.cumulative_net_pnl_usd),
                    mean_net_pnl_usd=(
                        str(decision.mean_net_pnl_usd)
                        if decision.mean_net_pnl_usd is not None
                        else None
                    ),
                    probability_expectancy_positive=(
                        decision.probability_expectancy_positive
                    ),
                    interval_low_usd=(
                        str(decision.interval_low_usd)
                        if decision.interval_low_usd is not None
                        else None
                    ),
                    interval_high_usd=(
                        str(decision.interval_high_usd)
                        if decision.interval_high_usd is not None
                        else None
                    ),
                    size_factor=str(decision.size_factor),
                    previous_size_factor=(
                        str(previous.size_factor) if previous is not None else None
                    ),
                    status=decision.status.value,
                    reason=decision.reason,
                )
            )
        previous = decision
    return tuple(records)


def scaled_notional(base_notional_usd: Any, decision: QuarantineDecision) -> Decimal:
    """Apply a decision's factor to a base notional (exact ``Decimal``)."""

    base = _finite_decimal(base_notional_usd, "base_notional_usd")
    if base < 0:
        raise ValueError("base_notional_usd must be >= 0")
    return base * decision.size_factor
