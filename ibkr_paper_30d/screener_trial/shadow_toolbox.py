"""Read-only shadow toolbox for the Day1 screener trial.

Wraps the production ``AutonomyToolbox`` / ``IBKRResearchToolbox`` so that:
- No order is ever transmitted (``placeOrder`` / ``cancelOrder`` are blocked).
- ``whatIfOrder`` is blocked in production mode (``BROKER_FEASIBILITY_NOT_EVALUATED``).
- A per-pair market-data cache is shared across arms.
- Every real IBKR/model call is recorded in a request ledger.
"""
from __future__ import annotations

import json
import copy
import time
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Any, Callable

from ib_insync import IB

from ibkr_paper_30d.autonomous_research import (
    AutonomousOpenOrderAction,
    AutonomousPositionAction,
    AutonomousTradeProposal,
    ProposalValidation,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
)
from ibkr_paper_30d.trader_invocation import TraderDecision, TraderInputBundle

NOT_EVALUATED_CODE = "BROKER_FEASIBILITY_NOT_EVALUATED_READ_ONLY_TRIAL"
_NOT_EVALUATED_ERROR = "BROKER_FEASIBILITY_NOT_EVALUATED_READ_ONLY_TRIAL"

# Tools whose result depends on workspace/FS/network state and must never be cached.
_NEVER_CACHEABLE = {
    ResearchTool.WORKSPACE,
    ResearchTool.RUN_RESEARCH_SCRIPT,
    ResearchTool.QUANTCONNECT,
    ResearchTool.BROKER_FEASIBILITY,
    ResearchTool.ACCOUNT_STATE,
    ResearchTool.POSITIONS,
    ResearchTool.OPEN_ORDERS,
    ResearchTool.EXECUTIONS,
}

# Tools whose outputs are pure functions of market data for a given contract/query.
_MARKET_TOOLS = {
    ResearchTool.QUOTE,
    ResearchTool.HISTORICAL_BARS,
    ResearchTool.MARKET_SCANNER,
    ResearchTool.OPTION_CHAIN,
    ResearchTool.RESOLVE_CONTRACT,
    ResearchTool.NEWS_SEARCH,
    ResearchTool.ACCOUNT_STATE,
    ResearchTool.POSITIONS,
    ResearchTool.OPEN_ORDERS,
}


class TransmissionBlocked(RuntimeError):
    """Raised when the trial attempts to touch an order-transmission surface."""


@dataclass
class RequestLedger:
    events: list[dict[str, Any]] = field(default_factory=list)

    def record(self, *, arm: str, request: ResearchRequest, cache: str, success: bool | None,
               data_age_s: float | None = None, first_observed_arm: str | None = None,
               note: str | None = None) -> None:
        self.events.append({
            "kind": "research",
            "arm": arm,
            "tool": request.tool.value,
            "request_id": request.request_id,
            "cache": cache,
            "success": success,
            "data_age_s": data_age_s,
            "first_observed_arm": first_observed_arm,
            "note": note,
            "utc": datetime.now(timezone.utc).isoformat(),
        })

    def real_calls(self) -> int:
        """Research-tool executions actually performed by the inner toolbox."""
        return sum(
            1
            for e in self.events
            if e["kind"] == "research"
            and e["cache"]
            in {"MISS_FIRST", "MISS_WINDOW_CLOSED", "MISS_ERROR_NOT_CACHED", "NOT_CACHEABLE"}
        )


@dataclass
class _CacheEntry:
    result: ResearchResult
    observed_at: float
    first_arm: str


class PairMarketCache:
    """Time-bounded, per-normalized-request cache shared across arms.

    Errors and timeouts are intentionally **not** cached, so a transient failure
    in one arm is not replayed to another.
    """

    def __init__(self, window_seconds: float, clock: Callable[[], float] | None = None):
        self.window = window_seconds
        self.clock = clock if clock is not None else time.monotonic
        self.started_at = None
        self._store: dict[tuple[str, str], _CacheEntry] = {}

    @staticmethod
    def _normalize_key(request: ResearchRequest) -> tuple[str, str]:
        args = request.arguments or {}
        # Drop None values and canonicalize well-known string fields so that
        # "BTC"/"btc" and "CRYPTO"/"crypto" map to the same key.
        stripped = {k: v for k, v in args.items() if v is not None}
        upper_fields = {"symbol", "sec_type", "secType", "exchange", "currency", "right", "action", "direction"}
        normalized = {}
        for k, v in sorted(stripped.items()):
            if k in upper_fields and isinstance(v, str):
                v = v.upper()
            elif isinstance(v, (float, int)):
                v = str(v)
            normalized[k] = v
        return (request.tool.value, json.dumps(normalized, sort_keys=True, separators=(",", ":")))

    def get(self, request: ResearchRequest) -> _CacheEntry | None:
        entry, _status = self.lookup(request)
        return entry

    def lookup(self, request: ResearchRequest) -> tuple[_CacheEntry | None, str]:
        """Return the cached entry and its status: HIT, MISS, or EXPIRED."""
        key = self._normalize_key(request)
        entry = self._store.get(key)
        if entry is None:
            return None, "MISS"
        now = self.clock()
        if (self.started_at is None or now < entry.observed_at
                or now - self.started_at > self.window
                or now - entry.observed_at > self.window):
            del self._store[key]
            return None, "EXPIRED"
        return entry, "HIT"

    def put(self, request: ResearchRequest, result: ResearchResult, arm: str) -> None:
        if request.tool not in _MARKET_TOOLS or request.tool in _NEVER_CACHEABLE or not result.success:
            return
        now = self.clock()
        if self.started_at is None:
            self.started_at = now
        if now - self.started_at > self.window:
            return
        key = self._normalize_key(request)
        self._store[key] = _CacheEntry(result.model_copy(deep=True), now, arm)


