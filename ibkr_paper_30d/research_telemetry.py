from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .canonical import sha256_json


RESEARCH_TELEMETRY_SCHEMA = "CODEX_RESEARCH_TELEMETRY_V1"
TELEMETRY_SOURCE = "SYSTEM_GENERATED"

_TOOL_SCANNER = "MARKET_SCANNER"
_TOOL_RESOLVE_CONTRACT = "RESOLVE_CONTRACT"
_TOOL_OPTION_CHAIN = "OPTION_CHAIN"
_TOOL_QUOTE = "QUOTE"
_TOOL_HISTORICAL_BARS = "HISTORICAL_BARS"
_TOOL_BROKER_FEASIBILITY = "BROKER_FEASIBILITY"
_TOOL_NEWS_SEARCH = "NEWS_SEARCH"
SLEEVES = ("REGULAR_SLEEVE", "CONTINUOUS_SLEEVE")
HOST_SLEEVE_CONTEXT_SCHEMA = "HOST_RESEARCH_SLEEVE_CONTEXT_V1"
CANDIDATE_PROGRESS_SCOPE = "USABLE_EVIDENCE_BY_HOST_SLEEVE_V2"


def finite_decimal(value: Any) -> Decimal | None:
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return parsed if parsed.is_finite() else None


def evidence_time(value: Any) -> datetime | None:
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else None


def evidence_contract(data: Mapping[str, Any]) -> Mapping[str, Any]:
    contract = data.get("contract") or data.get("underlying")
    return contract if isinstance(contract, Mapping) else {}


def identifiable_contract(contract: Mapping[str, Any]) -> bool:
    try:
        return int(contract.get("conId") or contract.get("con_id") or 0) > 0
    except (TypeError, ValueError):
        return False


def usable_quote_evidence(
    data: Mapping[str, Any], *, reference_time: Any = None, maximum_age_seconds: float = 30,
) -> bool:
    """Validate already acquired quote facts without reading a clock or broker."""
    bid, ask = finite_decimal(data.get("bid")), finite_decimal(data.get("ask"))
    captured = evidence_time(data.get("captured_at_utc") or data.get("broker_time_utc"))
    reference = evidence_time(reference_time)
    if (not identifiable_contract(evidence_contract(data)) or bid is None or ask is None
            or bid <= 0 or ask <= 0 or bid > ask or data.get("market_data_type") != 1
            or captured is None):
        return False
    latest = max(captured, reference) if reference is not None else captured
    # A transport receipt or a last-trade timestamp does not date bid and ask.
    for event in data.get("price_time_evidence") or ():
        if (not isinstance(event, Mapping) or event.get("price_source") != "bid_ask"
                or event.get("source") != "BROKER_PRICE_EVENT"
                or finite_decimal(event.get("bid")) != bid or finite_decimal(event.get("ask")) != ask):
            continue
        stamped = evidence_time(event.get("source_time_utc"))
        if stamped is not None and -5 <= (captured - stamped).total_seconds() <= maximum_age_seconds and (
            latest - stamped
        ).total_seconds() <= maximum_age_seconds:
            return True
    return False


def usable_feasibility_evidence(data: Mapping[str, Any]) -> bool:
    if not identifiable_contract(evidence_contract(data)) or data.get("whatIf") is not True or data.get("error"):
        return False
    return any(value is not None and value >= 0 for value in (
        finite_decimal(data.get(key)) for key in ("commission", "minCommission", "maxCommission")
    ))


def usable_research_evidence(tool: str, data: Mapping[str, Any]) -> bool:
    if tool == _TOOL_QUOTE:
        return usable_quote_evidence(data)
    if tool == _TOOL_BROKER_FEASIBILITY:
        return usable_feasibility_evidence(data)
    if tool == _TOOL_HISTORICAL_BARS and identifiable_contract(evidence_contract(data)):
        return any(isinstance(bar, Mapping) and bool(bar.get("date"))
                   and (close := finite_decimal(bar.get("close"))) is not None and close > 0
                   for bar in data.get("bars") or ())
    return False


def _bundle_mapping(bundle: Any, name: str) -> Mapping[str, Any]:
    value = bundle.get(name) if isinstance(bundle, Mapping) else getattr(bundle, name, None)
    return value if isinstance(value, Mapping) else {}


def research_sleeve_context(data: Mapping[str, Any], bundle: Any) -> dict[str, Any]:
    """Attribute an acquired contract using only the host's authenticated families."""
    contract = evidence_contract(data)
    context: dict[str, Any] = {
        "schema": HOST_SLEEVE_CONTEXT_SCHEMA, "status": "UNKNOWN", "capital_sleeve": None,
        "eligible_sleeves": [], "family_sha256": [], "contract_sha256": sha256_json(dict(contract)),
        "decision_cycle_id": bundle.get("decision_cycle_id") if isinstance(bundle, Mapping) else getattr(bundle, "decision_cycle_id", None),
    }
    if not identifiable_contract(contract):
        return context
    security_type = str(contract.get("secType") or contract.get("security_type") or "").upper()
    venue = str(contract.get("exchange") or "").upper()
    snapshot = _bundle_mapping(bundle, "product_capability_snapshot")
    sessions = snapshot.get("authenticated_sessions") or {}
    eligibility = _bundle_mapping(bundle, "multi_sleeve_portfolio").get("entry_eligibility") or {}
    if not isinstance(sessions, Mapping) or not isinstance(eligibility, Mapping):
        return context
    sleeves: set[str] = set()
    families: set[str] = set()
    for capability in snapshot.get("families") or ():
        if not isinstance(capability, Mapping) or capability.get("executable") is not True:
            continue
        family = capability.get("family")
        family_sha = str(capability.get("family_sha256") or "")
        if not isinstance(family, Mapping) or sha256_json(dict(family)) != family_sha:
            continue
        family_type = str(family.get("security_type") or "").upper()
        matches_type = security_type == family_type or (
            family_type == "STK_OPT_BAG" and security_type in {"STK", "OPT", "BAG"}
        )
        if not matches_type or not venue or venue != str(family.get("venue_or_routing") or "").upper():
            continue
        session = sessions.get(family_sha) or {}
        if not isinstance(session, Mapping) or session.get("authenticated") is not True:
            continue
        if session.get("tradable_now") is not True and str(session.get("session") or "").upper() != "REGULAR":
            continue
        declared_sleeves = session.get("eligible_sleeves")
        for name in SLEEVES:
            entry = eligibility.get(name) or {}
            if (not isinstance(entry, Mapping) or entry.get("status") != "PASS"
                    or family_sha not in (entry.get("eligible_family_sha256") or ())
                    or (declared_sleeves is not None and name not in declared_sleeves)):
                continue
            sleeves.add(name)
            families.add(family_sha)
    context.update(eligible_sleeves=sorted(sleeves), family_sha256=sorted(families))
    if len(sleeves) == 1:
        context.update(status="RESOLVED", capital_sleeve=next(iter(sleeves)))
    elif sleeves:
        context["status"] = "AMBIGUOUS"
    return context


def script_stdout_status(data: Mapping[str, Any]) -> str:
    stdout = str(data.get("stdout") or "").strip()
    try:
        output = json.loads(stdout)
    except (ValueError, TypeError):
        return stdout.upper() if len(stdout) <= 32 else ""
    if isinstance(output, Mapping):
        return str(output.get("status") or "").strip().upper()
    return ""


def usable_script_output(data: Mapping[str, Any]) -> bool:
    if data.get("status") != "COMPLETED" or data.get("returncode") != 0:
        return False
    if script_stdout_status(data) in {"NO_DATA", "INCONCLUSIVE", "FAILED", "ERROR", "BLOCKED"}:
        return False
    if str(data.get("stdout") or "").strip():
        return True
    return any(
        isinstance(item, Mapping) and item.get("kind") == "file"
        and item.get("operation") in {"CREATED", "MODIFIED"}
        and isinstance(item.get("size_bytes"), int) and item["size_bytes"] > 0
        for item in data.get("generated_artifacts") or ()
    )