class ReadOnlyIBGuard:
    """Wraps a raw IB connection and blocks every order-transmission surface.

    In ``FULL_TEST_ONLY`` mode the what-if surfaces are allowed (for the
    end-to-end validator test with a fake broker) while real order transmission
    remains blocked.
    """

    _FORBIDDEN = {"placeOrder", "placeOrderAsync", "cancelOrder", "cancelOrderAsync", "reqGlobalCancel", "exerciseOptions", "modifyOrder", "send", "sendMsg", "connect", "connectAsync"}
    _WHAT_IF = {"whatIfOrder", "whatIfOrderAsync"}

    def __init__(self, raw: Any, *, allow_whatif: bool = False):
        self._raw = raw
        self._allow_whatif = allow_whatif
        self.what_if_attempted = False

    def __getattr__(self, name: str) -> Any:
        if name in self._FORBIDDEN or (name in self._WHAT_IF and not self._allow_whatif):
            return self._blocked(name)
        return getattr(self._raw, name)

    def _blocked(self, name: str):
        def _fn(*args, **kwargs):
            if name in self._WHAT_IF:
                self.what_if_attempted = True
            raise TransmissionBlocked(f"{name} blocked in read-only trial mode")
        return _fn

    @property
    def client(self):
        raw_client = getattr(self._raw, "client", None)
        if raw_client is None:
            return None
        return _ReadOnlyClientGuard(raw_client)


class _ReadOnlyClientGuard:
    def __init__(self, raw_client: Any):
        self._raw = raw_client

    def __getattr__(self, name: str) -> Any:
        if name in ReadOnlyIBGuard._FORBIDDEN | ReadOnlyIBGuard._WHAT_IF:
            def _fn(*args, **kwargs):
                raise TransmissionBlocked(f"client.{name} blocked in read-only trial mode")
            return _fn
        return getattr(self._raw, name)