def common_input_contract(results: list[Mapping[str, Any]], bundle: Any) -> Mapping[str, Any] | None:
    """Recover a shared contract only from host-attributed inputs of this cycle."""
    common = None
    for result in results:
        document = result.get("data")
        if result.get("success") is not True or not isinstance(document, Mapping):
            return None
        if result.get("tool") == "RUN_RESEARCH_SCRIPT" and not usable_script_output(document):
            return None
        contract = evidence_contract(document)
        current = research_sleeve_context(document, bundle)
        if (not current["decision_cycle_id"] or current["status"] != "RESOLVED"
                or current != document.get("host_sleeve_context") or not contract.get("symbol")):
            return None
        if common is not None and common != contract:
            return None
        common = contract
    return common


def attach_research_sleeve_context(request: Any, result: Any, bundle: Any) -> Any:
    """Attach host context after execution, overwriting any tool-supplied label."""
    data = dict(getattr(result, "data", None) or {})
    same_request = getattr(request, "request_id", None) == getattr(result, "request_id", None)
    data["host_sleeve_context"] = research_sleeve_context(data, bundle if same_request else None)
    return result.model_copy(update={"data": data})


def evidence_sleeve(data: Mapping[str, Any], *, bundle: Any = None) -> str | None:
    context = research_sleeve_context(data, bundle) if bundle is not None else data.get("host_sleeve_context")
    if not isinstance(context, Mapping) or context.get("schema") != HOST_SLEEVE_CONTEXT_SCHEMA:
        return None
    sleeve = context.get("capital_sleeve")
    if (context.get("status") != "RESOLVED" or sleeve not in SLEEVES
            or context.get("eligible_sleeves") != [sleeve] or not context.get("family_sha256")
            or context.get("contract_sha256") != sha256_json(dict(evidence_contract(data)))):
        return None
    return str(sleeve)


class ResearchTelemetryAccumulator:
    """Objective research telemetry derived from actual tool execution.

    Counters increment only when the host executes a research request through
    the toolbox. Model narratives, reasoning summaries and claimed reason codes
    never contribute: the LLM cannot prove its own research quality by text.

    This module deliberately avoids importing the research loop so telemetry
    stays a leaf observer; requests and results are consumed structurally.
    """

    def __init__(self) -> None:
        self._started_monotonic = time.monotonic()
        self._requests_executed = 0
        self._tools_used: set[str] = set()
        self._scanner_queries = 0
        self._scanner_results = 0
        self._symbols: set[str] = set()
        self._asset_classes: set[str] = set()
        self._option_chains = 0
        self._price_snapshots = 0
        self._historical_requests = 0
        self._market_data_requests = 0
        self._feasibility_checks = 0
        self._blocked = 0
        self._symbol_tools: dict[str, set[str]] = {}
        self._qualified_contracts: dict[str, set[str]] = {name: set() for name in SLEEVES}
        self._unknown_progress_sleeves: set[str] = set()

    def observe_request(self, request: Any) -> None:
        """Record that the host is about to execute a real tool request."""

    def observe_result(self, result: Any) -> None:
        self._requests_executed += 1
        raw_tool = getattr(result, "tool", "")
        tool = str(getattr(raw_tool, "value", raw_tool) or "")
        self._tools_used.add(tool)
        data = dict(getattr(result, "data", None) or {})
        if not bool(getattr(result, "success", False)):
            self._blocked += 1
        elif usable_research_evidence(tool, data):
            sleeve = evidence_sleeve(data)
            if sleeve is not None:
                self._qualified_contracts[sleeve].add(str(evidence_contract(data).get("conId") or evidence_contract(data).get("con_id")))
            else:
                self._unknown_progress_sleeves.update(SLEEVES)
        if tool == _TOOL_SCANNER:
            self._scanner_queries += 1
            rows = data.get("results") or []
            self._scanner_results += len(rows)
            for row in rows:
                contract = row.get("contract") or {}
                symbol = str(
                    contract.get("symbol") or row.get("symbol") or ""
                ).upper()
                if symbol:
                    self._symbols.add(symbol)
                    self._symbol_tools.setdefault(symbol, set()).add(tool)
        elif tool == _TOOL_RESOLVE_CONTRACT:
            for contract in data.get("contracts") or []:
                symbol = str(contract.get("symbol") or "").upper()
                sec_type = str(contract.get("secType") or "").upper()
                if symbol:
                    self._symbols.add(symbol)
                    self._symbol_tools.setdefault(symbol, set()).add(tool)
                if sec_type:
                    self._asset_classes.add(sec_type)
        elif tool == _TOOL_OPTION_CHAIN:
            self._option_chains += 1
            underlying = data.get("underlying") or {}
            symbol = str(underlying.get("symbol") or "").upper()
            if symbol:
                self._symbols.add(symbol)
                self._symbol_tools.setdefault(symbol, set()).add(tool)
        elif tool == _TOOL_QUOTE:
            self._price_snapshots += 1
            self._market_data_requests += 1
            self._observe_contract_data(data)
        elif tool == _TOOL_HISTORICAL_BARS:
            self._historical_requests += 1
            self._market_data_requests += 1
            self._observe_contract_data(data)
        elif tool == _TOOL_BROKER_FEASIBILITY:
            self._feasibility_checks += 1
            self._observe_contract_data(data)
        elif tool == _TOOL_NEWS_SEARCH:
            self._observe_contract_data(data)

    def _observe_contract_data(self, data: dict[str, Any]) -> None:
        contract = data.get("contract") or {}
        symbol = str(contract.get("symbol") or "").upper()
        if symbol:
            self._symbols.add(symbol)
            self._symbol_tools.setdefault(symbol, set()).add("CONTRACT")

    def summary(self) -> dict[str, Any]:
        deeply_analyzed = sorted(
            symbol
            for symbol, tools in self._symbol_tools.items()
            if len(tools) >= 2
        )
        return {
            "schema": RESEARCH_TELEMETRY_SCHEMA,
            "telemetry_source": TELEMETRY_SOURCE,
            "research_requests_executed": self._requests_executed,
            "tools_used": sorted(self._tools_used),
            "scanner_queries": self._scanner_queries,
            "scanner_results_received": self._scanner_results,
            "contracts_resolved": len(
                {
                    symbol
                    for symbol, tools in self._symbol_tools.items()
                    if _TOOL_RESOLVE_CONTRACT in tools
                }
            ),
            "symbols_examined": sorted(self._symbols),
            "asset_classes_examined": sorted(self._asset_classes),
            "option_chains_queried": self._option_chains,
            "price_snapshot_requests": self._price_snapshots,
            "historical_data_requests": self._historical_requests,
            "market_data_requests": self._market_data_requests,
            "candidates_generated": sum(len(items) for items in self._qualified_contracts.values()),
            "candidate_progress_scope": CANDIDATE_PROGRESS_SCOPE,
            "candidates_generated_by_sleeve": {name: len(items) for name, items in self._qualified_contracts.items()},
            "candidate_progress_status_by_sleeve": {
                name: "UNKNOWN" if name in self._unknown_progress_sleeves and not items else "KNOWN"
                for name, items in self._qualified_contracts.items()
            },
            "candidates_deeply_analyzed": deeply_analyzed,
            "feasibility_checks": self._feasibility_checks,
            "blocked_requests": self._blocked,
            "research_elapsed_ms": int(
                (time.monotonic() - self._started_monotonic) * 1000
            ),
        }


def build_telemetry_summary_from_history(history: list[dict[str, Any]]) -> dict[str, Any]:
    """Rebuild telemetry by replaying executed research results in a transcript.

    Only 'research_result' events (host-executed tool calls) contribute.
    Model turns, native tool activity and narratives are ignored.
    """

    class _ReplayResult:
        def __init__(self, payload: dict[str, Any]) -> None:
            raw_tool = payload.get("tool") or ""
            self.tool = str(getattr(raw_tool, "value", raw_tool) or "")
            self.success = bool(payload.get("success"))
            self.data = dict(payload.get("data") or {})

    accumulator = ResearchTelemetryAccumulator()
    for event in history:
        if event.get("type") != "research_result":
            continue
        payload = event.get("payload") or {}
        accumulator.observe_result(_ReplayResult(payload))
    return accumulator.summary()


def classify_research_depth(summary: dict[str, Any]) -> str:
    """Descriptive depth label for reports. Never a gate, quota or target."""

    executed = int(summary.get("research_requests_executed") or 0)
    tools = len(summary.get("tools_used") or [])
    if executed == 0:
        return "MINIMAL"
    if tools <= 1:
        return "SINGLE_TOOL"
    return "MULTI_TOOL"