class ShadowToolbox:
    """Trial-safe wrapper around the production toolbox.

    ``feasibility`` modes:
    - ``NOT_EVALUATED`` (default): broker feasibility is intercepted and recorded
      as not evaluated; structural/risk checks still run.
    - ``FULL_TEST_ONLY``: a fake broker may be injected to exercise the complete
      validator. A real ``ib_insync.IB`` instance is rejected.
    """

    def __init__(
        self,
        inner: Any,
        *,
        cache: PairMarketCache,
        ledger: RequestLedger,
        arm: str,
        ib_provider: Callable[[], Any] | None = None,
        feasibility: str = "NOT_EVALUATED",
    ):
        self.inner = inner
        self.cache = cache
        self.ledger = ledger
        self.arm = arm
        self.ib_provider = ib_provider or (lambda: None)
        self.feasibility = feasibility

    def manifest(self) -> list[dict[str, Any]]:
        return self.inner.manifest()

    def workspace_summary(self) -> dict[str, Any] | None:
        if hasattr(self.inner, "workspace_summary"):
            return self.inner.workspace_summary()
        return None

    def execute(self, request: ResearchRequest, bundle: TraderInputBundle) -> ResearchResult:
        if hasattr(self.inner, "execute"):
            return self._execute("execute", request, bundle)
        return self.execute_with_history(request, bundle, [])

    def execute_with_history(
        self, request: ResearchRequest, bundle: TraderInputBundle | None, history: list[Any] | None
    ) -> ResearchResult:
        return self._execute("execute_with_history", request, bundle, history)

    def _execute(self, method: str, request: ResearchRequest, bundle: TraderInputBundle | None,
                 *args: Any) -> ResearchResult:
        if request.tool is ResearchTool.BROKER_FEASIBILITY:
            result = ResearchResult(
                request_id=request.request_id,
                tool=request.tool,
                success=False,
                error=_NOT_EVALUATED_ERROR,
                data={"stage": "REQUEST_VALIDATION", "broker_whatif_reached": False},
            )
            self.ledger.record(
                arm=self.arm, request=request, cache="NOT_EVALUATED", success=False,
                note="broker feasibility not evaluated in read-only pilot",
            )
            return result

        if request.tool in _NEVER_CACHEABLE:
            inner = getattr(self.inner, method)
            result = inner(request, bundle, *args)
            self.ledger.record(
                arm=self.arm, request=request, cache="NOT_CACHEABLE", success=result.success,
            )
            return result

        entry, status = self.cache.lookup(request)
        if status == "HIT" and entry is not None:
            cached = entry.result
            result = ResearchResult(
                request_id=request.request_id,
                tool=request.tool,
                success=cached.success,
                data=copy.deepcopy(cached.data),
                error=cached.error,
            )
            self.ledger.record(
                arm=self.arm, request=request, cache="HIT", success=result.success,
                data_age_s=round(self.cache.clock() - entry.observed_at, 3),
                first_observed_arm=entry.first_arm,
            )
            return result

        inner = getattr(self.inner, method)
        result = inner(request, bundle, *args)
        miss_cache = "MISS_WINDOW_CLOSED" if status == "EXPIRED" else "MISS_FIRST"
        if not result.success:
            self.ledger.record(
                arm=self.arm, request=request, cache="MISS_ERROR_NOT_CACHED", success=False,
                note=result.error,
            )
            return result

        self.cache.put(request, result, self.arm)
        self.ledger.record(
            arm=self.arm, request=request, cache=miss_cache, success=True,
        )
        return result

    def validate_proposal(
        self, proposal: AutonomousTradeProposal, bundle: TraderInputBundle, *, ib: Any | None = None
    ) -> ProposalValidation:
        ib = self._validation_ib(ib)
        try:
            validation = self.inner.validate_proposal(proposal, bundle, ib=ib)
        except TransmissionBlocked:
            return self._not_evaluated_validation(ProposalValidation(passed=False, reason_codes=(), broker_evidence={}), structural="UNKNOWN")
        if self.feasibility == "NOT_EVALUATED" and self._blocked_what_if(validation):
            return self._not_evaluated_validation(validation, structural="PASS")
        return validation

    def validate_position_action(
        self,
        action: AutonomousPositionAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
        *,
        ib: Any | None = None,
    ) -> ProposalValidation:
        ib = self._validation_ib(ib)
        validation = self.inner.validate_position_action(action, bundle, decision, ib=ib)
        if self.feasibility == "NOT_EVALUATED" and self._blocked_what_if(validation):
            return self._not_evaluated_validation(validation)
        return validation

    def validate_open_order_action(
        self,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
        *,
        ib: Any | None = None,
    ) -> ProposalValidation:
        ib = self._validation_ib(ib)
        validation = self.inner.validate_open_order_action(action, bundle, decision, ib=ib)
        if self.feasibility == "NOT_EVALUATED" and self._blocked_what_if(validation):
            return self._not_evaluated_validation(validation)
        return validation

    def _validation_ib(self, supplied: Any | None = None) -> Any:
        raw = supplied if supplied is not None else self.ib_provider()
        while isinstance(raw, ReadOnlyIBGuard):
            raw = raw._raw
        if isinstance(raw, IB):
            raise TransmissionBlocked("real ib_insync.IB instances are not allowed in the offline trial")
        return ReadOnlyIBGuard(raw, allow_whatif=(self.feasibility == "FULL_TEST_ONLY"))

    @staticmethod
    def _blocked_what_if(validation: ProposalValidation) -> bool:
        """Detect that the only failure came from the blocked what-if request."""
        if validation.passed:
            return False
        evidence = validation.broker_evidence
        # The inner validator catches the TransmissionBlocked exception and stores
        # the error string in the model-safe feasibility evidence.
        for value in evidence.values():
            if isinstance(value, dict) and "TransmissionBlocked" in str(value.get("error", "")):
                return True
            if isinstance(value, str) and "TransmissionBlocked" in value:
                return True
        return False

    @staticmethod
    def _safe_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in evidence.items() if isinstance(v, (str, int, float, bool, type(None)))}

    @staticmethod
    def _not_evaluated_validation(validation: ProposalValidation, *, structural: str = "UNKNOWN") -> ProposalValidation:
        return ProposalValidation(
            passed=False,
            reason_codes=(NOT_EVALUATED_CODE,),
            broker_evidence={
                "broker_feasibility": "NOT_EVALUATED",
                "structural_and_risk": structural,
                "underlying": ShadowToolbox._safe_evidence(validation.broker_evidence),
            },
        )
