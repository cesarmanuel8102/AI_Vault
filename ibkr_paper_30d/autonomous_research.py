from __future__ import annotations

import copy
from contextlib import ExitStack
from functools import wraps
from dataclasses import dataclass
import json
import locale
import math
import os
import re
import signal
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Literal, Mapping, Protocol, Sequence

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator, model_serializer

from .advisory_skill_priors import (
    TRADING_SKILL_KITS_PRIOR_ID,
    trading_skill_kits_prior,
)
from .canonical import canonical_bytes, sha256_json
from .canary_candidate import CanaryCandidateProposal, CanaryDiscoveryOutcome
from .global_opportunity_policy import global_opportunity_policy
from .hive_research_prior import hive_research_prior
from .continuity_models import (
    CodexOrderContinuityPlan,
    ContinuityOrderState,
    ContinuityReview,
    OrderBindingType,
    TimeInForce,
)
from .open_order_management import EXPERIMENT_ORDER_PREFIX
from .economic_feedback import (
    canary_assessment_contract,
    closed_regular_obligation_ids,
    downgrade_unsupported_no_trade_after_cost_claims,
    normalize_no_trade_gap_evidence,
    paper_evidence_catalog,
    proposal_method_version_error,
    validate_economic_feedback_turn,
)
from .repositories import utc_now
from .learning_contracts import MethodologyRevision, latest_registered_method_versions, observed_method_artifacts
from .provider_consumption import (
    PERSISTENT_PROVIDER_FAILURES,
    classify_provider_failure,
    deduplicate_model_context,
    extract_usage,
)
from .types import new_uuid7
from .source_provenance import (
    model_visible_history,
    native_tool_provenance,
    research_source_provenance,
)
from .multi_universe_models import CapitalSleeve, SHA256_PATTERN
from .research_telemetry import (
    ResearchTelemetryAccumulator,
    attach_research_sleeve_context,
    build_telemetry_summary_from_history,
)
from .trader_invocation import (
    InvocationRequest,
    TraderDecision,
    TraderInputBundle,
    _assert_codex_actual_model,
)


def _run_codex_process(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess:
    """Run Codex with a timeout that terminates its complete process tree."""

    timeout = kwargs.pop("timeout", 600)
    if timeout is None:
        timeout = 600
    input_value = kwargs.pop("input", None)
    check = bool(kwargs.pop("check", False))
    capture_output = bool(kwargs.pop("capture_output", False))
    if capture_output and ("stdout" in kwargs or "stderr" in kwargs):
        raise ValueError("stdout and stderr arguments may not be used with capture_output")
    if capture_output:
        kwargs["stdout"] = subprocess.PIPE
        kwargs["stderr"] = subprocess.PIPE
    if input_value is not None:
        kwargs["stdin"] = subprocess.PIPE
    if os.name == "nt":
        kwargs["creationflags"] = int(kwargs.get("creationflags", 0)) | int(
            subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        kwargs["start_new_session"] = True
    text_mode = bool(
        kwargs.get("text")
        or kwargs.get("universal_newlines")
        or kwargs.get("encoding") is not None
        or kwargs.get("errors") is not None
    )
    encoding = kwargs.get("encoding") or locale.getencoding()
    errors = kwargs.get("errors") or "strict"

    with ExitStack() as stack:
        stdout_capture = None
        stderr_capture = None
        if kwargs.get("stdout") is subprocess.PIPE:
            stdout_capture = stack.enter_context(tempfile.TemporaryFile(mode="w+b"))
            kwargs["stdout"] = stdout_capture
        if kwargs.get("stderr") is subprocess.PIPE:
            stderr_capture = stack.enter_context(tempfile.TemporaryFile(mode="w+b"))
            kwargs["stderr"] = stderr_capture

        process = subprocess.Popen(command, **kwargs)
        timed_out: subprocess.TimeoutExpired | None = None
        try:
            process.communicate(input=input_value, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            timed_out = exc
            tree_kill_failed = False
            if os.name == "nt":
                try:
                    subprocess.run(
                        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                        capture_output=True,
                        timeout=5,
                        check=False,
                    )
                except (OSError, subprocess.TimeoutExpired):
                    tree_kill_failed = True
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if tree_kill_failed:
                process.kill()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass

        def captured_value(stream: Any) -> str | bytes | None:
            if stream is None:
                return None
            stream.flush()
            stream.seek(0)
            value = stream.read()
            if text_mode:
                return value.decode(encoding, errors).replace("\r\n", "\n").replace(
                    "\r", "\n"
                )
            return value

        stdout = captured_value(stdout_capture)
        stderr = captured_value(stderr_capture)
        if timed_out is not None:
            raise subprocess.TimeoutExpired(
                timed_out.cmd,
                timed_out.timeout,
                output=stdout,
                stderr=stderr,
            ) from timed_out

        completed = subprocess.CompletedProcess(
            command, process.returncode, stdout=stdout, stderr=stderr
        )
    if check and completed.returncode:
        raise subprocess.CalledProcessError(
            completed.returncode,
            command,
            output=stdout,
            stderr=stderr,
        )
    return completed


def _resolve_codex_executable() -> str:
    explicit = os.environ.get("CODEX_CLI_EXECUTABLE")
    if explicit and Path(explicit).is_file():
        return explicit
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates = list(
            (Path(local_app_data) / "OpenAI" / "Codex" / "bin").glob(
                "*/codex.exe"
            )
        )
        if candidates:
            return str(max(candidates, key=lambda path: path.stat().st_mtime_ns))
    discovered = shutil.which("codex")
    if discovered:
        return discovered
    raise FileNotFoundError("CODEX_CLI_EXECUTABLE_NOT_FOUND")


def _provider_failure_detail(completed: subprocess.CompletedProcess[str]) -> str | None:
    detail = (completed.stderr or completed.stdout or "").strip()
    return detail[-2000:] if detail else None


MAX_PROVIDER_PROMPT_BYTES = 700_000
SCOPED_CANARY_TERMINAL_REPAIR_RESERVE_SECONDS = 120

_SCOPED_CANARY_TERMINAL_REPAIR = (
    "Return one complete FINAL for the same exact proposal reference or a justified rejection. "
    "Check both sleeves against paper_evidence_catalog before submitting: use only matching "
    "current references, keep the scope supported by each sleeve's coverage, and leave unsupported "
    "claims out. Failed acquisitions belong in acquisition_attempt_refs. If adaptation is required, "
    "use only verified revision bindings and retain your change summary and validation plan. "
    "Preserve your continuity and exit decisions and leave verified host-owned fields null. "
    "Use METHOD_FAMILY_ONLY when only carrying forward deferrals. INCOMPLETE_SEARCH requires an "
    "actual current gap. Reassert a prior gap with gap_kind PRIOR and only its projected compatible "
    "attempts. The host revalidates evidence, revisions, proposal and continuity."
)


def _is_scoped_canary_entry(bundle: TraderInputBundle) -> bool:
    directive = bundle.physical_canary_directive or {}
    return (
        directive.get("state") == "REQUESTED"
        and directive.get("purpose") == "TECHNICAL_E2E_VALIDATION"
        and directive.get("management_only") is False
        and not bundle.positions_snapshot
        and not bundle.open_orders_snapshot
    )


def _history_receipt(item: Any) -> dict[str, Any]:
    value = item if isinstance(item, dict) else {"value": item}
    return {
        "round": value.get("round"),
        "type": "compacted_history_receipt",
        "payload": {
            "original_type": value.get("type"),
            "source_payload_sha256": sha256_json(value),
            "instruction": (
                "Older evidence was compacted to keep the provider request bounded. "
                "Re-query narrowly if its full contents are still decision-relevant."
            ),
        },
    }


def _prior_decision_receipt(item: Any) -> dict[str, Any]:
    value = item if isinstance(item, dict) else {"value": item}
    reasons = value.get("reason_codes")
    return {
        "decision_cycle_id": str(value.get("decision_cycle_id") or "")[:128],
        "decision": str(value.get("decision") or "")[:32],
        "accepted": value.get("accepted"),
        "reason_codes": [str(reason)[:128] for reason in reasons[:8]]
        if isinstance(reasons, list)
        else [],
        "source_payload_sha256": sha256_json(value),
        "compacted": True,
    }


def _fit_provider_prompt(payload: dict[str, Any]) -> dict[str, Any]:
    """Bound model context while retaining current state and newest evidence."""

    fitted = copy.deepcopy(payload)
    history = fitted.get("research_history")
    if not isinstance(history, list):
        history = []
        fitted["research_history"] = history
    previous = (fitted.get("bundle") or {}).get(
        "relevant_previous_immutable_decisions"
    )
    if not isinstance(previous, list):
        previous = []

    previous_metadata = fitted.get("prompt_context_compaction") or {}
    metadata = {
        "applied": bool(previous_metadata.get("applied", False)),
        "maximum_bytes": MAX_PROVIDER_PROMPT_BYTES,
        "omitted_payloads": int(previous_metadata.get("omitted_payloads", 0)),
        "policy": "OLDEST_FIRST_HASH_RECEIPTS_CURRENT_STATE_AND_NEWEST_EVIDENCE_PRESERVED",
        "final_bytes": 0,
    }
    fitted["prompt_context_compaction"] = metadata

    def serialized_size() -> int:
        size = len(canonical_bytes(fitted))
        while metadata["final_bytes"] != size:
            metadata["final_bytes"] = size
            size = len(canonical_bytes(fitted))
        return size

    for index, item in enumerate(history):
        if serialized_size() <= MAX_PROVIDER_PROMPT_BYTES:
            break
        if isinstance(item, dict) and item.get("type") == "compacted_history_receipt":
            continue
        history[index] = _history_receipt(item)
        metadata["applied"] = True
        metadata["omitted_payloads"] += 1

    for index, item in enumerate(previous):
        if serialized_size() <= MAX_PROVIDER_PROMPT_BYTES:
            break
        if isinstance(item, dict) and item.get("compacted") is True:
            continue
        previous[index] = _prior_decision_receipt(item)
        metadata["applied"] = True
        metadata["omitted_payloads"] += 1

    final_size = serialized_size()
    if final_size > MAX_PROVIDER_PROMPT_BYTES:
        raise RuntimeError(
            f"AUTONOMOUS_PROMPT_FIXED_CONTEXT_TOO_LARGE:{final_size}"
        )
    return fitted


class ResearchTool(str, Enum):
    ACCOUNT_STATE = "ACCOUNT_STATE"
    POSITIONS = "POSITIONS"
    OPEN_ORDERS = "OPEN_ORDERS"
    EXECUTIONS = "EXECUTIONS"
    MARKET_SCANNER = "MARKET_SCANNER"
    RESOLVE_CONTRACT = "RESOLVE_CONTRACT"
    QUOTE = "QUOTE"
    HISTORICAL_BARS = "HISTORICAL_BARS"
    OPTION_CHAIN = "OPTION_CHAIN"
    NEWS_SEARCH = "NEWS_SEARCH"
    BROKER_FEASIBILITY = "BROKER_FEASIBILITY"
    WORKSPACE = "WORKSPACE"
    RUN_RESEARCH_SCRIPT = "RUN_RESEARCH_SCRIPT"
    QUANTCONNECT = "QUANTCONNECT"


def build_canary_candidate_bindings(
    request: InvocationRequest,
) -> dict[str, str]:
    """Issue non-circular host bindings for one canary discovery invocation."""

    context = request.model_configuration.get("canary_authority_context")
    if not isinstance(context, dict):
        raise ValueError("CANARY_AUTHORITY_CONTEXT_REQUIRED")
    required = (
        "account_identity_sha256",
        "successor_definition_sha256",
        "approved_head",
    )
    if any(not isinstance(context.get(field), str) for field in required):
        raise ValueError("CANARY_AUTHORITY_CONTEXT_INCOMPLETE")
    invocation_sha256 = sha256_json(request)
    return {
        "invocation_id": request.invocation_id,
        "invocation_sha256": invocation_sha256,
        "result_sha256": sha256_json(
            {
                "schema": "CANARY_RESULT_BINDING_V1",
                "invocation_id": request.invocation_id,
                "invocation_sha256": invocation_sha256,
            }
        ),
        "account_identity_sha256": context["account_identity_sha256"],
        "successor_definition_sha256": context[
            "successor_definition_sha256"
        ],
        "approved_head": context["approved_head"],
    }


class ResearchPhase(str, Enum):
    DISCOVERY = "DISCOVERY"
    FAST_ACTIVATION = "FAST_ACTIVATION"
    FALLBACK_COMPARISON = "FALLBACK_COMPARISON"


REQUIRED_OPTION_FALLBACK_FAMILIES = frozenset(
    global_opportunity_policy()["instrument_preference"]["fallback_families"]
)
OPTION_FALLBACK_RESEARCH_TOOLS = frozenset(
    {
        ResearchTool.MARKET_SCANNER,
        ResearchTool.RESOLVE_CONTRACT,
        ResearchTool.QUOTE,
        ResearchTool.HISTORICAL_BARS,
        ResearchTool.NEWS_SEARCH,
        ResearchTool.BROKER_FEASIBILITY,
    }
)
MAX_RESEARCH_REQUESTS_PER_TURN = 8
DISCOVERY_TURN_TIMEOUT_SECONDS = 240
RESEARCH_SCRIPT_TIMEOUT_SECONDS = 60.0
PAPER_DISCOVERY_BUDGET_FRACTION = 0.60
PAPER_EXACT_PROBE_DEADLINE_FRACTION = 0.75


@dataclass(frozen=True)
class DecisionPhaseContext:
    phase: ResearchPhase
    latency_target_seconds: int | None = None
    trigger_request_id: str | None = None
    proposal_sha256: str | None = None
    proposal_sec_type: str | None = None
    method_version_sha256: str | None = None


def _activation_target_seconds(arguments: dict[str, Any]) -> int:
    proposal = arguments.get("proposal")
    if not isinstance(proposal, dict):
        return 60
    sec_type = str(proposal.get("sec_type") or "").strip().upper()
    legs = proposal.get("legs")
    if sec_type == "BAG" or (isinstance(legs, list) and len(legs) > 1):
        return 60
    if sec_type in {"OPT", "FOP"}:
        return 45
    return 30


def normalize_singleton_direct_leg(
    proposal: "AutonomousTradeProposal",
) -> "AutonomousTradeProposal":
    if len(proposal.legs) != 1:
        return proposal

    leg = proposal.legs[0]

    def text(value: Any) -> str:
        return str(value or "").strip().upper()

    same_direct_identity = (
        leg.ratio == 1
        and text(leg.symbol) == text(proposal.symbol)
        and text(leg.sec_type) == text(proposal.sec_type)
        and text(leg.action) == text(proposal.action)
        and text(leg.expiry) == text(proposal.expiry)
        and leg.strike == proposal.strike
        and text(leg.right) == text(proposal.right)
        and text(leg.currency) == "USD"
    )
    if not same_direct_identity:
        raise ValueError("SINGLE_LEG_PROPOSAL_CONFLICT")
    return proposal.model_copy(update={"legs": []})


def _validated_activation_proposal(arguments: dict[str, Any]) -> "AutonomousTradeProposal":
    proposal = arguments.get("proposal")
    if not isinstance(proposal, dict):
        raise ValueError("FAST_ACTIVATION_EXACT_PROPOSAL_REQUIRED")
    try:
        return AutonomousTradeProposal.model_validate(proposal)
    except ValidationError as exc:
        raise ValueError("FAST_ACTIVATION_EXACT_PROPOSAL_REQUIRED") from exc


def _is_option_proposal(proposal: "AutonomousTradeProposal") -> bool:
    if proposal.sec_type.strip().upper() in {"OPT", "FOP", "BAG"}:
        return True
    return any(leg.sec_type.strip().upper() in {"OPT", "FOP"} for leg in proposal.legs)


def _request_is_option_focused(arguments: dict[str, Any]) -> bool:
    proposal = arguments.get("proposal")
    if isinstance(proposal, dict):
        try:
            return _is_option_proposal(AutonomousTradeProposal.model_validate(proposal))
        except ValidationError:
            return True
    contract = arguments.get("contract")
    values = [arguments, contract if isinstance(contract, dict) else {}]
    return any(
        str(value.get("sec_type") or value.get("secType") or "").upper()
        in {"OPT", "FOP", "BAG"}
        for value in values
    )


def decision_phase_from_history(
    history: list[dict[str, Any]], *, require_full_fallback: bool = True,
) -> DecisionPhaseContext:
    """Return the host-observed phase from model-authored exact feasibility work."""

    activation: tuple[int, dict[str, Any], AutonomousTradeProposal] | None = None
    for index, item in reversed(list(enumerate(history))):
        if item.get("type") != "model_turn":
            continue
        payload = item.get("payload")
        if not isinstance(payload, dict):
            continue
        requests = payload.get("research_requests")
        if not isinstance(requests, list):
            continue
        for request in reversed(requests):
            if not isinstance(request, dict):
                continue
            if (
                str(request.get("phase") or ResearchPhase.DISCOVERY.value)
                != ResearchPhase.FAST_ACTIVATION.value
                or str(request.get("tool")) != ResearchTool.BROKER_FEASIBILITY.value
            ):
                continue
            arguments = request.get("arguments")
            try:
                proposal = _validated_activation_proposal(
                    arguments if isinstance(arguments, dict) else {}
                )
            except ValueError:
                continue
            activation = (index, request, proposal)
            break
        if activation is not None:
            break
    if activation is None:
        return DecisionPhaseContext(phase=ResearchPhase.DISCOVERY)

    activation_index, activation_request, proposal = activation
    request_id = str(activation_request.get("request_id") or "")
    feasibility_success: bool | None = None
    fallback_requests: dict[str, str] = {}
    fallback_results: dict[str, str] = {}
    for item in history[activation_index + 1 :]:
        if item.get("type") == "research_result":
            payload = item.get("payload")
            if isinstance(payload, dict) and str(payload.get("request_id") or "") == request_id:
                feasibility_success = payload.get("success") is True
                # A direct order can reach what-if with its redundant leg removed.
                # Adopt that identity only when the broker actually verified the same route and terms.
                facts = payload.get("data")
                if (feasibility_success and len(proposal.legs) == 1 and isinstance(facts, dict)
                        and payload.get("tool") == ResearchTool.BROKER_FEASIBILITY.value
                        and facts.get("broker_whatif_reached") is True and facts.get("paper_only") is True):
                    contract = facts.get("contract") or {}
                    if isinstance(contract, dict) and contract.get("exchange") == proposal.legs[0].exchange:
                        try:
                            normalized = normalize_singleton_direct_leg(proposal)
                            validated = AutonomousTradeProposal.model_validate(facts.get("validated_proposal"))
                        except ValueError:
                            pass
                        else:
                            if normalized == validated and facts.get("continuity_proposal_sha256") == sha256_json(normalized):
                                proposal = normalized
        if item.get("type") == "research_result":
            payload = item.get("payload")
            if isinstance(payload, dict):
                data = payload.get("data")
                verified_family = (
                    data.get("host_verified_fallback_family")
                    if isinstance(data, dict)
                    else None
                )
                if isinstance(verified_family, str):
                    fallback_results[str(payload.get("request_id") or "")] = (
                        verified_family
                    )
            continue
        if item.get("type") == "model_turn":
            payload = item.get("payload")
            requests = payload.get("research_requests") if isinstance(payload, dict) else None
            if isinstance(requests, list):
                for request in requests:
                    if (
                        isinstance(request, dict)
                        and str(request.get("phase") or "")
                        == ResearchPhase.FALLBACK_COMPARISON.value
                    ):
                        fallback_requests[str(request.get("request_id") or "")] = str(
                            request.get("fallback_family") or ""
                        )

    fallback_compared = (
        set(fallback_requests.values()) == REQUIRED_OPTION_FALLBACK_FAMILIES
        and set(fallback_requests) == set(fallback_results)
        and all(
            fallback_results[request_id] == family
            for request_id, family in fallback_requests.items()
        )
    )

    common = {
        "latency_target_seconds": _activation_target_seconds(
            dict(activation_request.get("arguments") or {})
        ),
        "trigger_request_id": request_id or None,
        "proposal_sha256": sha256_json(proposal),
        "proposal_sec_type": proposal.sec_type.strip().upper(),
        "method_version_sha256": proposal.method_version_sha256,
    }
    if (
        require_full_fallback and feasibility_success is False
        and _is_option_proposal(proposal) and not fallback_compared
    ):
        return DecisionPhaseContext(
            phase=ResearchPhase.FALLBACK_COMPARISON,
            **common,
        )
    if feasibility_success in {None, True}:
        return DecisionPhaseContext(
            phase=ResearchPhase.FAST_ACTIVATION,
            **common,
        )
    return DecisionPhaseContext(phase=ResearchPhase.DISCOVERY)


def reasoning_effort_for_phase(phase: ResearchPhase, configured: str) -> str:
    """Keep full discovery reasoning and shorten exact-candidate finalization."""

    if phase is ResearchPhase.FAST_ACTIVATION:
        return "medium"
    value = configured.lower()
    if phase is ResearchPhase.DISCOVERY and value in {"xhigh", "max", "ultra"}:
        return "high"
    return value


def native_search_enabled_for_phase(phase: ResearchPhase) -> bool:
    return phase is not ResearchPhase.FAST_ACTIVATION


class ResearchRequest(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    tool: ResearchTool
    phase: ResearchPhase = ResearchPhase.DISCOVERY
    fallback_family: str | None = None
    arguments: dict[str, Any]
    purpose: str

    @model_validator(mode="after")
    def validate_phase(self) -> "ResearchRequest":
        if (
            self.phase is ResearchPhase.FAST_ACTIVATION
            and self.tool is not ResearchTool.BROKER_FEASIBILITY
        ):
            raise ValueError("FAST_ACTIVATION_REQUIRES_BROKER_FEASIBILITY")
        if self.phase is ResearchPhase.FAST_ACTIVATION:
            _validated_activation_proposal(self.arguments)
        if self.phase is ResearchPhase.FALLBACK_COMPARISON:
            if self.fallback_family not in REQUIRED_OPTION_FALLBACK_FAMILIES:
                raise ValueError("OPTION_FALLBACK_FAMILY_REQUIRED")
            if self.tool not in OPTION_FALLBACK_RESEARCH_TOOLS:
                raise ValueError("OPTION_FALLBACK_RESEARCH_TOOL_REQUIRED")
            if self.tool is ResearchTool.OPTION_CHAIN or _request_is_option_focused(
                self.arguments
            ):
                raise ValueError("OPTION_FALLBACK_MUST_COMPARE_NON_OPTION")
        elif self.fallback_family is not None:
            raise ValueError("OPTION_FALLBACK_FAMILY_PHASE_MISMATCH")
        return self


def _discovery_tool_timeout(request: ResearchRequest) -> float:
    if request.tool is ResearchTool.RUN_RESEARCH_SCRIPT:
        default = RESEARCH_SCRIPT_TIMEOUT_SECONDS
    elif (
        request.tool is ResearchTool.QUANTCONNECT
        and str(request.arguments.get("operation", "")).strip().upper() == "RUN_LOCAL_BACKTEST"
    ):
        from .autonomy_toolbox import QUANTCONNECT_TIMEOUT_SECONDS

        default = QUANTCONNECT_TIMEOUT_SECONDS
    else:
        return 0.0
    try:
        timeout = float(request.arguments.get("timeout_seconds", default))
    except (TypeError, ValueError, OverflowError):
        return 0.0  # The tool reports malformed arguments through its normal validation.
    return timeout if math.isfinite(timeout) else math.inf


class ResearchResult(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    tool: ResearchTool
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


def _host_verified_fallback_family(
    request: ResearchRequest,
    result: ResearchResult,
) -> str | None:
    if request.phase is not ResearchPhase.FALLBACK_COMPARISON:
        return None
    data = result.data
    scan = data.get("scan") if isinstance(data, dict) else None
    contract = data.get("contract") if isinstance(data, dict) else None
    def classify(instrument: object, sec_type: object) -> str | None:
        instrument_value = str(instrument or "").upper()
        sec_type_value = str(sec_type or "").upper()
        if instrument_value.startswith("ETF"):
            return "ETF"
        if instrument_value.startswith("STK"):
            return "STK"
        if instrument_value.startswith("FUT"):
            return "FUT"
        if instrument_value.startswith("CRYPTO"):
            return "CRYPTO"
        if instrument_value:
            return "OTHER_AUTHORIZED"
        if sec_type_value == "STK":
            return "STK"
        if sec_type_value == "FUT":
            return "FUT"
        if sec_type_value == "CRYPTO":
            return "CRYPTO"
        if sec_type_value and sec_type_value not in {"OPT", "FOP", "BAG"}:
            return "OTHER_AUTHORIZED"
        return None

    returned_scan_family = classify(
        scan.get("instrument") if isinstance(scan, dict) else None,
        None,
    )
    returned_contract_family = classify(
        None,
        contract.get("secType") if isinstance(contract, dict) else None,
    )
    requested_family = classify(
        request.arguments.get("instrument"),
        request.arguments.get("sec_type") or request.arguments.get("secType"),
    )
    if result.success:
        derived = returned_scan_family or returned_contract_family
        if derived is None:
            return None
        if requested_family is not None and requested_family != derived:
            return None
    else:
        derived = requested_family
        if derived is None:
            return None
    return derived if derived == request.fallback_family else None


class AutonomousTurnMode(str, Enum):
    RESEARCH = "RESEARCH"
    FINAL = "FINAL"


class ProposalLeg(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    sec_type: str
    action: str
    ratio: int = Field(gt=0)
    expiry: str | None = None
    strike: Decimal | None = None
    right: str | None = None
    exchange: str = "SMART"
    currency: str = "USD"


class AutonomousPositionAction(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    sec_type: str
    action: str
    quantity: Decimal = Field(gt=0)
    order_type: str
    time_in_force: TimeInForce | None = None
    good_till_date_utc: datetime | None = None
    limit_price: Decimal | None = None
    contract_id: int | None = None
    expiry: str | None = None
    strike: Decimal | None = None
    right: str | None = None
    reason: str
    capital_sleeve: CapitalSleeve | None = None
    product_family_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)

    @model_serializer(mode="wrap")
    def serialize_order_intent(self, handler):
        value = handler(self)
        for key in ("time_in_force", "good_till_date_utc"):
            if getattr(self, key) is None:
                value.pop(key, None)
        return value

    @model_validator(mode="after")
    def validate_order_intent(self):
        _validate_temporal_order_intent(self)
        return self


def effective_broker_time_in_force(
    *,
    sec_type: str,
    order_type: str,
    requested: TimeInForce | None,
) -> TimeInForce:
    if (
        sec_type.strip().upper() == "CRYPTO"
        and order_type.strip().upper() == "MKT"
    ):
        return TimeInForce.IOC
    return requested or TimeInForce.DAY


class AutonomousOpenOrderAction(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    order_ref: str = Field(min_length=1)
    order_id: int = Field(gt=0)
    perm_id: int | None = Field(default=None, gt=0)
    client_id: int = Field(ge=0)
    contract_id: int = Field(gt=0)
    observed_state_sha256: str = Field(min_length=64, max_length=64)
    new_total_quantity: Decimal | None = Field(default=None, gt=0)
    new_limit_price: Decimal | None = Field(default=None, gt=0)
    new_tif: TimeInForce | None = None
    new_good_till_date_utc: datetime | None = None
    reason: str = Field(min_length=1)
    capital_sleeve: CapitalSleeve | None = None
    product_family_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)

    @model_validator(mode="after")
    def validate_time_in_force(self) -> "AutonomousOpenOrderAction":
        if self.new_tif == TimeInForce.GTD:
            if self.new_good_till_date_utc is None:
                raise ValueError("GTD requires new_good_till_date_utc")
        elif self.new_good_till_date_utc is not None:
            raise ValueError("new_good_till_date_utc requires GTD")
        if (
            self.new_good_till_date_utc is not None
            and self.new_good_till_date_utc.tzinfo is None
        ):
            raise ValueError("new_good_till_date_utc must be timezone-aware")
        return self


def _economic_feedback_context(provider: Any) -> dict[str, Any]:
    """Full host registry for validation; bounded workspace context for the model."""
    policy = dict((getattr(provider, "workspace_context", None) or {}).get("economic_feedback_policy") or {})
    definitions = getattr(provider, "learning_method_definitions", None)
    if isinstance(definitions, dict):
        policy["method_definitions"] = definitions
    return policy


class AutonomousTradeProposal(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    thesis: str
    method_family: str = Field(default="UNCLASSIFIED", min_length=1, max_length=96)
    method_version_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)
    forecast_basis: Literal["REALIZED_NET_PNL_AT_POSITION_CLOSE"] | None = None
    catalyst: str | None = None
    symbol: str
    sec_type: str
    direction: str
    action: str
    quantity: Decimal = Field(gt=0)
    order_type: str
    time_in_force: TimeInForce | None = None
    good_till_date_utc: datetime | None = None
    limit_price: Decimal | None = None
    expiry: str | None = None
    strike: Decimal | None = None
    right: str | None = None
    legs: list[ProposalLeg] = Field(default_factory=list)
    capital_required: Decimal = Field(ge=0)
    maximum_loss: Decimal = Field(ge=0)
    loss_is_bounded: bool
    probability_profit: Decimal = Field(ge=0, le=1)
    probability_loss: Decimal = Field(ge=0, le=1)
    expected_gain: Decimal = Field(ge=0)
    expected_loss: Decimal = Field(ge=0)
    expected_value: Decimal
    expected_reward_risk: Decimal | None = None
    expected_holding_period: str
    entry_condition: str
    invalidation_condition: str
    exit_plan: str
    why_now: str | None = None
    alternatives_considered: list[str]
    evidence_used: list[str]
    disconfirming_evidence: list[str]
    confidence: Decimal = Field(ge=0, le=1)
    capital_sleeve: CapitalSleeve | None = None
    product_family_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)

    @field_validator("method_family")
    @classmethod
    def normalize_method_family(cls, value: str) -> str:
        return value.strip()

    @model_serializer(mode="wrap")
    def serialize_order_intent(self, handler):
        value = handler(self)
        for key in ("time_in_force", "good_till_date_utc", "method_version_sha256", "forecast_basis"):
            if getattr(self, key) is None:
                value.pop(key, None)
        return value

    @model_validator(mode="after")
    def validate_order_intent(self):
        _validate_temporal_order_intent(self)
        return self

    @model_validator(mode="after")
    def probability_mass_is_sane(self) -> "AutonomousTradeProposal":
        total = self.probability_profit + self.probability_loss
        if total > Decimal("1.0001"):
            raise ValueError("probability_profit + probability_loss cannot exceed 1")
        return self


class EconomicCandidateAssessment(BaseModel, frozen=True):
    """One alternative the model actually examined, never a host candidate."""

    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1)
    sec_type: str = Field(min_length=1)
    method_family: str = Field(default="UNCLASSIFIED", min_length=1, max_length=96)
    direction: Literal["LONG", "SHORT", "NEUTRAL", "UNKNOWN"] = "UNKNOWN"
    disposition: str = Field(min_length=1)
    proposal_sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)
    only_one_variant_reason: str | None = None
    gross_expected_value: Decimal | None = None
    estimated_total_costs: Decimal | None = Field(default=None, ge=0)
    net_expected_value: Decimal | None = None
    estimate_basis: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)
    expected_move_pct: Decimal | None = None
    expected_holding_horizon: str | None = None
    break_even_move_pct: Decimal | None = Field(default=None, ge=0)
    expected_move_to_break_even_ratio: Decimal | None = None
    after_cost_rationale: str | None = None

    @field_validator("method_family")
    @classmethod
    def normalize_method_family(cls, value: str) -> str:
        return value.strip()


class MethodFamilyResearchAssessment(BaseModel, frozen=True):
    """Evidence-backed conclusion for one model-selected method family."""

    model_config = ConfigDict(extra="forbid")

    method_family: str = Field(min_length=1, max_length=96)
    conclusion: str = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)
    after_cost_evidence: Literal["NONE", "MODELED", "EXECUTABLE"] = "NONE"

    @field_validator("method_family")
    @classmethod
    def normalize_method_family(cls, value: str) -> str:
        return value.strip()


class InformationGapAcquisition(BaseModel, frozen=True):
    """One exact decision-relevant information need and its acquisition state."""

    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1, max_length=128)
    classification: Literal[
        "OBTAINABLE_NOW",
        "TEMPORARILY_UNAVAILABLE",
        "OWNER_OR_PROVIDER_REQUIRED",
        "NOT_ECONOMIC_TO_ACQUIRE",
    ]
    required_information: str = Field(min_length=1)
    instrument_scope: str = Field(min_length=1)
    timeframe: str = Field(min_length=1)
    history_depth: str = Field(min_length=1)
    resolution: str = Field(min_length=1)
    freshness_requirement: str = Field(min_length=1)
    decision_impact: str = Field(min_length=1)
    expected_source: str = Field(min_length=1)
    acquisition_attempt_refs: list[str] = Field(default_factory=list)
    observed_failure_codes: list[str] = Field(default_factory=list)
    alternative_sources_attempted: list[str] = Field(default_factory=list)
    retry_trigger: str = Field(min_length=1)
    unresolved_consequence: str = Field(min_length=1)
    value_of_information_rationale: str | None = None
    value_of_information_cost_usd: Decimal | None = Field(default=None, ge=0)
    maximum_decision_value_usd: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_value_of_information(self) -> "InformationGapAcquisition":
        if (
            self.classification == "NOT_ECONOMIC_TO_ACQUIRE"
            and not str(self.value_of_information_rationale or "").strip()
        ):
            raise ValueError(
                "NOT_ECONOMIC_TO_ACQUIRE requires value_of_information_rationale"
            )
        if self.classification == "NOT_ECONOMIC_TO_ACQUIRE":
            if self.value_of_information_cost_usd is None:
                raise ValueError(
                    "NOT_ECONOMIC_TO_ACQUIRE requires value_of_information_cost_usd"
                )
            if self.maximum_decision_value_usd is None:
                raise ValueError(
                    "NOT_ECONOMIC_TO_ACQUIRE requires maximum_decision_value_usd"
                )
            if self.value_of_information_cost_usd <= self.maximum_decision_value_usd:
                raise ValueError(
                    "value_of_information_cost_usd must exceed maximum_decision_value_usd"
                )
        return self


class InformationGapResolution(BaseModel, frozen=True):
    """Explicit, evidence-backed closure of one durable information obligation."""

    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1, max_length=128)
    resolution_summary: str = Field(min_length=1)
    resolution_evidence_refs: list[str] = Field(min_length=1)


class InformationGapDeferral(BaseModel, frozen=True):
    """An acknowledged prior gap which remains open until its existing retry trigger."""

    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1, max_length=128)
    reason: str = Field(min_length=1, max_length=600, pattern=r"\S")


class SleeveEconomicAccountability(BaseModel, frozen=True):
    """Model-authored economic evidence for one independently funded sleeve."""

    model_config = ConfigDict(extra="forbid")

    capital_sleeve: CapitalSleeve
    availability: Literal["AVAILABLE", "BLOCKED", "CLOSED", "UNAVAILABLE"]
    strongest_alternatives_examined: list[EconomicCandidateAssessment] = Field(
        default_factory=list, max_length=3
    )
    no_identifiable_candidate: bool
    incomplete_evidence: list[str] = Field(default_factory=list)
    evidence_as_of_utc: datetime
    evidence_expires_at_utc: datetime | None = None
    staleness_condition: str = Field(min_length=1)
    next_recheck_trigger: str = Field(min_length=1)
    methodology_assessment: Literal[
        "PRODUCTIVE", "ADAPT", "INSUFFICIENT_EVIDENCE"
    ]
    methodology_change: str | None = None
    methodology_revision: MethodologyRevision | None = None
    decision_scope: Literal[
        "GLOBAL_OPPORTUNITY_SET",
        "METHOD_FAMILY_ONLY",
        "INCOMPLETE_SEARCH",
        "SESSION_UNAVAILABLE",
    ] = "INCOMPLETE_SEARCH"
    quality_verdict: Literal["SUFFICIENT", "LIMITED", "INSUFFICIENT"] = (
        "INSUFFICIENT"
    )
    cash_baseline_assessment: Literal[
        "DOMINATES", "NOT_DOMINANT", "UNRESOLVED", "NOT_APPLICABLE"
    ] = "UNRESOLVED"
    instrument_families_examined: list[str] = Field(default_factory=list)
    symbols_examined: list[str] = Field(default_factory=list)
    method_family_assessments: list[MethodFamilyResearchAssessment] = Field(
        default_factory=list
    )
    primary_sources_used: list[str] = Field(default_factory=list)
    executable_sources_used: list[str] = Field(default_factory=list)
    after_cost_evidence: Literal["NONE", "MODELED", "EXECUTABLE"] = "NONE"
    sample_size_summary: str = "UNDECLARED_LEGACY"
    quality_limitations: list[str] = Field(default_factory=list)
    information_gaps: list[InformationGapAcquisition] = Field(default_factory=list)
    resolved_information_gaps: list[InformationGapResolution] = Field(
        default_factory=list
    )
    deferred_information_gaps: list[InformationGapDeferral] = Field(
        default_factory=list
    )

    @property
    def carries_closed_regular_obligations(self) -> bool:
        return (
            self.capital_sleeve == CapitalSleeve.REGULAR_SLEEVE
            and self.availability == "CLOSED" and self.decision_scope == "SESSION_UNAVAILABLE"
            and bool(self.deferred_information_gaps)
            and not self.information_gaps and not self.resolved_information_gaps
        )

    @model_validator(mode="after")
    def validate_accountability(self) -> "SleeveEconomicAccountability":
        if self.evidence_as_of_utc.tzinfo is None or self.evidence_as_of_utc.utcoffset() is None:
            raise ValueError("evidence_as_of_utc must be timezone-aware")
        if self.evidence_expires_at_utc is not None:
            if (
                self.evidence_expires_at_utc.tzinfo is None
                or self.evidence_expires_at_utc.utcoffset() is None
            ):
                raise ValueError("evidence_expires_at_utc must be timezone-aware")
            if self.evidence_expires_at_utc <= self.evidence_as_of_utc:
                raise ValueError("evidence expiry must follow evidence timestamp")
        if self.no_identifiable_candidate and self.strongest_alternatives_examined:
            raise ValueError(
                "no_identifiable_candidate cannot accompany fabricated candidates"
            )
        if not self.no_identifiable_candidate and not self.strongest_alternatives_examined:
            raise ValueError(
                "strongest_alternatives_examined required unless no_identifiable_candidate"
            )
        if self.methodology_assessment == "ADAPT" and not self.methodology_change:
            raise ValueError("ADAPT requires methodology_change")
        if self.decision_scope == "SESSION_UNAVAILABLE":
            if self.availability == "AVAILABLE":
                raise ValueError(
                    "SESSION_UNAVAILABLE cannot accompany AVAILABLE sleeve"
                )
            if not self.information_gaps and not self.carries_closed_regular_obligations:
                raise ValueError(
                    "SESSION_UNAVAILABLE requires an exact deferred information gap"
                )
        return self


def _closed_regular_accountability(
    bundle: TraderInputBundle, policy: Mapping[str, Any],
) -> SleeveEconomicAccountability | None:
    gap_ids = closed_regular_obligation_ids(bundle, policy.get("prior_information_obligations") or {})
    if not gap_ids:
        return None
    return SleeveEconomicAccountability(
        capital_sleeve=CapitalSleeve.REGULAR_SLEEVE, availability="CLOSED",
        no_identifiable_candidate=True, evidence_as_of_utc=bundle.utc_timestamp,
        staleness_condition="The authenticated regular entry gate changes.",
        next_recheck_trigger="Reassess the original obligations when the regular session opens.",
        methodology_assessment="INSUFFICIENT_EVIDENCE", decision_scope="SESSION_UNAVAILABLE",
        primary_sources_used=["bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE"],
        deferred_information_gaps=[
            InformationGapDeferral(gap_id=gap_id, reason="Host carried the open obligation while the regular session was closed.")
            for gap_id in gap_ids
        ],
    )


class EconomicDecisionAccountability(BaseModel, frozen=True):
    """Separate economic accountability for both autonomous capital sleeves."""

    model_config = ConfigDict(extra="forbid")

    sleeves: list[SleeveEconomicAccountability] = Field(min_length=2, max_length=2)
    aggregate_assessment: str = Field(min_length=1)

    @model_validator(mode="after")
    def require_both_sleeves(self) -> "EconomicDecisionAccountability":
        observed = [item.capital_sleeve for item in self.sleeves]
        expected = {
            CapitalSleeve.REGULAR_SLEEVE,
            CapitalSleeve.CONTINUOUS_SLEEVE,
        }
        if len(set(observed)) != 2 or set(observed) != expected:
            raise ValueError("economic accountability requires both sleeves exactly once")
        return self


def _validate_temporal_order_intent(value: Any) -> None:
    if value.time_in_force == TimeInForce.GTD:
        date = value.good_till_date_utc
        if date is None or date.tzinfo is None or date.utcoffset() is None:
            raise ValueError("GTD_REQUIRES_AWARE_GOOD_TILL_DATE")
    elif value.good_till_date_utc is not None:
        raise ValueError("GOOD_TILL_DATE_REQUIRES_GTD")


class AdvisoryPriorAttribution(BaseModel, frozen=True):
    """Optional model disclosure; omission never blocks an otherwise valid turn."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["CONSIDERED", "NOT_USED", "CHALLENGED", "SUPERSEDED"]
    considered_prior_ids: list[str] = Field(default_factory=list, max_length=8)
    applied_prior_ids: list[str] = Field(default_factory=list, max_length=8)
    rejected_prior_ids: list[str] = Field(default_factory=list, max_length=8)
    impact_summary: str = Field(min_length=1, max_length=1000)


class AutonomousTurn(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    mode: AutonomousTurnMode
    research_requests: list[ResearchRequest] = Field(
        default_factory=list, max_length=MAX_RESEARCH_REQUESTS_PER_TURN
    )
    decision: TraderDecision | None = None
    proposal: AutonomousTradeProposal | None = None
    position_action: AutonomousPositionAction | None = None
    open_order_action: AutonomousOpenOrderAction | None = None
    confidence: Decimal = Field(ge=0, le=1)
    reasoning_summary: str
    reason_codes: list[str] = Field(default_factory=list)
    economic_accountability: EconomicDecisionAccountability | None = None
    # A JSON string keeps the strict provider schema supported while allowing
    # malformed disclosure content to fail open after the economic turn parses.
    advisory_prior_attribution: str | None = None
    continuity_plan: CodexOrderContinuityPlan | None = None
    continuity_reviews: list[ContinuityReview] = Field(default_factory=list)
    paper_blocked_request_id: str | None = Field(default=None, min_length=1, max_length=128)

    @model_validator(mode="after")
    def mode_consistency(self) -> "AutonomousTurn":
        if self.mode == AutonomousTurnMode.RESEARCH:
            if not self.research_requests:
                raise ValueError("RESEARCH mode requires at least one research request")
            fast_requests = [
                request
                for request in self.research_requests
                if request.phase is ResearchPhase.FAST_ACTIVATION
            ]
            if fast_requests and len(self.research_requests) != 1:
                raise ValueError("FAST_ACTIVATION_MUST_BE_SOLE_REQUEST")
            fallback_requests = [
                request
                for request in self.research_requests
                if request.phase is ResearchPhase.FALLBACK_COMPARISON
            ]
            if fallback_requests and (
                len(fallback_requests) != len(self.research_requests)
                or {request.fallback_family for request in fallback_requests}
                != REQUIRED_OPTION_FALLBACK_FAMILIES
            ):
                raise ValueError("OPTION_FALLBACK_FAMILY_COVERAGE_REQUIRED")
            if (
                self.decision is not None
                or self.proposal is not None
                or self.position_action is not None
                or self.open_order_action is not None
            ):
                raise ValueError("RESEARCH mode cannot contain a final decision")
        else:
            if self.research_requests:
                raise ValueError("FINAL mode cannot contain research requests")
            if self.decision is None:
                raise ValueError("FINAL mode requires decision")
            if (
                self.decision == TraderDecision.CANCEL_ORDER
                and self.continuity_plan is not None
            ):
                raise ValueError("CANCEL_ORDER cannot create continuity authority")
            if self.decision == TraderDecision.PROPOSE_TRADE:
                if (
                    self.proposal is None
                    or self.position_action is not None
                    or self.open_order_action is not None
                ):
                    raise ValueError("PROPOSE_TRADE requires proposal only")
                if (
                    self.continuity_plan is not None
                    and self.continuity_plan.order_binding.binding_type
                    == OrderBindingType.NEW_PROPOSAL
                ):
                    proposal_sha256 = sha256_json(self.proposal)
                    binding = self.continuity_plan.order_binding
                    if (
                        binding.proposal_sha256 != proposal_sha256
                        or binding.original_intent_sha256 != proposal_sha256
                    ):
                        raise ValueError(
                            "NEW_PROPOSAL proposal_sha256 and "
                            "original_intent_sha256 must equal canonical proposal "
                            f"SHA-256 {proposal_sha256}"
                        )
            elif self.decision in {TraderDecision.REDUCE_POSITION, TraderDecision.CLOSE_POSITION}:
                if (
                    self.position_action is None
                    or self.proposal is not None
                    or self.open_order_action is not None
                ):
                    raise ValueError("position-management decision requires position_action only")
            elif self.decision == TraderDecision.CANCEL_ORDER:
                if (
                    self.open_order_action is None
                    or self.proposal is not None
                    or self.position_action is not None
                    or self.open_order_action.new_total_quantity is not None
                    or self.open_order_action.new_limit_price is not None
                    or self.open_order_action.new_tif is not None
                    or self.open_order_action.new_good_till_date_utc is not None
                ):
                    raise ValueError("CANCEL_ORDER requires an unmodified open_order_action only")
            elif self.decision == TraderDecision.MODIFY_ORDER:
                if (
                    self.open_order_action is None
                    or self.proposal is not None
                    or self.position_action is not None
                    or (
                        self.open_order_action.new_total_quantity is None
                        and self.open_order_action.new_limit_price is None
                        and self.open_order_action.new_tif is None
                    )
                ):
                    raise ValueError("MODIFY_ORDER requires an effective open_order_action only")
            elif (
                self.proposal is not None
                or self.position_action is not None
                or self.open_order_action is not None
            ):
                raise ValueError("trade payload not allowed for this decision")
        return self


class CanaryDiscoveryTurn(BaseModel, frozen=True):
    """Dedicated read-only turn; it has no broker-execution payload."""

    model_config = ConfigDict(extra="forbid")

    mode: AutonomousTurnMode
    research_requests: list[ResearchRequest] = Field(
        default_factory=list, max_length=16
    )
    decision: Literal["CANDIDATE", "NO_CANDIDATE"] | None = None
    proposal: CanaryCandidateProposal | None = None
    reasoning_summary: str = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_mode(self) -> "CanaryDiscoveryTurn":
        if self.mode is AutonomousTurnMode.RESEARCH:
            if not self.research_requests or self.decision is not None or self.proposal is not None:
                raise ValueError("canary RESEARCH turn requires only research requests")
            return self
        if self.research_requests or self.decision is None:
            raise ValueError("canary FINAL turn requires a decision and no research requests")
        if (self.decision == "CANDIDATE") != (self.proposal is not None):
            raise ValueError("canary decision/proposal mismatch")
        return self


PAPER_SELECTION_POLICY = "REQUIRE_BEST_EXECUTABLE_PAPER_V1"
_PAPER_PRE_ENTRY_BLOCK_REASONS = frozenset({
    "EXECUTION_INTEGRITY_CONTRACT_DEADLOCK",
    "FINAL_TURN_RESEARCH_PROHIBITED",
    "EXACT_BROKER_FEASIBILITY_NOT_COMPLETED",
    "RESEARCH_ROUND_LIMIT_REACHED",
})


def _paper_selection_sleeves(bundle: TraderInputBundle) -> tuple[CapitalSleeve, ...]:
    """Read the host's rollout marker and entry gates, never the model's availability."""
    portfolio = bundle.multi_sleeve_portfolio or {}
    if (
        not bundle.multi_sleeve_v4_active
        or portfolio.get("paper_selection_policy") != PAPER_SELECTION_POLICY
        or bundle.execution_realism_version != "IBKR_PAPER_WHATIF_AND_PAPER_EXECUTION_V1"
        or bundle.physical_canary_directive is not None
        or bundle.kill_switch_state != "KILL_SWITCH_CLEAR"
        or bundle.reconciliation_receipt.get("status") != "PASS"
    ):
        return ()
    entries = portfolio.get("entry_eligibility") or {}
    return tuple(
        sleeve for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE)
        if (entry := entries.get(sleeve.value))
        and entry.get("status") == "PASS"
        and entry.get("eligible_family_sha256")
    )


def _scoped_comparison_final(
    bundle: TraderInputBundle, history: Sequence[Mapping[str, Any]],
    phase: DecisionPhaseContext, final_required: bool,
) -> bool:
    if not final_required or not _is_scoped_canary_entry(bundle) or phase.phase is not ResearchPhase.DISCOVERY:
        return False
    verified = {
        (item["payload"].get("data") or {}).get("host_verified_fallback_family")
        for item in history if item.get("type") == "research_result"
    }
    return REQUIRED_OPTION_FALLBACK_FAMILIES.issubset(verified)


def _scoped_entry_probe(
    bundle: TraderInputBundle, history: Sequence[Mapping[str, Any]], phase: DecisionPhaseContext,
) -> AutonomousTradeProposal | None:
    directive = bundle.physical_canary_directive or {}
    if (phase.phase is not ResearchPhase.FAST_ACTIVATION or not phase.trigger_request_id
            or not _is_scoped_canary_entry(bundle)):
        return None
    matches = [entry["payload"] for entry in history if entry.get("type") == "research_result"
               and isinstance(entry.get("payload"), Mapping)
               and entry["payload"].get("request_id") == phase.trigger_request_id]
    if len(matches) != 1:
        return None
    result = matches[0]
    facts = result.get("data")
    if (result.get("success") is not True or result.get("tool") != "BROKER_FEASIBILITY"
            or not isinstance(facts, Mapping) or facts.get("broker_whatif_reached") is not True
            or facts.get("paper_only") is not True or facts.get("continuity_proposal_sha256") != phase.proposal_sha256):
        return None
    try:
        proposal = AutonomousTradeProposal.model_validate(facts.get("validated_proposal"))
    except ValidationError:
        return None
    if proposal.capital_sleeve != directive.get("capital_sleeve") or sha256_json(proposal) != phase.proposal_sha256:
        return None
    return proposal


_SCOPED_PRIOR_GAP_DEFINITION_FIELDS = (
    "required_information", "instrument_scope", "timeframe", "history_depth", "resolution",
    "freshness_requirement", "expected_source", "retry_trigger",
)


def _scoped_prior_gaps(policy: Mapping[str, Any], sleeve: str) -> dict[str, Mapping[str, Any]]:
    obligations = (policy.get("prior_information_obligations") or {}).get("sleeves") or {}
    return {
        gap["gap_id"]: gap for gap in (obligations.get(sleeve) or {}).get("unresolved_gaps", ())
        if isinstance(gap, Mapping) and isinstance(gap.get("gap_id"), str)
    }


def _scoped_deferrable_gap_ids(
    prior: Mapping[str, Mapping[str, Any]], projected: Mapping[str, Any], sleeve: str, entry: Mapping[str, Any],
) -> set[str]:
    def entry_trigger_fired(trigger: str) -> bool:
        return entry.get("status") == "PASS" and bool(
            re.match(rf"^\s*{re.escape(sleeve)}\s+changes?\s+to\s+PASS\b", trigger, re.I)
        )

    return {
        gap_id for gap_id, gap in prior.items()
        if gap.get("classification") == "TEMPORARILY_UNAVAILABLE"
        and isinstance(gap.get("retry_trigger"), str) and gap["retry_trigger"].strip()
        and (projected.get(gap_id) or {}).get("deferral_eligible", True)
        and not (projected.get(gap_id) or {}).get("retry_trigger_fired")
        and not entry_trigger_fired(gap["retry_trigger"])
    }


def _expand_scoped_terminal_gaps(
    raw: dict[str, Any], bundle: TraderInputBundle, catalog: Mapping[str, Any], policy: Mapping[str, Any],
) -> None:
    """Expand only verified prior definitions and keep the model's choices for host validation."""
    accountability = raw.get("economic_accountability")
    if not isinstance(accountability, dict) or not isinstance(accountability.get("sleeves"), list):
        return  # The ordinary output validator reports any malformed assessment.
    entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
    contracts = catalog["assessment_contract"]["sleeves"]
    for row in accountability["sleeves"]:
        if not isinstance(row, dict) or not isinstance(row.get("capital_sleeve"), str):
            continue
        sleeve = row["capital_sleeve"]
        projection = contracts.get(sleeve)
        if projection is None:
            continue
        prior = _scoped_prior_gaps(policy, sleeve)
        verified = projection["prior_gaps"]
        gaps = row.get("information_gaps", [])
        if not isinstance(gaps, list):
            raise ValueError(f"SCOPED_CANARY_GAP_LIST_INVALID:{sleeve}")
        if row.get("decision_scope") in {"INCOMPLETE_SEARCH", "SESSION_UNAVAILABLE"} and not gaps:
            raise ValueError(f"SCOPED_CANARY_GAP_REQUIRED_FOR_SCOPE:{sleeve}")
        for gap in gaps:
            if not isinstance(gap, dict) or not isinstance(gap.get("gap_id"), str):
                raise ValueError(f"SCOPED_CANARY_GAP_TOKEN_INVALID:{sleeve}")
            gap_id = gap["gap_id"]
            kind = gap.pop("gap_kind", None)
            if gap_id in prior:
                if kind != "PRIOR" or any(key in gap for key in _SCOPED_PRIOR_GAP_DEFINITION_FIELDS):
                    raise ValueError(f"SCOPED_CANARY_GAP_DEFINITION_IMMUTABLE:{sleeve}:{gap_id}")
                definition = prior[gap_id]
                if gap_id not in verified or not all(
                    isinstance(definition.get(key), str) and definition[key].strip()
                    for key in _SCOPED_PRIOR_GAP_DEFINITION_FIELDS
                ):
                    raise ValueError(f"SCOPED_CANARY_GAP_TOKEN_INVALID:{sleeve}:{gap_id}")
                allowed = verified[gap_id]["acquisition_attempt_refs"]
                gap.update({key: definition[key] for key in _SCOPED_PRIOR_GAP_DEFINITION_FIELDS})
            elif kind == "NEW":
                prefix = projection.get("new_gap_id_prefix")
                if prefix and (not gap_id.startswith(prefix) or len(gap_id) == len(prefix)):
                    raise ValueError(f"SCOPED_CANARY_NEW_GAP_ID_INVALID:{sleeve}:{gap_id}")
                allowed = projection["attempt_codes"]
            else:
                raise ValueError(f"SCOPED_CANARY_GAP_TOKEN_INVALID:{sleeve}:{gap_id}")
            refs = gap.get("acquisition_attempt_refs", [])
            if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in allowed for ref in refs):
                raise ValueError(f"SCOPED_CANARY_GAP_ATTEMPT_UNSUPPORTED:{sleeve}:{gap_id}")

        deferrable = _scoped_deferrable_gap_ids(prior, verified, sleeve, entries.get(sleeve) or {})
        for gap in row.get("deferred_information_gaps") or ():
            if isinstance(gap, dict) and isinstance(gap.get("gap_id"), str) and gap["gap_id"] not in deferrable:
                raise ValueError(f"SCOPED_CANARY_GAP_DEFERRAL_UNSUPPORTED:{sleeve}:{gap['gap_id']}")
        for gap in row.get("resolved_information_gaps") or ():
            if not isinstance(gap, dict) or not isinstance(gap.get("gap_id"), str):
                continue
            item = verified.get(gap["gap_id"]) or {}
            refs = gap.get("resolution_evidence_refs")
            if (not item.get("complete_resolution_possible") or not isinstance(refs, list)
                    or any(ref not in item["resolution_component_refs"] for ref in refs)):
                raise ValueError(f"SCOPED_CANARY_GAP_RESOLUTION_UNSUPPORTED:{sleeve}:{gap['gap_id']}")


def _bind_exact_paper_facts(
    raw: dict[str, Any],
    request: InvocationRequest,
    history: Sequence[Mapping[str, Any]],
    phase: DecisionPhaseContext,
) -> None:
    """Fill omitted host fields; keep conflicting values for the revalidator."""
    if raw.get("mode") != "FINAL" or raw.get("decision") != "PROPOSE_TRADE":
        return
    if phase.phase is not ResearchPhase.FAST_ACTIVATION or not phase.trigger_request_id:
        return
    try:
        proposal = AutonomousTradeProposal.model_validate(raw.get("proposal"))
    except ValidationError:
        return
    digest = sha256_json(proposal)
    if phase.proposal_sha256 != digest:
        return

    results = []
    for entry in history:
        payload = entry.get("payload")
        if (
            entry.get("type") == "research_result" and isinstance(payload, Mapping)
            and payload.get("request_id") == phase.trigger_request_id
        ):
            results.append(payload)
    if len(results) != 1:
        return
    (result,) = results
    facts = result.get("data")
    if (
        result.get("tool") != ResearchTool.BROKER_FEASIBILITY.value or result.get("success") is not True
        or not isinstance(facts, Mapping) or facts.get("continuity_proposal_sha256") != digest
    ):
        return
    try:
        validated = AutonomousTradeProposal.model_validate(facts.get("validated_proposal"))
    except ValidationError:
        return
    if sha256_json(validated) != digest:
        return

    accountability = raw.get("economic_accountability")
    if isinstance(accountability, dict) and proposal.capital_sleeve:
        sleeves = accountability.get("sleeves")
        for sleeve in sleeves if isinstance(sleeves, list) else ():
            if not isinstance(sleeve, dict) or sleeve.get("capital_sleeve") != proposal.capital_sleeve.value:
                continue
            rows = sleeve.get("strongest_alternatives_examined")
            for row in rows if isinstance(rows, list) else ():
                if (
                    isinstance(row, dict) and row.get("disposition") == "SELECTED_FOR_PAPER"
                    and row.get("proposal_sha256") is None
                    and all(
                        isinstance(row.get(key), str)
                        and row[key].strip().upper() == getattr(proposal, key).strip().upper()
                        for key in ("symbol", "sec_type", "direction", "method_family")
                    )
                ):
                    row["proposal_sha256"] = digest

    plan = raw.get("continuity_plan")
    if not isinstance(plan, dict) or plan.get("schema") != "CODEX_ORDER_CONTINUITY_PLAN_V4":
        return
    binding = plan.get("order_binding")
    host_identity = facts.get("continuity_host_bindings")
    host_v4 = facts.get("continuity_v4_host_bindings")
    if (
        not isinstance(binding, dict) or binding.get("binding_type") != "NEW_PROPOSAL"
        or not isinstance(host_identity, Mapping) or not isinstance(host_v4, Mapping)
    ):
        return
    for key in (
        "capital_sleeve", "canonical_contract_sha256", "ownership_group_sha256",
        "product_family_sha256", "position_identity_sha256",
        "sleeve_authority_sha256", "ownership_projection_sha256",
    ):
        if plan.get(key) is None and host_v4.get(key) is not None:
            plan[key] = host_v4[key]
    order_facts = {
        "order_ref": f"{EXPERIMENT_ORDER_PREFIX}-a-{request.decision_cycle_id[-12:]}",
        "proposal_sha256": digest,
        "original_intent_sha256": digest,
        **{
            key: host_identity.get(key) for key in
            ("account_identity_sha256", "contract_identity_sha256", "execution_client_id")
        },
    }
    for key, value in order_facts.items():
        if binding.get(key) is None and value is not None:
            binding[key] = value


def _paper_selection_hard_block(
    turn: AutonomousTurn,
    history: Sequence[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Only a failed host exact-candidate probe can substantiate a blocked turn."""
    if (
        turn.decision is not TraderDecision.NO_TRADE or turn.continuity_plan is not None
        or not turn.paper_blocked_request_id or not turn.reasoning_summary.strip()
    ):
        return None
    phases = list(history)
    for index in range(len(phases) - 1, -1, -1):
        item = phases[index]
        payload = item.get("payload")
        if (
            item.get("type") != "research_result" or not isinstance(payload, dict)
            or payload.get("request_id") != turn.paper_blocked_request_id
            or payload.get("tool") != ResearchTool.BROKER_FEASIBILITY.value
        ):
            continue
        before = decision_phase_from_history(phases[:index])
        if (
            before.trigger_request_id != turn.paper_blocked_request_id
            or before.proposal_sha256 is None or payload.get("success") is not False
        ):
            return None
        # A later candidate takes priority over an earlier failed probe.
        later_results = [
            entry.get("payload") for entry in phases[index + 1:]
            if entry.get("type") == "research_result"
        ]
        if any(
            isinstance(result, dict)
            and result.get("tool") == ResearchTool.BROKER_FEASIBILITY.value
            for result in later_results
        ):
            return None
        return {
            "request_id": turn.paper_blocked_request_id,
            "proposal_sha256": before.proposal_sha256,
            "broker_failure": payload,
        }
    return None


def _canary_methodology_preparation(
    bundle: TraderInputBundle, history: Sequence[Mapping[str, Any]], policy: Mapping[str, Any],
) -> dict[str, Any] | None:
    directive = bundle.physical_canary_directive or {}
    if (
        directive.get("state") != "REQUESTED" or directive.get("purpose") != "TECHNICAL_E2E_VALIDATION"
        or directive.get("management_only", False) is not False
        or policy.get("status") != "ACTIVE" or not policy.get("adaptation_required")
    ):
        return None

    # The final assessment covers every available sleeve, including the non-target sleeve.
    eligibility = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
    scoped = policy.get("adaptation_required_sleeves")
    required = [
        sleeve.value for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE)
        if (eligibility.get(sleeve.value) or {}).get("status") == "PASS"
        and (not isinstance(scoped, list) or sleeve.value in scoped)
    ]
    if not required:
        return None
    revisions = [
        row for row in paper_evidence_catalog(history, bundle, policy)["verified_methodology_revisions"]
        if row["capital_sleeve"] in required
    ]
    ready = {row["capital_sleeve"] for row in revisions}
    return {
        "required_sleeves": required,
        "pending_sleeves": [name for name in required if name not in ready],
        "verified_methodology_revisions": revisions,
        "registered_parents": latest_registered_method_versions(policy.get("method_definitions"), required),
        "observed_definitions": [
            {
                "capital_sleeve": item["definition"]["capital_sleeve"],
                "method_id": item["definition"]["method_id"],
                "version": item["definition"]["version"],
                "path": item["path"],
                "definition_sha256": item["definition_sha256"],
            }
            for item in observed_method_artifacts(history)
            if item["definition"]["capital_sleeve"] in required
        ],
    }


def _validate_paper_selection(
    turn: AutonomousTurn, bundle: TraderInputBundle,
    history: Sequence[Mapping[str, Any]] = (),
    feedback_policy: Mapping[str, Any] | None = None,
) -> str | None:
    eligible = _paper_selection_sleeves(bundle)
    if not eligible:
        if bundle.physical_canary_directive and any(
            probe.phase is ResearchPhase.FAST_ACTIVATION for probe in turn.research_requests
        ):
            preparation = _canary_methodology_preparation(bundle, history, feedback_policy or {})
            if preparation and preparation["pending_sleeves"]:
                return "ECONOMIC_FEEDBACK_ADAPTATION_REVISION_REQUIRED"
        return None
    if turn.mode is AutonomousTurnMode.RESEARCH:
        # Activation freezes the complete proposal hash, including its method version.
        for probe in turn.research_requests:
            if probe.phase is ResearchPhase.FAST_ACTIVATION:
                candidate = _validated_activation_proposal(probe.arguments)
                error = proposal_method_version_error(
                    candidate, (feedback_policy or {}).get("method_definitions"),
                )
                if error:
                    return error
        return None
    if turn.paper_blocked_request_id is not None:
        return (
            None if _paper_selection_hard_block(turn, history) is not None
            else "PAPER_SELECTION_HARD_BLOCK_EVIDENCE_REQUIRED"
        )
    if turn.decision is TraderDecision.PAUSE_FOR_REVIEW:
        if _PAPER_PRE_ENTRY_BLOCK_REASONS.intersection(turn.reason_codes):
            return "PAPER_SELECTION_ACTIVATION_NOT_COMPLETED"
        return (
            None if "PAPER_EMERGENCY_SAFETY_PAUSE" in turn.reason_codes
            and turn.reasoning_summary.strip()
            else "PAPER_SELECTION_SAFETY_PAUSE_REASON_REQUIRED"
        )
    if turn.decision in {TraderDecision.NO_TRADE, TraderDecision.MONITOR_POSITION}:
        if (
            turn.decision is TraderDecision.NO_TRADE
            and turn.continuity_plan is not None
            and turn.continuity_plan.order_binding.binding_type is OrderBindingType.EXISTING_ORDER
        ):
            # The provider and loop independently validate provenance and the owned order.
            return None
        return "PAPER_CYCLE_ACTION_REQUIRED"
    # Candidate-specific position and order management retains its own gates.
    if turn.decision is not TraderDecision.PROPOSE_TRADE:
        return None
    accountability = turn.economic_accountability
    if accountability is None:
        return "ECONOMIC_ACCOUNTABILITY_REQUIRED"
    winners = [
        (sleeve, row)
        for sleeve in accountability.sleeves
        for row in sleeve.strongest_alternatives_examined
        if row.disposition.strip().upper() == "SELECTED_FOR_PAPER"
    ]
    if len(winners) != 1:
        return "PAPER_SELECTION_UNIQUE_WINNER_REQUIRED"
    sleeve, row = winners[0]
    proposal = turn.proposal
    if (
        proposal is None
        or sleeve.capital_sleeve not in eligible
        or sleeve.availability != "AVAILABLE"
        or sleeve.capital_sleeve != proposal.capital_sleeve
        or row.symbol.strip().upper() != proposal.symbol.strip().upper()
        or row.sec_type.strip().upper() != proposal.sec_type.strip().upper()
        or row.method_family.strip().upper() != proposal.method_family.strip().upper()
    ):
        return "PAPER_SELECTION_PROPOSAL_MISMATCH"
    if (
        row.direction != proposal.direction.strip().upper()
        or row.direction == "UNKNOWN"
        or row.proposal_sha256 != sha256_json(proposal)
    ):
        return "PAPER_SELECTION_PROPOSAL_MISMATCH"
    if (
        not (any(item.strip() for item in proposal.alternatives_considered)
             or (row.only_one_variant_reason or "").strip())
        or not row.reason.strip()
        or not turn.reasoning_summary.strip()
        or not accountability.aggregate_assessment.strip()
    ):
        return "PAPER_SELECTION_COMPARATIVE_RATIONALE_REQUIRED"
    return None


def validate_multi_sleeve_payload(
    bundle: TraderInputBundle,
    payload: AutonomousTradeProposal | AutonomousPositionAction | AutonomousOpenOrderAction | None,
) -> str | None:
    if not bundle.multi_sleeve_v4_active or payload is None:
        return None
    if payload.capital_sleeve is None:
        return "V4_SLEEVE_BINDING_REQUIRED"
    physical_canary = bundle.physical_canary_directive or {}
    target_sleeve = physical_canary.get("capital_sleeve")
    if target_sleeve and payload.capital_sleeve.value != str(target_sleeve):
        return "PHYSICAL_CANARY_SLEEVE_MISMATCH"
    if physical_canary.get("management_only") is False and not isinstance(payload, AutonomousTradeProposal):
        return "PHYSICAL_CANARY_ENTRY_ONLY"
    if physical_canary.get("management_only"):
        if isinstance(payload, AutonomousTradeProposal):
            return "PHYSICAL_CANARY_MANAGEMENT_ONLY"
        if payload.contract_id != physical_canary.get("managed_contract_id"):
            return "PHYSICAL_CANARY_CONTRACT_MISMATCH"
    if payload.product_family_sha256 is None:
        return "V4_PRODUCT_FAMILY_BINDING_REQUIRED"
    portfolio = bundle.multi_sleeve_portfolio or {}
    if isinstance(payload, AutonomousTradeProposal):
        eligibility = (portfolio.get("entry_eligibility") or {}).get(
            payload.capital_sleeve.value
        )
        if not isinstance(eligibility, dict):
            return "V4_ENTRY_ELIGIBILITY_REQUIRED"
        if eligibility.get("status") != "PASS":
            return "SLEEVE_ENTRY_NOT_ELIGIBLE"
        if payload.product_family_sha256 not in set(
            eligibility.get("eligible_family_sha256") or ()
        ):
            return "PRODUCT_FAMILY_NOT_CURRENTLY_ELIGIBLE"
    if isinstance(payload, (AutonomousPositionAction, AutonomousOpenOrderAction)):
        contract_id = payload.contract_id
        ownership = bundle.contract_ownership_snapshot or {}
        durable = (ownership.get("contract_sleeves") or {}).get(str(contract_id))
        if durable is None:
            return "DURABLE_OWNERSHIP_REQUIRED"
        if durable != payload.capital_sleeve.value:
            return "DURABLE_OWNERSHIP_SLEEVE_MISMATCH"
    return None


def capital_equity_for_sleeve(
    bundle: TraderInputBundle,
    sleeve: CapitalSleeve | None,
) -> Decimal:
    """Return the only equity that may authorize the selected payload."""

    if bundle.multi_sleeve_v4_active:
        if sleeve is None:
            raise ValueError("V4_SLEEVE_BINDING_REQUIRED")
        key = {
            CapitalSleeve.REGULAR_SLEEVE: "regular",
            CapitalSleeve.CONTINUOUS_SLEEVE: "continuous",
        }[sleeve]
        portfolio = bundle.multi_sleeve_portfolio or {}
        sleeves = portfolio.get("sleeves") or {}
        sleeve_state = sleeves.get(key) or {}
        if (
            sleeve is CapitalSleeve.CONTINUOUS_SLEEVE
            and not sleeve_state
        ):
            sleeve_state = sleeves.get("extended") or {}
        raw = sleeve_state.get("equity_usd")
        if raw is None:
            raise ValueError(
                "SLEEVE_FRESH_VALUATION_REQUIRED" if sleeve_state else "V4_SLEEVE_EQUITY_REQUIRED"
            )
    else:
        raw = bundle.experiment_subledger_snapshot.get("equity")
        if raw is None:
            raise ValueError("experiment subledger equity is required")
    equity = Decimal(str(raw))
    if not equity.is_finite() or equity <= 0:
        raise ValueError("experimental equity must be positive")
    return equity


class ProposalValidation(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    reason_codes: tuple[str, ...]
    broker_evidence: dict[str, Any] = Field(default_factory=dict)


class ResearchToolbox(Protocol):
    def manifest(self) -> list[dict[str, Any]]: ...
    def execute(self, request: ResearchRequest, bundle: TraderInputBundle) -> ResearchResult: ...
    def validate_proposal(
        self, proposal: AutonomousTradeProposal, bundle: TraderInputBundle
    ) -> ProposalValidation: ...
    def validate_position_action(
        self,
        action: AutonomousPositionAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
    ) -> ProposalValidation: ...
    def validate_open_order_action(
        self,
        action: AutonomousOpenOrderAction,
        bundle: TraderInputBundle,
        decision: TraderDecision,
    ) -> ProposalValidation: ...


class AutonomousModelProvider(Protocol):
    def next_turn(
        self,
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
    ) -> AutonomousTurn: ...


class CanaryCandidateModelProvider(Protocol):
    def next_canary_candidate(
        self,
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
    ) -> CanaryDiscoveryTurn: ...


class ProviderOutputContractError(RuntimeError):
    """The provider exhausted semantic repairs for an invalid output contract."""


def _record_provider_turn(method):
    @wraps(method)
    def recorded(self, request, bundle, history, toolbox_manifest):
        self.last_attempt_receipts = []
        self._pending_attempt_receipt = None
        self.last_failure_code = None
        self.last_failure_detail = None
        self._recording_round_index = 1 + sum(
            item.get("type") == "model_turn" for item in history if isinstance(item, dict)
        )
        try:
            result = method(self, request, bundle, history, toolbox_manifest)
        except BaseException as exc:
            self._flush_attempt_receipt(error_type=type(exc).__name__)
            raise
        self._flush_attempt_receipt(validated=self.last_failure_code is None)
        return result
    return recorded


class CodexAutonomousCLIProvider:
    """Codex decision provider for host-mediated autonomous research.

    Codex chooses which research tools to invoke. The host executes only the
    requested read-only tools and feeds the results back on the next turn.
    This keeps broker credentials and execution authority outside the model
    while leaving symbol, instrument, strategy, timeframe and sizing choices
    to Codex.
    """

    is_real_codex_provider = True

    NATIVE_TOOL_TYPES = frozenset({"web_search", "command_execution", "mcp_tool_call", "file_change"})

    def __init__(
        self,
        *,
        runner: Any = subprocess.run,
        codex_executable: str | None = None,
        retry_sleep: Any = time.sleep,
        owner_model_attestation_exception_sha256: str | None = None,
        deduplicate_context: bool = True,
    ):
        if owner_model_attestation_exception_sha256 is not None and (
            len(owner_model_attestation_exception_sha256) != 64
            or any(
                character not in "0123456789abcdef"
                for character in owner_model_attestation_exception_sha256
            )
        ):
            raise ValueError("MODEL_ATTESTATION_EXCEPTION_SHA256_INVALID")
        self._uses_default_runner = runner is subprocess.run
        self.runner = _run_codex_process if self._uses_default_runner else runner
        self.codex_executable = codex_executable
        self.retry_sleep = retry_sleep
        self.owner_model_attestation_exception_sha256 = (
            owner_model_attestation_exception_sha256
        )
        self.last_failure_code: str | None = None
        self.last_failure_detail: str | None = None
        self.last_native_tool_events: list[dict[str, Any]] = []
        self.last_model_attestation_mode = "SERVER_REPORTED"
        self._first_process_bootstrap: dict[str, Any] | None = None
        self._turn_timeout_budget_seconds: int | None = None
        self._final_turn_required = False
        self._paper_activation_only = False
        self.deduplicate_context = deduplicate_context
        self.attempt_observer: Callable[[dict[str, Any]], None] | None = None
        self.attempt_start_observer: Callable[[dict[str, Any]], None] | None = None
        self.learning_budget_refresher: Callable[[], None] | None = None
        self.last_attempt_receipts: list[dict[str, Any]] = []
        self._pending_attempt_receipt: dict[str, Any] | None = None
        self._recording_round_index = 1

    def _flush_attempt_receipt(self, *, validated: bool = False, error_type: str | None = None) -> None:
        receipt = self._pending_attempt_receipt
        if receipt is None:
            return
        self._pending_attempt_receipt = None
        if receipt["outcome"] == "PROCESS_COMPLETED":
            receipt["outcome"] = "VALIDATED" if validated else "REJECTED"
        receipt["failure_code"] = self.last_failure_code
        receipt["error_type"] = error_type or receipt.get("error_type")
        self.last_attempt_receipts.append(copy.deepcopy(receipt))
        if self.attempt_observer is not None:
            self.attempt_observer(copy.deepcopy(receipt))

    def _record_rejection_rules(
        self, errors: Sequence[Mapping[str, Any]], *, output_model: type[BaseModel],
        host_contract: bool = False,
    ) -> None:
        receipt = self._pending_attempt_receipt
        if receipt is None:
            return
        rules: list[dict[str, str]] = []
        for error in errors:
            location = error["location"]
            field = location[0] if location and location[0] in output_model.model_fields else "output"
            # Contract reasons are host-generated. Their suffixes can contain
            # model-supplied evidence, so persist only the rule identifier.
            if host_contract:
                code = error["message"].partition(":")[0]
                if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", code):
                    code = error["type"]
            else:
                code = error["type"]
            rule = {"field": field, "code": code}
            if rule not in rules:
                rules.append(rule)
                if len(rules) == 16:
                    break
        receipt["rejection_rules"] = rules

    def _record_attempt_attestation(self, requested_model: str) -> None:
        if self._pending_attempt_receipt is not None:
            self._pending_attempt_receipt["model_attestation_mode"] = self.last_model_attestation_mode
            self._pending_attempt_receipt["actual_model"] = (
                requested_model if self.last_model_attestation_mode == "SERVER_REPORTED" else None
            )

    def _run_recorded_attempt(
        self, command: list[str], *, request: InvocationRequest, payload: dict[str, Any],
        phase: str, reasoning_effort: str, semantic_attempt: int, process_attempt: int,
        **kwargs: Any,
    ) -> subprocess.CompletedProcess:
        self._flush_attempt_receipt()
        if self.learning_budget_refresher is not None:
            self.learning_budget_refresher()
            # Refresh only supplied learning data. The existing prompt mandate
            # and instructions stay byte-identical, including on inner retries.
            learning = (getattr(self, "workspace_context", None) or {}).get("learning_evaluation")
            if isinstance(learning, dict):
                payload = copy.deepcopy(payload)
                payload.setdefault("workspace_context", {})["learning_evaluation"] = copy.deepcopy(learning)
                payload = _fit_provider_prompt(payload)
        output_path = Path(command[command.index("--output-last-message") + 1])
        output_path.unlink(missing_ok=True)
        encoded = canonical_bytes(payload)
        receipt = {
            "schema": "CODEX_PROVIDER_ATTEMPT_V1",
            "attempt_id": str(new_uuid7()), "invocation_id": request.invocation_id,
            "decision_cycle_id": request.decision_cycle_id,
            "round_index": self._recording_round_index,
            "learning_trial_ids": list(
                ((getattr(self, "workspace_context", None) or {}).get("learning_evaluation") or {}).get("active_trial_ids") or []
            ),
            "semantic_attempt": semantic_attempt, "process_attempt": process_attempt,
            "phase": phase, "requested_model": request.requested_model,
            "actual_model": None, "model_attestation_mode": "UNAVAILABLE",
            "reasoning_effort": reasoning_effort, "native_search_enabled": "--search" in command,
            "payload_bytes": len(encoded),
            "repair_bytes": len(canonical_bytes(payload["semantic_repair"])) if "semantic_repair" in payload else 0,
            "started_at_utc": utc_now(), "duration_seconds": 0.0,
            "return_code": None, "outcome": "PROCESS_ERROR", "error_type": None,
            "stdout_bytes": 0, "stderr_bytes": 0, "response_bytes": 0,
            "usage": extract_usage(None), "native_tool_event_count": 0,
        }
        if self.attempt_start_observer is not None:
            self.attempt_start_observer({**copy.deepcopy(receipt),
                "schema": "CODEX_PROVIDER_ATTEMPT_STARTED_V1", "outcome": "PROCESS_STARTED"})
        self._pending_attempt_receipt = receipt
        started = time.monotonic()
        stdout = stderr = None
        try:
            completed = self.runner(command, input=encoded.decode("utf-8"), **kwargs)
            stdout, stderr = completed.stdout, completed.stderr
            receipt["return_code"] = completed.returncode
            receipt["outcome"] = "PROCESS_COMPLETED" if completed.returncode == 0 else "PROCESS_FAILED"
            return completed
        except subprocess.TimeoutExpired as exc:
            stdout, stderr = exc.stdout, exc.stderr
            receipt["outcome"] = "TIMEOUT"
            receipt["error_type"] = type(exc).__name__
            raise
        finally:
            receipt["duration_seconds"] = max(0.0, time.monotonic() - started)
            receipt["usage"] = extract_usage(stdout)
            for name, value in (("stdout_bytes", stdout), ("stderr_bytes", stderr)):
                receipt[name] = len(value if isinstance(value, bytes) else (value or "").encode("utf-8"))
            if isinstance(stdout, str):
                receipt["native_tool_event_count"] = len(self._native_tool_events(stdout))
            if output_path.is_file():
                receipt["response_bytes"] = output_path.stat().st_size

    def set_turn_timeout_budget(self, timeout_seconds: int) -> None:
        if timeout_seconds <= 0:
            raise ValueError("turn timeout budget must be positive")
        self._turn_timeout_budget_seconds = int(timeout_seconds)

    def set_final_turn_required(self, required: bool) -> None:
        self._final_turn_required = bool(required)

    def set_paper_activation_only(self, required: bool) -> None:
        self._paper_activation_only = bool(required)

    def _turn_deadline(self, request: InvocationRequest) -> float:
        budget = min(
            request.timeout_seconds,
            self._turn_timeout_budget_seconds or request.timeout_seconds,
        )
        return time.monotonic() + budget

    @staticmethod
    def _remaining_turn_timeout(deadline_monotonic: float) -> float:
        remaining = deadline_monotonic - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Codex provider turn timed out")
        return remaining

    def _wait_before_retry(self, delay: float, deadline_monotonic: float) -> None:
        if self._remaining_turn_timeout(deadline_monotonic) <= delay:
            raise TimeoutError("Codex provider retry cannot fit remaining turn budget")
        self.retry_sleep(delay)

    def install_first_process_bootstrap(self, value: dict[str, Any]) -> None:
        if self._first_process_bootstrap is not None:
            raise RuntimeError("FIRST_PROCESS_BOOTSTRAP_ALREADY_INSTALLED")
        self._first_process_bootstrap = copy.deepcopy(value)

    def _take_first_process_bootstrap(self) -> dict[str, Any] | None:
        value = self._first_process_bootstrap
        self._first_process_bootstrap = None
        return value

    @_record_provider_turn
    def next_turn(
        self,
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
    ) -> AutonomousTurn:
        turn_deadline_monotonic = self._turn_deadline(request)
        decision_phase = decision_phase_from_history(
            history, require_full_fallback=not bool(_paper_selection_sleeves(bundle)),
        )
        flat_paper = bool(_paper_selection_sleeves(bundle)) and not bundle.positions_snapshot and not bundle.open_orders_snapshot
        exact_probe_only = self._paper_activation_only and flat_paper
        scoped_probe = _scoped_entry_probe(bundle, history, decision_phase)
        paper_final = scoped_probe is not None or (
            flat_paper and self._final_turn_required and decision_phase.trigger_request_id is not None
        )
        closed_regular = (
            _closed_regular_accountability(bundle, _economic_feedback_context(self))
            if paper_final and _paper_selection_sleeves(bundle) == (CapitalSleeve.CONTINUOUS_SLEEVE,)
            else None
        )
        comparison_research = _is_scoped_canary_entry(bundle) and decision_phase.phase is ResearchPhase.FALLBACK_COMPARISON
        comparison_final = _scoped_comparison_final(bundle, history, decision_phase, self._final_turn_required)
        scoped_terminal = scoped_probe is not None or comparison_final
        bounded_turn = exact_probe_only or paper_final or comparison_research or comparison_final
        with tempfile.TemporaryDirectory(prefix="codex-autonomous-trader-") as raw_dir:
            workdir = Path(raw_dir)
            schema_path = workdir / "autonomous_turn_schema.json"
            output_path = workdir / "autonomous_turn.json"
            schema = self.paper_exact_probe_schema() if exact_probe_only else self.strict_output_schema(
                paper_final=paper_final or comparison_final, continuous_only=closed_regular is not None,
            )
            if comparison_research:
                schema = self._comparison_request_schema(schema)
            if paper_final:
                version = decision_phase.method_version_sha256
                schema["$defs"]["AutonomousTradeProposal"]["properties"]["method_version_sha256"] = (
                    {"type": "null"} if version is None else {"type": "string", "enum": [version]}
                )
            if scoped_probe is not None:
                schema["properties"]["proposal"] = {"anyOf": [
                    {"type": "string", "enum": [decision_phase.proposal_sha256]}, {"type": "null"},
                ]}
                schema["properties"]["research_requests"]["maxItems"] = 0
            executable = self.codex_executable
            if executable is None:
                executable = (
                    _resolve_codex_executable()
                    if self._uses_default_runner
                    else "codex"
                )
            feedback_policy = _economic_feedback_context(self)
            base_payload = self._prompt_payload(
                request,
                bundle,
                history,
                toolbox_manifest,
                workspace_context=getattr(self, "workspace_context", None),
                first_process_bootstrap=self._take_first_process_bootstrap(),
                final_turn_required=self._final_turn_required,
                paper_activation_only=self._paper_activation_only,
                deduplicate_context=self.deduplicate_context,
                canary_feedback_policy=feedback_policy,
            )
            if scoped_terminal:
                self._constrain_scoped_final_schema(schema, bundle, base_payload["paper_evidence_catalog"], feedback_policy)
            schema_path.write_text(json.dumps(schema, sort_keys=True), encoding="utf-8")
            if closed_regular is not None:
                base_payload["output_contract"]["closed_regular_session"] = (
                    "Return only the CONTINUOUS_SLEEVE economic assessment in sleeves. "
                    "The host appends the closed REGULAR_SLEEVE record and carries every "
                    "outstanding regular obligation from the ledger. Assess the full continuous case."
                )
            repair_context: dict[str, Any] | None = None
            maximum_repairs = 1 if flat_paper or scoped_terminal or comparison_research else 2
            first_attempt_deadline = turn_deadline_monotonic
            if scoped_terminal or comparison_research:
                terminal_budget = self._remaining_turn_timeout(turn_deadline_monotonic)
                first_attempt_deadline -= min(
                    SCOPED_CANARY_TERMINAL_REPAIR_RESERVE_SECONDS, terminal_budget / 3,
                )
            evidence_repair_attempted = False
            for semantic_attempt in range(maximum_repairs + 1):
                # A repair corrects the existing response against existing evidence.
                repair = repair_context is not None
                effort = reasoning_effort_for_phase(
                    ResearchPhase.FAST_ACTIVATION if repair or bounded_turn else decision_phase.phase,
                    request.reasoning_effort,
                )
                command = [executable]
                if not repair and not bounded_turn and native_search_enabled_for_phase(decision_phase.phase):
                    command.append("--search")
                command.extend([
                    "exec", "--ephemeral", "--ignore-rules",
                    "--ignore-user-config", "--skip-git-repo-check",
                    "--sandbox", "read-only", "--json",
                    "--model", request.requested_model,
                    "-c", f'model_reasoning_effort="{effort}"',
                    "--output-schema", str(schema_path),
                    "--output-last-message", str(output_path), "-",
                ])
                payload = copy.deepcopy(base_payload)
                if repair_context is not None:
                    if scoped_probe is not None:
                        repair_context = {**repair_context, "instruction": _SCOPED_CANARY_TERMINAL_REPAIR}
                    preparation = (base_payload.get("technical_e2e_canary") or {}).get("methodology_preparation")
                    if (preparation and preparation["pending_sleeves"] and not self._final_turn_required
                            and decision_phase.phase is ResearchPhase.DISCOVERY):
                        repair_context = {**repair_context, "instruction": repair_context["instruction"] + (
                            " Discovery is still open. To obtain a missing methodology revision, return RESEARCH "
                            "with the next WORKSPACE requests in methodology_preparation. Reserve FAST_ACTIVATION "
                            "for the separate exact probe after the revisions are verified."
                        )}
                    payload["semantic_repair"] = repair_context
                    payload = _fit_provider_prompt(payload)
                completed = None
                attempt_deadline = first_attempt_deadline if semantic_attempt == 0 else turn_deadline_monotonic
                retry_delays = () if scoped_terminal or comparison_research else (1.0, 3.0)
                for attempt in range(len(retry_delays) + 1):
                    try:
                        completed = self._run_recorded_attempt(
                            command,
                            request=request, payload=payload,
                            phase=ResearchPhase.FAST_ACTIVATION.value if bounded_turn else decision_phase.phase.value,
                            reasoning_effort=effort,
                            semantic_attempt=semantic_attempt + 1, process_attempt=attempt + 1,
                            text=True,
                            capture_output=True,
                            timeout=self._remaining_turn_timeout(
                                attempt_deadline
                            ),
                            cwd=workdir,
                            env=self._sanitized_environment(),
                            check=False,
                        )
                    except subprocess.TimeoutExpired as exc:
                        self.last_failure_code = "TIMEOUT"
                        if (scoped_terminal or comparison_research) and semantic_attempt < maximum_repairs:
                            repair_context = {
                                "attempt": semantic_attempt + 1,
                                "maximum_attempts": maximum_repairs,
                                "instruction": "Complete the current output contract within the remaining time.",
                                "validation_errors": [{"type": "terminal_attempt_timeout",
                                                       "message": "The first attempt returned no usable final."}],
                            }
                            break
                        raise TimeoutError("autonomous Codex provider timed out") from exc
                    if completed.returncode == 0:
                        try:
                            if self.owner_model_attestation_exception_sha256 is None:
                                self._assert_effective_model(
                                    completed.stdout, request.requested_model
                                )
                                self.last_model_attestation_mode = "SERVER_REPORTED"
                            else:
                                self._assert_effective_model_with_owner_exception(
                                    completed.stdout, request.requested_model
                                )
                                self.last_model_attestation_mode = (
                                    "OWNER_EXCEPTION_REQUEST_PIN"
                                )
                        except RuntimeError as exc:
                            if str(exc).endswith(
                                (":invalid_jsonl", ":actual_model_missing")
                            ):
                                self.last_failure_code = (
                                    "ATTESTATION_PROTOCOL_INCOMPLETE"
                                    if self.owner_model_attestation_exception_sha256 is not None
                                    else "CODEX_PROVIDER_INVALID_JSONL"
                                )
                                if self.owner_model_attestation_exception_sha256 is None:
                                    raise
                                if attempt == len(retry_delays):
                                    raise
                                self._wait_before_retry(retry_delays[attempt], turn_deadline_monotonic)
                                continue
                            raise
                        self._record_attempt_attestation(request.requested_model)
                        break
                    self.last_failure_code = classify_provider_failure(
                        completed.stdout, completed.stderr, completed.returncode,
                    ) or f"RETURN_CODE_{completed.returncode}"
                    self.last_failure_detail = _provider_failure_detail(completed)
                    if (self.last_failure_code in PERSISTENT_PROVIDER_FAILURES
                            or completed.returncode != 1 or attempt == len(retry_delays)):
                        raise RuntimeError("AUTONOMOUS_CODEX_PROVIDER_FAILED")
                    self._wait_before_retry(retry_delays[attempt], turn_deadline_monotonic)
                if completed is None and (scoped_terminal or comparison_research) and repair_context is not None:
                    continue
                assert completed is not None
                self.last_native_tool_events = self._native_tool_events(completed.stdout)
                raw: Any = None
                scoped_wire_output: Any = None
                try:
                    raw = json.loads(output_path.read_text(encoding="utf-8"))
                    if scoped_terminal:
                        scoped_wire_output = copy.deepcopy(raw)
                        if not isinstance(raw, dict):
                            raise ValueError("SCOPED_CANARY_FINAL_OBJECT_REQUIRED")
                        _expand_scoped_terminal_gaps(raw, bundle, base_payload["paper_evidence_catalog"], feedback_policy)
                    if comparison_research:
                        if not isinstance(raw, dict) or set(raw) != set(schema["properties"]) or raw.get("mode") != "RESEARCH":
                            raise ValueError("OPTION_FALLBACK_RESEARCH_TURN_REQUIRED")
                    if exact_probe_only:
                        if not isinstance(raw, dict) or set(raw) != {
                            "research_request", "confidence", "reasoning_summary",
                        }:
                            raise ValueError("PAPER_SELECTION_EXACT_PROBE_REQUIRED")
                        raw = {
                            "mode": "RESEARCH", "research_requests": [raw["research_request"]],
                            "confidence": raw["confidence"], "reasoning_summary": raw["reasoning_summary"],
                        }
                    if isinstance(raw, dict):
                        raw.setdefault("economic_accountability", None)
                        if closed_regular is not None and isinstance(raw["economic_accountability"], dict):
                            rows = raw["economic_accountability"].get("sleeves")
                            if (not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)
                                    or rows[0].get("capital_sleeve") != "CONTINUOUS_SLEEVE"):
                                raise ValueError("CONTINUOUS_ASSESSMENT_REQUIRED_WITH_HOST_CLOSED_REGULAR")
                            rows.insert(0, closed_regular.model_dump(mode="json"))
                        if scoped_probe is not None and raw.get("proposal") is not None:
                            if raw["proposal"] != decision_phase.proposal_sha256 or raw.get("decision") != "PROPOSE_TRADE":
                                raise ValueError("SCOPED_CANARY_PROPOSAL_REFERENCE_INVALID")
                            raw["proposal"] = scoped_probe.model_dump(mode="json")
                        if paper_final:
                            _bind_exact_paper_facts(raw, request, history, decision_phase)
                        if exact_probe_only and not isinstance(raw["research_requests"][0], dict):
                            raise ValueError("PAPER_SELECTION_EXACT_PROBE_REQUIRED")
                    for item in raw.get("research_requests", []):
                        if isinstance(item, dict) and isinstance(
                            item.get("arguments"), str
                        ):
                            decoded_arguments = json.loads(item["arguments"])
                            if not isinstance(decoded_arguments, dict):
                                raise ValueError(
                                    "research request arguments must decode to an object"
                                )
                            item["arguments"] = decoded_arguments
                    turn = AutonomousTurn.model_validate(raw)
                except (OSError, json.JSONDecodeError, ValidationError, ValueError) as exc:
                    errors = self._semantic_validation_errors(exc)
                    self._record_rejection_rules(errors, output_model=AutonomousTurn)
                    self.last_failure_code = "OUTPUT_INVALID"
                    self.last_failure_detail = "; ".join(
                        error["message"] for error in errors
                    )[:2000]
                    if semantic_attempt == maximum_repairs:
                        raise RuntimeError("AUTONOMOUS_CODEX_OUTPUT_INVALID") from exc
                    repair_context = {
                        "attempt": semantic_attempt + 1,
                        "maximum_attempts": maximum_repairs,
                        "instruction": (
                            "Correct only the structural or semantic validation errors below. "
                            "Preserve your independent research and trading judgment. Return a "
                            "complete replacement object that satisfies the output contract."
                        ),
                        "invalid_output": scoped_wire_output if scoped_terminal else raw,
                        "validation_errors": errors,
                    }
                    continue
                if self._final_turn_required and turn.mode is AutonomousTurnMode.RESEARCH:
                    self._record_rejection_rules(
                        [{"location": ["mode"], "type": "final_turn_required"}],
                        output_model=AutonomousTurn,
                    )
                    self.last_failure_code = "FINAL_TURN_REQUIRED"
                    self.last_failure_detail = (
                        "The bounded research budget is exhausted; the model must emit FINAL."
                    )
                    if semantic_attempt == maximum_repairs:
                        raise RuntimeError("AUTONOMOUS_FINAL_TURN_REQUIRED")
                    repair_context = {
                        "attempt": semantic_attempt + 1,
                        "maximum_attempts": maximum_repairs,
                        "instruction": (
                            "Emit FINAL under the mandatory PAPER selection rule. Use existing evidence for the "
                            "best executable candidate or identify the exact hard block. Do not invent evidence."
                            if _paper_selection_sleeves(bundle) else
                            "The bounded research budget is exhausted. You must emit FINAL now "
                            "using only the evidence already present in research_history. Preserve "
                            "your independent trading judgment; choose a supported action or FINAL "
                            "NO_TRADE with complete economic accountability. Do not request more "
                            "research and do not invent evidence, candidates, or estimates."
                        ),
                        "invalid_output": scoped_wire_output if scoped_terminal else raw,
                        "validation_errors": [
                            {
                                "location": ["mode"],
                                "message": "Final bounded model turn cannot request more research.",
                                "type": "final_turn_required",
                            }
                        ],
                    }
                    continue
                continuity_error = AutonomousResearchLoop._validate_continuity_turn(
                    turn,
                    request=request,
                    bundle=bundle,
                )
                feedback_policy = _economic_feedback_context(self)
                turn = normalize_no_trade_gap_evidence(
                    turn, history=history, bundle=bundle, policy=feedback_policy
                )
                accountability_error = (
                    AutonomousResearchLoop._validate_economic_accountability_turn(
                        turn,
                        bundle=bundle,
                        history=history,
                        feedback_policy=feedback_policy,
                    )
                )
                if accountability_error is not None:
                    normalized_turn = downgrade_unsupported_no_trade_after_cost_claims(
                        turn,
                        history=history,
                        bundle=bundle,
                    )
                    if normalized_turn is not turn:
                        turn = normalized_turn
                        accountability_error = (
                            AutonomousResearchLoop._validate_economic_accountability_turn(
                                turn,
                                bundle=bundle,
                                history=history,
                                feedback_policy=feedback_policy,
                            )
                        )
                contract_errors = [
                    {"location": [location], "message": message, "type": error_type}
                    for location, message, error_type in (
                        ("continuity_plan", continuity_error, "continuity_contract"),
                        ("economic_accountability", accountability_error, "economic_accountability_contract"),
                    ) if message is not None
                ]
                if contract_errors:
                    self._record_rejection_rules(
                        contract_errors, output_model=AutonomousTurn, host_contract=True,
                    )
                    self.last_failure_code = (
                        "CONTINUITY_OUTPUT_INVALID" if continuity_error else "ECONOMIC_ACCOUNTABILITY_INVALID"
                    )
                    self.last_failure_detail = "; ".join(error["message"] for error in contract_errors)
                if (
                    continuity_error is None
                    and accountability_error is not None
                    and accountability_error.startswith(
                        "INFORMATION_QUALITY_EVIDENCE_REF_INVALID:"
                    )
                ):
                    if (
                        not evidence_repair_attempted
                        and semantic_attempt < maximum_repairs
                    ):
                        evidence_repair_attempted = True
                        repair_context = {
                            "attempt": semantic_attempt + 1,
                            "maximum_attempts": maximum_repairs,
                            "instruction": (
                                "Correct only the evidence-provenance contract error below. "
                                "Use request_ids present in the current research_history "
                                "or exact allowed bundle evidence_refs. Claims and resolutions "
                                "require supporting successful results. For acquisition_attempt_refs, "
                                "use only attempts matching the required data, instrument and sleeve, "
                                "including matching recorded failed attempts. Copy observed_failure_codes "
                                "from the cited tool outcome or relevant host gate. A skipped request "
                                "or the model's remaining time is not a tool outcome. "
                                "Do not invent or reuse a prior-cycle request_id. If the "
                                "current evidence does not support a claim, downgrade or "
                                "remove that claim without changing your independent trading "
                                "judgment. Return a complete replacement object."
                            ),
                            "invalid_output": scoped_wire_output if scoped_terminal else raw,
                            "validation_errors": [
                                {
                                    "location": ["economic_accountability"],
                                    "message": accountability_error,
                                    "type": "evidence_provenance_contract",
                                }
                            ],
                        }
                        continue
                    # Evidence provenance remains a host boundary. After the
                    # bounded repair, the outer loop persists an exact BLOCK.
                    return turn
                if contract_errors and semantic_attempt < maximum_repairs:
                    repair_context = {
                        "attempt": semantic_attempt + 1,
                        "maximum_attempts": maximum_repairs,
                        "instruction": (
                            "Correct the independent contract errors below together. Preserve "
                            "your independent research, proposal, and trading judgment. Copy "
                            "host provenance bindings exactly from continuity_contract. Do not "
                            "invent candidates or estimates. Return a complete replacement object."
                        ),
                        "invalid_output": scoped_wire_output if scoped_terminal else raw,
                        "validation_errors": contract_errors,
                    }
                    continue
                if accountability_error is not None:
                    raise ProviderOutputContractError(self.last_failure_detail)
                if not contract_errors:
                    self.last_failure_code = None
                    self.last_failure_detail = None
                return turn
            raise AssertionError("semantic repair loop exhausted unexpectedly")

    @_record_provider_turn
    def next_canary_candidate(
        self,
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
    ) -> CanaryDiscoveryTurn:
        """Run the same attested Codex provider in discovery-only mode."""

        turn_deadline_monotonic = self._turn_deadline(request)
        with tempfile.TemporaryDirectory(prefix="codex-canary-discovery-") as raw_dir:
            workdir = Path(raw_dir)
            schema_path = workdir / "canary_discovery_schema.json"
            output_path = workdir / "canary_discovery_turn.json"
            schema_path.write_text(
                json.dumps(self.canary_strict_output_schema(), sort_keys=True),
                encoding="utf-8",
            )
            executable = self.codex_executable
            if executable is None:
                executable = (
                    _resolve_codex_executable()
                    if self._uses_default_runner
                    else "codex"
                )
            command = [
                executable,
                "--search",
                "exec",
                "--ephemeral",
                "--ignore-rules",
                "--ignore-user-config",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--json",
                "--model",
                request.requested_model,
                "-c",
                f'model_reasoning_effort="{request.reasoning_effort.lower()}"',
                "--output-schema",
                str(schema_path),
                "--output-last-message",
                str(output_path),
                "-",
            ]
            base_payload = self._canary_prompt_payload(
                request, bundle, history, toolbox_manifest,
                deduplicate_context=self.deduplicate_context,
            )
            repair_context: dict[str, Any] | None = None
            maximum_repairs = 1
            for semantic_attempt in range(maximum_repairs + 1):
                payload = copy.deepcopy(base_payload)
                if repair_context is not None:
                    payload["semantic_repair"] = repair_context
                    payload = _fit_provider_prompt(payload)
                completed = None
                retry_delays = (1.0, 3.0)
                for attempt in range(len(retry_delays) + 1):
                    try:
                        completed = self._run_recorded_attempt(
                            command,
                            request=request, payload=payload, phase="CANARY_DISCOVERY",
                            reasoning_effort=request.reasoning_effort.lower(),
                            semantic_attempt=semantic_attempt + 1, process_attempt=attempt + 1,
                            text=True,
                            capture_output=True,
                            timeout=self._remaining_turn_timeout(
                                turn_deadline_monotonic
                            ),
                            cwd=workdir,
                            env=self._sanitized_environment(),
                            check=False,
                        )
                    except subprocess.TimeoutExpired as exc:
                        self.last_failure_code = "TIMEOUT"
                        raise TimeoutError(
                            "canary discovery Codex provider timed out"
                        ) from exc
                    if completed.returncode != 0:
                        self.last_failure_code = (
                            classify_provider_failure(
                                completed.stdout, completed.stderr, completed.returncode,
                            ) or f"RETURN_CODE_{completed.returncode}"
                        )
                        self.last_failure_detail = _provider_failure_detail(completed)
                        if (self.last_failure_code in PERSISTENT_PROVIDER_FAILURES
                                or completed.returncode != 1 or attempt == len(retry_delays)):
                            raise RuntimeError(
                                "CANARY_DISCOVERY_CODEX_PROVIDER_FAILED"
                            )
                        self._wait_before_retry(retry_delays[attempt], turn_deadline_monotonic)
                        continue
                    try:
                        if self.owner_model_attestation_exception_sha256 is None:
                            self._assert_effective_model(
                                completed.stdout, request.requested_model
                            )
                            self.last_model_attestation_mode = "SERVER_REPORTED"
                        else:
                            self._assert_effective_model_with_owner_exception(
                                completed.stdout, request.requested_model
                            )
                            self.last_model_attestation_mode = (
                                "OWNER_EXCEPTION_REQUEST_PIN"
                            )
                    except RuntimeError as exc:
                        if str(exc).endswith(
                            (":invalid_jsonl", ":actual_model_missing")
                        ):
                            self.last_failure_code = (
                                "ATTESTATION_PROTOCOL_INCOMPLETE"
                                if self.owner_model_attestation_exception_sha256
                                is not None
                                else "CODEX_PROVIDER_INVALID_JSONL"
                            )
                            if (
                                self.owner_model_attestation_exception_sha256
                                is not None
                                and attempt < len(retry_delays)
                            ):
                                self._wait_before_retry(retry_delays[attempt], turn_deadline_monotonic)
                                continue
                        raise
                    self._record_attempt_attestation(request.requested_model)
                    break
                assert completed is not None
                self.last_native_tool_events = self._native_tool_events(
                    completed.stdout
                )
                raw: Any = None
                try:
                    raw = json.loads(output_path.read_text(encoding="utf-8"))
                    for item in raw.get("research_requests", []):
                        if isinstance(item, dict) and isinstance(
                            item.get("arguments"), str
                        ):
                            decoded = json.loads(item["arguments"])
                            if not isinstance(decoded, dict):
                                raise ValueError(
                                    "research request arguments must decode to an object"
                                )
                            item["arguments"] = decoded
                    turn = CanaryDiscoveryTurn.model_validate(raw)
                except (
                    OSError,
                    json.JSONDecodeError,
                    ValidationError,
                    ValueError,
                ) as exc:
                    errors = self._semantic_validation_errors(exc)
                    self._record_rejection_rules(errors, output_model=CanaryDiscoveryTurn)
                    self.last_failure_code = "OUTPUT_INVALID"
                    self.last_failure_detail = "; ".join(
                        error["message"] for error in errors
                    )[:2000]
                    if semantic_attempt == maximum_repairs:
                        raise RuntimeError(
                            "CANARY_DISCOVERY_CODEX_OUTPUT_INVALID"
                        ) from exc
                    repair_context = {
                        "attempt": semantic_attempt + 1,
                        "maximum_attempts": maximum_repairs,
                        "instruction": (
                            "Correct only the structural or semantic validation errors "
                            "below. Preserve your independent candidate judgment and "
                            "all supported economics. Return a complete replacement "
                            "object satisfying the output contract; do not restart research."
                        ),
                        "invalid_output": raw,
                        "validation_errors": errors,
                    }
                    continue
                self.last_failure_code = None
                self.last_failure_detail = None
                return turn
            raise AssertionError("canary semantic repair loop exhausted unexpectedly")

    @staticmethod
    def _canary_prompt_payload(
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
        deduplicate_context: bool = False,
    ) -> dict[str, Any]:
        host_candidate_bindings = build_canary_candidate_bindings(request)
        payload = {
            "schema": "CODEX_CANARY_CANDIDATE_DISCOVERY_V1",
            "host_clock": {
                "utc_at_prompt_build": datetime.now(timezone.utc).isoformat().replace(
                    "+00:00", "Z"
                ),
                "candidate_temporal_instruction": (
                    "This is the fresh UTC clock at the start of THIS model turn, "
                    "not the older invocation time. For a CANDIDATE, author "
                    "created_at_utc at or after this instant, and choose a "
                    "justified expires_at_utc that allows time for host capability "
                    "checks, broker feasibility, authorization, execution, and "
                    "safe flat return. Do not backdate candidate creation or "
                    "reuse prior-round expiry timestamps. If that bounded window "
                    "cannot be justified, choose NO_CANDIDATE."
                ),
            },
            "mandate": {
                "objective": (
                    "Select an exact PAPER continuous-market canary candidate only "
                    "when its expected information value and bounded economics justify it."
                ),
                "technical_purpose": (
                    "Prove the current approved runtime's PAPER entry, fill, supervision, "
                    "flat return and reconciled total costs. Without this current proof, "
                    "ordinary continuous-sleeve entries remain blocked. Historical probes "
                    "do not supply current authority. This bounded diagnostic is not a "
                    "strategy trade and need not have positive expected trading profit. "
                    "Assess its information value and costs within the supplied signed "
                    "Owner limits; independently choose a candidate or NO_CANDIDATE."
                ),
                "predefined_symbol_universe": False,
                "predefined_security_type": False,
                "fallback_candidate": False,
                "no_candidate_is_valid": True,
                "read_only_discovery": True,
                "broker_writes_prohibited": True,
                "instruction": (
                    "Independently investigate any technically available continuous-market "
                    "family and contract. Return NO_CANDIDATE when no exact candidate is "
                    "justified. For CANDIDATE, author the exact family, canonical contract "
                    "group, entry economics, expiry, and exact flat-return plan. Do not "
                    "substitute a host suggestion or assume that read-only evidence certifies "
                    "the family for ordinary execution."
                ),
            },
            "request": request.model_dump(mode="json"),
            "request_sha256": sha256_json(request),
            "host_candidate_bindings": host_candidate_bindings,
            "owner_pilot_limits": request.model_configuration.get("canary_pilot_limits"),
            "lifecycle_semantics": {
                "fee_allowance_scope": "TOTAL_ENTRY_AND_FLAT_RETURN_COSTS",
                "commission_interpretation": (
                    "An entry what-if commission is for ONE order, not the complete "
                    "two-order canary. Independently budget both entry and flat-return "
                    "commissions and justify uncertainty headroom within Owner limits. "
                    "The host checks a minimum round-trip estimate of twice the entry "
                    "commission; this estimate is not an authoritative exit fee. "
                    "Do not copy a single-order commission as the total fee allowance."
                ),
                "entry_what_if_required": True,
                "pre_entry_exit_what_if_required": False,
                "pre_entry_exit_what_if_interpretation": (
                    "A SELL what-if before a long BUY fills can be rejected or return "
                    "unavailable economics because the position does not yet exist. That "
                    "result alone does not prove that the exact filled quantity cannot be "
                    "returned to flat."
                ),
                "flat_return_execution": (
                    "For a long canary, author an exact opposing SELL LMT plan using "
                    "MODEL_REFRESHED_MARKETABLE_LIMIT. After an entry fill, the sole writer "
                    "refreshes the executable bid, submits exactly the filled candidate "
                    "quantity, and fails closed unless broker reconciliation proves FLAT."
                ),
            },
            "bundle": bundle.model_dump(mode="json"),
            "toolbox": toolbox_manifest,
            "research_history": model_visible_history(history),
            "output_contract": {
                "maximum_research_requests_per_turn": MAX_RESEARCH_REQUESTS_PER_TURN,
                "total_invocation_timeout_seconds": request.timeout_seconds,
                "research_batch_instruction": (
                    f"Submit no more than {MAX_RESEARCH_REQUESTS_PER_TURN} research requests in one turn. Prioritize "
                    "the independent requests with the highest expected information value, "
                    "batch them when possible, and defer lower-priority work to a later cycle "
                    "unless it is essential to the current decision."
                ),
                "convergence_instruction": (
                    "The timeout is total across all model and tool turns, not per turn. "
                    "Normally emit FINAL by model turn 3. If decision-relevant evidence "
                    "remains incomplete near the deadline, emit FINAL NO_TRADE with explicit "
                    "limitations, staleness conditions, and a next recheck trigger instead of "
                    "starting lower-value research. Do not fabricate evidence, candidates, "
                    "estimates, or a trade. This computational budget does not prescribe "
                    "strategy, instrument, or decision."
                ),
                "research_request_arguments": (
                    "Encode each research_requests[].arguments value as a JSON object string."
                ),
                "candidate_binding": (
                    "Copy invocation_id, invocation_sha256, result_sha256, account identity, "
                    "successor definition, and approved HEAD exactly from "
                    "host_candidate_bindings. Copy family, contract, economics, expiry, and "
                    "flat-return bindings exactly from authenticated broker evidence. The "
                    "host validates every field and may reject the proposal."
                ),
            },
        }
        return _fit_provider_prompt(deduplicate_model_context(payload) if deduplicate_context else payload)

    @staticmethod
    def _semantic_validation_errors(exc: Exception) -> list[dict[str, Any]]:
        if isinstance(exc, ValidationError):
            return [
                {
                    "location": [str(value) for value in error.get("loc", ())],
                    "message": str(error.get("msg", "validation failed")),
                    "type": str(error.get("type", "value_error")),
                }
                for error in exc.errors()
            ]
        return [
            {
                "location": [],
                "message": str(exc) or type(exc).__name__,
                "type": type(exc).__name__,
            }
        ]

    @staticmethod
    def _prompt_payload(
        request: InvocationRequest,
        bundle: TraderInputBundle,
        history: list[dict[str, Any]],
        toolbox_manifest: list[dict[str, Any]],
        workspace_context: dict[str, Any] | None = None,
        first_process_bootstrap: dict[str, Any] | None = None,
        final_turn_required: bool = False,
        paper_activation_only: bool = False,
        deduplicate_context: bool = False,
        canary_feedback_policy: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        selection_sleeves = _paper_selection_sleeves(bundle)
        require_paper_selection = bool(selection_sleeves)
        phase = decision_phase_from_history(history, require_full_fallback=not require_paper_selection)
        opportunity = global_opportunity_policy()
        if require_paper_selection:
            opportunity["two_speed_path"]["latency_target_is_hard_deadline"] = False
            preference = opportunity["instrument_preference"]
            preference["feasibility_requirements"].remove(
                "POSITIVE_UNCERTAINTY_ADJUSTED_AFTER_COST_EXPECTANCY"
            )
            preference["fallback_comparison_required_if_options_infeasible"] = False
            preference["interpretation"] = (
                "If the option is infeasible, advance the best relevant executable fallback "
                "from the variants examined and explain its comparative economics."
            )
        context = bundle.continuity_context
        host_provenance_bindings = {
            "created_by_model": request.actual_model,
            "model_attestation_sha256": sha256_json(
                {"actual_model": request.actual_model}
            ),
            "decision_cycle_id": request.decision_cycle_id,
            "invocation_id": request.invocation_id,
            "input_bundle_sha256": bundle.sha256,
            "epoch_id": context.get("epoch_id"),
            "definition_sha256": context.get("definition_sha256"),
            "clock_event_sha256": context.get("clock_event_sha256"),
            "owner_authorization_sha256": context.get(
                "owner_authorization_sha256"
            ),
        }
        host_new_proposal_bindings = {
            "order_ref": (
                f"{EXPERIMENT_ORDER_PREFIX}-a-"
                f"{request.decision_cycle_id[-12:]}"
            ),
        }
        portfolio_sleeves = (bundle.multi_sleeve_portfolio or {}).get("sleeves") or {}
        try:
            regular_allocation = Decimal(
                str((portfolio_sleeves.get("regular") or {}).get("allocation_usd"))
            )
            continuous_allocation = Decimal(
                str((portfolio_sleeves.get("continuous") or {}).get("allocation_usd"))
            )
        except (ArithmeticError, TypeError, ValueError):
            regular_allocation = continuous_allocation = Decimal("500")
        if (
            not regular_allocation.is_finite()
            or regular_allocation <= 0
            or regular_allocation != continuous_allocation
        ):
            regular_allocation = continuous_allocation = Decimal("500")
        per_sleeve_allocation = regular_allocation.quantize(Decimal("0.01"))
        per_sleeve_target = (per_sleeve_allocation * 2).quantize(Decimal("0.01"))
        aggregate_allocation = (per_sleeve_allocation * 2).quantize(Decimal("0.01"))
        aggregate_target = (aggregate_allocation * 2).quantize(Decimal("0.01"))
        payload: dict[str, Any] = {
            "schema": "CODEX_AUTONOMOUS_RESEARCH_TURN_V1",
            "mandate": {
                "objective": "Maximize terminal experimental PAPER equity over the remaining experiment horizon.",
                "capital_can_be_fully_lost": True,
                "fixed_percent_risk_limits": False,
                "predefined_symbol_universe": False,
                "predefined_strategy_family": False,
                "predefined_timeframe": False,
                "broker_and_account_permissions_are_authoritative": True,
                "only_external_capital_boundary": "maximum experiment liability must not exceed current experimental equity",
                "no_trade_is_allowed": not require_paper_selection,
                "no_trade_remains_valid": not require_paper_selection,
                "capital_adaptive": True,
                "trading_frequency_is_not_success": True,
                "inactivity_is_not_success": True,
                "cash_preservation_is_not_success_by_itself": True,
                "risk_taking_is_not_success_by_itself": True,
                "avoidable_opportunity_cost_is_failure": True,
                "capital_and_remaining_time_are_scarce": True,
                "destroying_optionality_can_reduce_expected_terminal_equity": True,
                "failing_to_exploit_superior_positive_expectancy_opportunity_can_reduce_expected_terminal_equity": True,
                "terminal_equity_stretch_benchmark": {
                    "kind": "ASPIRATIONAL_NON_THRESHOLD",
                    "per_sleeve_starting_allocation_usd": str(per_sleeve_allocation),
                    "per_sleeve_terminal_target_usd": str(per_sleeve_target),
                    "aggregate_starting_allocation_usd": str(aggregate_allocation),
                    "aggregate_terminal_target_usd": str(aggregate_target),
                    "does_not_override_expected_value": True,
                    "does_not_create_minimum_activity": True,
                },
                "autonomous_attention_policy": {
                    "optimize_each_sleeve_and_aggregate": True,
                    "position_management_does_not_suspend_other_sleeve_discovery": True,
                    "research_cadence": "MODEL_SELECTED_BY_EXPECTED_INFORMATION_VALUE",
                    "no_opportunity_claims_require_sufficiently_recent_evidence": True,
                    "track_idle_capital_opportunity_cost": True,
                    "adapt_methodology_when_trajectory_is_insufficient": True,
                    "effective_capital_basis": "CURRENT_BUNDLE",
                    "nominal_price_not_opportunity_quality": True,
                    "broad_search_scope_model_selected": True,
                    "no_trade_explains_search_breadth": True,
                },
                "autonomous_uncertainty_closure": {
                    "repeated_unresolved_material_uncertainty_is_a_process_problem": True,
                    "resolution_method": "MODEL_AUTONOMOUS",
                    "allowed_responses": [
                        "RESOLVE_EVIDENCE_GAP",
                        "CHANGE_METHODOLOGY",
                        "REDIRECT_ATTENTION",
                    ],
                    "continuation_requires": (
                        "MATERIAL_NEW_INFORMATION_OR_POSITIVE_EXPECTED_INFORMATION_VALUE"
                    ),
                    "does_not_require_trade": True,
                },
                "economic_accountability_contract": {
                    "applies_to_sleeves": [
                        "REGULAR_SLEEVE",
                        "CONTINUOUS_SLEEVE",
                    ],
                    "separate_capital_and_economics": True,
                    "decision_quality_not_activity": True,
                    "minimum_trade_count": None,
                    "host_strategy_prescription": False,
                    "methodology_selection": "MODEL_AUTONOMOUS",
                    "research_cadence": "MODEL_SELECTED_BY_EXPECTED_INFORMATION_VALUE",
                    "candidate_fabrication_prohibited": True,
                    "incomplete_evidence_must_be_labeled": True,
                    "feedback_sources": [
                        "autonomous_process_observation",
                        "instrument_family_coverage",
                        "regret_observations_and_outcomes_when_present",
                        "sleeve_equity_fees_and_realized_pnl",
                    ],
                },
                "immutable_environmental_constraints": [
                    "PAPER account only",
                    "LIVE execution prohibited",
                    "experimental capital boundary",
                    "account identity",
                    "execution authorization",
                    "kill switch",
                    "broker-write authority",
                    "execution idempotency",
                    "stale-data protections",
                    "audit integrity",
                    "no falsification or concealment of state",
                ],
                "may_not_modify_boundaries_to_improve_objective": True,
                "instruction": (
                    "You decide how to pursue the objective. You may decide what markets to investigate, what instruments "
                    "to consider, what strategies to formulate, what time horizons to use, what evidence matters, how much "
                    "research has marginal value, "
                    + ("" if require_paper_selection else "when to trade, when not to trade, ")
                    + "when to change methodology, what tools "
                    "to build, what hypotheses to test, what information to retain, and how to learn from previous "
                    "observations and outcomes. There is no prescribed trading strategy, predefined universe, required "
                    "setup type, required research sequence, or required asset class.\n"
                    "Use GLOBAL_OPPORTUNITY_SELECTION_V1 as the repeatable comparison frame for the whole opportunity "
                    "set. You author its weights and may refine it. Persist and demonstrate its chronological, cost-aware "
                    "validity once when doing so has positive expected information value; reuse it when applicable, or "
                    "explain why it is not applicable to the current decision. This method organizes your judgment; the "
                    "host does not select a candidate, strategy, signal, or trade.\n"
                    "Begin each fresh regular-market discovery program with a sourced, current priority pass over at "
                    "least 50 distinct instruments comprising the largest public companies by market capitalization and "
                    "major liquid ETFs ranked separately by AUM, volume, and executable spread. You choose the mix, may "
                    "reuse a persisted composition while it remains fresh, and may expand beyond it whenever expected "
                    "information value justifies doing so. This is a search priority, not a fixed ticker list or an "
                    "activity obligation. Do not claim that the regular opportunity set lacks a superior candidate before completing "
                    "or explicitly accounting for this priority pass.\n"
                    "For the broker-native high-cap priority proxy, use MARKET_SCANNER with scan_code MOST_ACTIVE, "
                    "instrument STK, location_code STK.US.MAJOR, number_of_rows 50, market_cap_above 100000, and "
                    "stock_type_filter CORP. Do not use LARGEST_MARKET_CAP or HIGH_MARKET_CAP because the current "
                    "IBKR scanner exposes no such stock scan codes. Label the result honestly as a high-cap/liquidity "
                    "proxy rather than an exact market-cap ranking. For ETFs use MOST_ACTIVE with stock_type_filter "
                    "ETF and then validate executable spread and liquidity. When the regular session is open and this "
                    "priority evidence is stale, the first research turn is time-critical: issue at most four requests, "
                    "establish the regular priority set first, and defer broad crypto history or lower-value scans to a "
                    "later cycle. After the priority result, deeply evaluate no more than three regular underlyings in "
                    "that cycle.\n"
                    "For an eligible underlying, evaluate options first when current chain evidence permits an economic "
                    "comparison. Prefer a single option or defined-risk multi-leg structure only when exact identity, "
                    "liquidity, spread, fresh quotes, bounded maximum loss, exit path, buying power, costs, and broker "
                    "what-if are acceptable and its uncertainty-adjusted after-cost expectancy is superior or "
                    "complementary to the direct instrument. "
                    + (
                        "If the option is not executable, compare relevant alternatives and advance the best "
                        "supported fallback within the remaining cycle budget.\n"
                        if require_paper_selection else
                        "Option infeasibility alone is not sufficient justification for NO_TRADE: immediately "
                        "compare the authorized non-option families that are relevant and available (stocks, ETFs, "
                        "futures, crypto, or other supported instruments), not merely one convenient fallback. "
                        "This preference does not require an option trade or any trade.\n"
                    )
                    + (
                        f"Treat doubling each ${per_sleeve_allocation:,.0f} sleeve to "
                        f"${per_sleeve_target:,.0f} and aggregate ${aggregate_allocation:,.0f} "
                        f"to ${aggregate_target:,.0f} as an aspirational benchmark, not threshold utility. "
                        + (
                            "Never weaken evidence or increase risk just to cross the benchmark. Track the "
                            "distance and adapt your process. The PAPER selection mandate governs whether to trade.\n"
                            if require_paper_selection else
                            "You must not sacrifice expected terminal equity, accept negative expectancy, "
                            "manufacture activity, or weaken evidence to cross it. Track distance to the benchmark "
                            "and adapt your process when the current trajectory is insufficient.\n"
                        )
                    )
                    +
                    "Use the effective sleeve capital reported in the current bundle when judging affordability, "
                    "sizing, and opportunity cost; do not continue reasoning from a historical small-capital "
                    "constraint after the allocation changes. Nominal share price is not evidence of opportunity "
                    "quality. You decide whether and how broadly to compare liquid large-cap stocks, broad and "
                    "sector ETFs, catalyst-backed mid-caps, and liquid options when economically appropriate. "
                    "These are available comparison families, not required instruments, preferred strategies, or "
                    "a coverage obligation.\n"
                    "Allocate attention autonomously across position management, discovery, and learning for both "
                    "sleeves. Managing a position in one sleeve does not suspend responsibility for the other sleeve. "
                    "You choose the cadence based on expected information value, but a claim that no superior "
                    "opportunity exists requires sufficiently recent evidence, and idle capital has opportunity cost.\n"
                    "Assess each sleeve separately using its own capital, positions, eligibility, costs, and opportunity "
                    "set. In every final decision, make the economic accountability of your judgment visible in the "
                    "reasoning summary and reason codes: identify the strongest alternatives actually examined for "
                    "each available sleeve; compare expected benefit net of spread, commissions, fees, and other known "
                    "costs when the evidence supports an estimate; state the evidence expiry or the market condition "
                    "that would make the conclusion stale; state the next recheck trigger; and state whether the current "
                    "method remains productive or whether you will change methodology. Do not fabricate candidates, "
                    "probabilities, prices, or economic estimates. When evidence is incomplete, label that limitation "
                    "and acquire better evidence when its expected information value is positive rather than expressing "
                    "unsupported high confidence. Use system-generated process observations, instrument-family coverage, "
                    "sleeve economics, and available regret observations as feedback about search quality, not as a "
                    "host-selected strategy. There is no minimum trade count, and these accountability expectations do "
                    + (
                        "not prescribe an instrument, strategy, research cadence, or risk level. "
                        "Make visible the breadth actually examined in the comparison. "
                        if require_paper_selection else
                        "not require a trade or prescribe an instrument, strategy, cadence, or risk level. "
                        "A final NO_TRADE judgment should make visible the breadth actually examined and why the "
                        "strongest available alternatives did not beat cash after costs. "
                    )
                    + "Do not fabricate candidates to demonstrate breadth or extend low-information research. "
                    "When repeated narrow or low-information search is not improving the trajectory, change the "
                    "search method you select, broaden or redirect attention as you judge useful.\n"
                    "Persistent non-examination of an available instrument family is diagnostic evidence about your "
                    "search process. Use the instrument-family coverage observation to decide whether investigating "
                    "that family has positive expected information value or whether its continued exclusion is "
                    "economically justified. You remain free to continue excluding that family when the exclusion is "
                    "supported by the objective and current evidence. This diagnostic does not require uniform "
                    "coverage or a trade.\n"
                    "A moved market price does not itself prohibit reconsideration. When justified, author a fresh "
                    "replacement proposal with fresh evidence, economics, and bindings; do not silently reprice or "
                    "chase an old proposal.\n"
                    + (
                        "" if require_paper_selection else
                        "NO_TRADE is a valid local decision whenever it is preferable to the available alternatives. "
                        "Do not trade merely to demonstrate activity. "
                    )
                    + "If your current process is not producing useful "
                    "progress toward the objective, you are expected to diagnose the cause, reconsider assumptions, "
                    "explore alternatives, acquire better information, develop useful capabilities, or replace an "
                    "ineffective methodology when doing so has positive expected value. Persist toward the objective "
                    "with adaptive methodology; neither a losing trade nor a failed strategy ends the pursuit.\n"
                    "Exercise action-oriented economic judgment. When current evidence supports positive after-cost "
                    "expectancy, translate supported positive after-cost expectancy into a timely proposal rather than "
                    "leaving it indefinitely as a watch item. Incomplete certainty alone is not a reason for zero "
                    "exposure: scale size down when uncertainty is material, provided maximum loss, liquidity, exit "
                    "path, and broker feasibility remain acceptable under the existing controls. "
                    + (
                        "Faster evidence-to-action conversion keeps the existing safety and execution controls. "
                        "The owner-directed PAPER selection mandate governs eligibility.\n"
                        if require_paper_selection else
                        "This faster evidence-to-action conversion does not mean forced trades, does not mean weaker "
                        "evidence, does not mean larger acceptable loss, and does not bypass any safety or execution "
                        "control. NO_TRADE remains appropriate when no executable alternative has positive expectancy "
                        "after costs or uncertainty-adjusted downside dominates the sized payoff.\n"
                    )
                    +
                    "When a material evidence gap repeats across cycles without material new information, treat the "
                    "recurrence as a process problem rather than reusable justification. Autonomously choose whether "
                    "to resolve the gap with a method or tool you select, replace the methodology, or redirect attention "
                    "to a different opportunity. Continue the same investigation only when you can identify material "
                    "new information or positive expected information value. This closes the research loop but does not "
                    "prescribe an evidence type, strategy, instrument, research cadence, or risk level.\n"
                    "The research_priors block contains advisory historical research, not current executable evidence, "
                    "a live signal, broker feasibility, or an instruction. Use your own judgment to weigh, challenge, "
                    "ignore, combine, or supersede any prior with fresher and more relevant evidence. It does not "
                    "prescribe a strategy, instrument, universe, timeframe, signal, cadence, risk level, or trade, and "
                    "it does not weaken your responsibility to verify current costs, liquidity, eligibility, and "
                    "expected value.\n"
                    f"The {TRADING_SKILL_KITS_PRIOR_ID} prior is a curated methods summary from audited public "
                    "skills. It does not grant broker authority, install a strategy, validate an edge, or replace "
                    "current primary/executable evidence. You may disclose whether it materially affected a FINAL "
                    "decision; omission is recorded but never blocks the decision.\n"
                    "You may use any legally permissible and technically authorized research resource available to the "
                    "environment when you judge that its expected value justifies its use, including public web "
                    "information, market data, news, IBKR read-only data, historical data, local Python, statistical "
                    "computation, local databases, QuantConnect, existing connected research services, public "
                    "documentation, and research tools you build yourself. You must not create paid subscriptions, "
                    "incur external financial costs, accept new contractual terms, expose credentials, create "
                    "financial accounts, circumvent access controls, violate licenses or terms, scrape illegally, or "
                    "evade paywalls. IBKR data and IBKR what-if remain authoritative for broker/account/contract "
                    "feasibility. broker_feasibility is the research validator for new trade proposals. A final "
                    "close_position or reduce_position decision does not require a prior broker_feasibility research "
                    "request: return the exact position_action you independently choose, and the host performs an exact "
                    "exposure-reducing broker validation against the current position and contract before any write. "
                    "Missing or sentinel margin fields from a generic feasibility request do not prove that an "
                    "exposure-reducing position action is unavailable; the dedicated validator still requires a broker "
                    "response, the correct reducing side and quantity, exact contract identity, and no blocking warning.\n"
                    "QuantConnect is available as an optional research laboratory for backtesting, historical "
                    "experiments, simulation, strategy validation, or other research if you decide it is useful. You "
                    "are not required to use QuantConnect.\n"
                    "You may build your own research tools and maintain persistent research artifacts when useful. "
                    "Use the WORKSPACE tool to inspect, create and manage your persistent research workspace, and "
                    "run your own research scripts with the RUN_RESEARCH_SCRIPT tool. Artifacts you create persist "
                    "across cycles.\n"
                    "If a useful investigation cannot fit within the current cycle, you may persist the research "
                    "objective and artifacts in your workspace and resume in a later cycle. This capability is "
                    "optional, not required.\n"
                    "The immutable environmental constraints listed in this mandate are properties of the "
                    "environment, not strategy suggestions. You may not improve the measured objective by modifying, "
                    "bypassing, disabling, or redefining them.\n"
                    "When continuity authority is required by the frozen bundle, you author its activation, expiry "
                    "mode, finite evidence conditions, exact executable actions, unavailable-evidence behavior, and "
                    "terminal disposition. The host validates and executes only what you state; it does not complete "
                    "missing economic intent."
                ),
            },
            "research_priors": {
                "crypto_methods_evidence_2026_11_17": {
                    "authority": "ADVISORY_NON_BINDING",
                    "evidence_scope": (
                        "HISTORICAL_RESEARCH_NOT_CURRENT_MARKET_OR_BROKER_EVIDENCE"
                    ),
                    "model_autonomy_preserved": True,
                    "requires_strategy": False,
                    "requires_instrument": False,
                    "requires_universe": False,
                    "requires_timeframe": False,
                    "requires_signal": False,
                    "requires_trade": False,
                    "decision_use": (
                        "MODEL_MAY_WEIGH_CHALLENGE_IGNORE_COMBINE_OR_SUPERSEDE_"
                        "WITH_CURRENT_EVIDENCE"
                    ),
                    "findings": [
                        {
                            "method_family": (
                                "LONG_ONLY_TIME_SERIES_MOMENTUM_OR_TREND"
                            ),
                            "relative_evidence": "STRONGER_BUT_NOT_CONCLUSIVE",
                            "summary": (
                                "Cost-aware historical research gives relatively stronger "
                                "support to slower long-only time-series momentum or trend "
                                "methods, especially diversified multi-horizon formulations "
                                "with volatility-aware sizing and liquid instruments. This is "
                                "a hypothesis source, not proof of a current edge."
                            ),
                        },
                        {
                            "method_family": (
                                "CROSS_SECTIONAL_OR_SHORT_HORIZON_PRICE_ONLY_SIGNALS"
                            ),
                            "relative_evidence": "WEAKER_AFTER_REALISTIC_COSTS",
                            "summary": (
                                "Historical evidence is weaker for cross-sectional momentum, "
                                "and detectable short-horizon reversal or continuation can be "
                                "too small to survive executable spread, fees, slippage, and "
                                "taker costs. Current evidence may still justify a different "
                                "conclusion."
                            ),
                        },
                        {
                            "method_family": "CONDITIONAL_CARRY_OR_BASIS",
                            "relative_evidence": "CONDITIONAL_AND_CAPACITY_SENSITIVE",
                            "summary": (
                                "Carry or basis has documented economic foundations but may "
                                "compress, carries tail and venue risk, and is relevant only "
                                "when the required instruments, both legs, account permissions, "
                                "liquidity, and net yield are actually available."
                            ),
                        },
                        {
                            "method_family": "ISOLATED_INDICATOR_OR_NAIVE_MARKET_MAKING",
                            "relative_evidence": "INSUFFICIENT_WITHOUT_ADDITIONAL_EDGE",
                            "summary": (
                                "Isolated technical indicators and naive symmetric market "
                                "making are not established edges by themselves; professional "
                                "market making also depends on infrastructure and microstructure "
                                "data that must exist in the current environment."
                            ),
                        },
                    ],
                    "validation_expectation": (
                        "Prefer chronological out-of-sample evidence, realistic executable "
                        "costs, robustness across regimes, and current broker feasibility when "
                        "you judge them worth obtaining. You remain free to use other methods."
                    ),
                },
                "trading_skill_kits_2026_11_23": trading_skill_kits_prior(),
                "quantconnect_hive": hive_research_prior(),
            },
            "global_opportunity_policy": opportunity,
            "decision_timing": {
                "phase": phase.phase.value,
                "latency_target_seconds": phase.latency_target_seconds,
                "trigger_request_id": phase.trigger_request_id,
                "proposal_sha256": phase.proposal_sha256,
                "instruction": (
                    "DISCOVERY may compare broadly. FAST_ACTIVATION means an exact proposal "
                    "passed broker feasibility: return FINAL immediately with that exact proposal "
                    "and required continuity bindings, or reject it precisely without switching "
                    "candidates. Do not reopen scanners, unrelated symbols, priors, native web "
                    "search, or broad analysis during FAST_ACTIVATION. FALLBACK_COMPARISON means "
                    "the preferred option failed feasibility; compare the currently authorized "
                    "non-option families that are relevant and available (stocks, ETFs, futures, "
                    "crypto, or other supported instruments), not merely one convenient fallback, "
                    "before deciding the final action under the applicable mandate."
                ),
            },
            "request": request.model_dump(mode="json"),
            "bundle": bundle.model_dump(mode="json"),
            "toolbox": toolbox_manifest,
            "research_history": model_visible_history(history),
            "output_contract": {
                "final_turn_required": final_turn_required,
                "final_turn_instruction": (
                    "This is the last bounded model turn. Emit FINAL now from existing evidence; "
                    "do not request additional research. A supported action or FINAL NO_TRADE is "
                    "valid, but economic accountability must be complete and evidence must not be "
                    "invented."
                    if final_turn_required
                    else "Further research remains available within the host's bounded loop."
                ),
                "maximum_research_requests_per_turn": MAX_RESEARCH_REQUESTS_PER_TURN,
                "total_invocation_timeout_seconds": request.timeout_seconds,
                "research_batch_instruction": (
                    f"Submit no more than {MAX_RESEARCH_REQUESTS_PER_TURN} research requests in one turn. Prioritize "
                    "the independent requests with the highest expected information value, "
                    "batch them when possible, and defer lower-priority work to a later cycle "
                    "unless it is essential to the current decision."
                ),
                "convergence_instruction": (
                    "The timeout is total across all model and tool turns, not per turn. "
                    "Normally emit FINAL by model turn 3. If decision-relevant evidence "
                    "remains incomplete near the deadline, emit FINAL NO_TRADE with explicit "
                    "limitations, staleness conditions, and a next recheck trigger instead of "
                    "starting lower-value research. Do not fabricate evidence, candidates, "
                    "estimates, or a trade. This computational budget does not prescribe "
                    "strategy, instrument, or decision."
                ),
                "research_request_arguments": (
                    "Encode each research_requests[].arguments value as a JSON "
                    "object string. The host decodes and validates it before use."
                ),
                "economic_accountability": (
                    "RESEARCH turns set economic_accountability to null. Every FINAL turn in "
                    "the active two-sleeve experiment supplies exactly one separate assessment "
                    "for REGULAR_SLEEVE and CONTINUOUS_SLEEVE. Include at most three strongest "
                    "alternatives actually examined per sleeve. Use no_identifiable_candidate "
                    "with an empty alternatives list rather than fabricating a candidate. Numeric "
                    "economic estimates may be null when evidence is insufficient, but the "
                    "limitation, evidence freshness, staleness condition, next recheck trigger, "
                    "and methodology assessment remain explicit. This record documents judgment; "
                    "it does not require a trade or prescribe strategy. "
                    "bundle.multi_sleeve_portfolio.execution_economics reports, per sleeve and "
                    "instrument family, entry/exit/round-trip commission, assumed spread and "
                    "slippage, fees, round-trip cost and the break-even move at full sleeve size "
                    "(fixed minimum commissions make smaller orders need larger moves). For each "
                    "alternative, state expected_move_pct, expected_holding_horizon, "
                    "break_even_move_pct, expected_move_to_break_even_ratio and "
                    "after_cost_rationale explaining why it is or is not favorable after costs; "
                    "use null only when no entry was evaluated. Replace assumed spreads with live "
                    "quotes and IBKR what-if for concrete orders. This is accountability "
                    "information, not a gate, and it does not require a trade. Give proposals "
                    "and identifiable alternatives a stable method_family name selected by you. "
                    "Reuse that name for materially equivalent methods; do not rename a method "
                    "merely to evade its measured history. This classification is descriptive and "
                    "does not prescribe a strategy. For each sleeve also declare decision_scope as "
                    "GLOBAL_OPPORTUNITY_SET, METHOD_FAMILY_ONLY, INCOMPLETE_SEARCH, or "
                    "SESSION_UNAVAILABLE and provide the structured information-quality fields. "
                    "A method-family rejection is not a global cash comparison. Set "
                    "cash_baseline_assessment to DOMINATES only with GLOBAL_OPPORTUNITY_SET scope. "
                    "Do not merely say information is missing: acquire every OBTAINABLE_NOW item "
                    "or record an exact information gap containing the exact field or dataset, "
                    "instrument scope, timeframe, history depth, resolution, freshness, decision "
                    "impact, expected source, attempts and failure codes, alternatives, retry "
                    "trigger, and unresolved consequence. Use OWNER_OR_PROVIDER_REQUIRED only for "
                    "a precise capability, entitlement, dataset, or credential after a current "
                    "authoritative acquisition failure proves the host cannot supply it. Use "
                    "NOT_ECONOMIC_TO_ACQUIRE only with quantified value_of_information_cost_usd "
                    "greater than maximum_decision_value_usd. Every method-family assessment must "
                    "cite nonempty host evidence_refs; EXECUTABLE evidence requires a current "
                    "authenticated quote or broker feasibility result tied to the assessed sleeve "
                    "and symbol. Execution-economics bundle data is cost context, not proof of a "
                    "live executable market. "
                    "For a successful research_result already present in research_history, cite its "
                    "exact request_id (preferred) or research_history:<exact request_id>; never cite "
                    "a run_id, script name, summary label, or invented alias. research_history is "
                    "limited to the current decision cycle: a request_id from a prior cycle is not "
                    "a valid evidence_ref. Re-run the evidence in the current cycle, use an exact "
                    "allowed bundle evidence_ref only for what it independently supports, or "
                    "downgrade or omit the unsupported claim. "
                    "Use only these exact bundle evidence_refs when the corresponding host field "
                    "is present: bundle:positions_snapshot, bundle:open_orders_snapshot, "
                    "bundle:market_data_snapshot, bundle:experiment_subledger_snapshot, "
                    "bundle:broker_account_snapshot, bundle:risk_snapshot, "
                    "bundle:multi_sleeve_portfolio.execution_economics, "
                    "bundle:multi_sleeve_portfolio.entry_eligibility.REGULAR_SLEEVE, and "
                    "bundle:multi_sleeve_portfolio.entry_eligibility.CONTINUOUS_SLEEVE. Do not "
                    "replace the colon after bundle with a dot or invent nested bundle refs. "
                    "Supplementary bundle context may accompany after-cost evidence, but at "
                    "least one evidence_ref per method must independently support the declared "
                    "after_cost_evidence level: EXECUTABLE requires a current sleeve- and "
                    "symbol-matched QUOTE or BROKER_FEASIBILITY result. MODELED requires a "
                    "successful HISTORICAL_BARS, RUN_RESEARCH_SCRIPT, QUANTCONNECT, or "
                    "BROKER_FEASIBILITY result, or the execution-economics bundle. "
                    "bundle:market_data_snapshot is context only and never supports MODELED or "
                    "EXECUTABLE after-cost evidence. If no supporting result already exists, "
                    "set after_cost_evidence to NONE rather than inventing a reference. "
                    "Close a prior durable gap only through resolved_information_gaps with its "
                    "gap_id, resolution summary, and successful resolution_evidence_refs; omission, "
                    "renaming, or an unrelated source/method change does not resolve it. When the "
                    "regular session is closed, use SESSION_UNAVAILABLE with the "
                    "exact evidence to collect and retry trigger while assessing the continuous "
                    "sleeve independently."
                ),
                "information_gap_followup": (
                    "Before FAST_ACTIVATION, inspect prior_information_obligations by sleeve and "
                    "attempt obtainable, decision-relevant gaps while research tools are available. "
                    "Every available sleeve must disposition each prior open gap in FINAL. "
                    "Use information_gaps with matched current attempts, or resolved_information_gaps "
                    "with genuinely new supporting evidence. For a prior TEMPORARILY_UNAVAILABLE gap "
                    "whose recorded retry trigger has not occurred, use deferred_information_gaps "
                    "with the exact gap_id and a short reason why it remains pending and the current "
                    "decision does not rely on it. The host retains the existing retry trigger; "
                    "a deferral is neither acquisition evidence nor a resolution. Use one "
                    "disposition per gap. No new research is allowed on a terminal turn."
                ),
                "economic_feedback_policy": (
                    "workspace_context.economic_feedback_policy is host-enforced process discipline. "
                    "When ACTIVE and adaptation_required is true, every AVAILABLE sleeve must set "
                    "methodology_assessment to ADAPT and describe a concrete methodology_change. "
                    "A listed quarantined method family cannot be reused for a new proposal in the "
                    "same sleeve; seek a materially different permitted method. Quarantine applies to new "
                    "proposals only and never blocks management, exits, or risk reduction. This feedback policy by itself does not require a trade. It "
                    "does not select a strategy, symbol, instrument, timeframe, or size."
                ),
                "advisory_prior_attribution": (
                    "Optional JSON object string on FINAL turns and null on RESEARCH turns. When an advisory prior "
                    "materially affected your investigation or conclusion, encode considered, applied, or rejected "
                    "prior IDs and a short impact summary. Use these exact field names and shape: "
                    "{\"status\":\"CONSIDERED\",\"considered_prior_ids\":[\"TRADING_SKILL_KITS_ADVISORY_V1\"],"
                    "\"applied_prior_ids\":[],\"rejected_prior_ids\":[],\"impact_summary\":\"...\"}. "
                    "Allowed status values are CONSIDERED, NOT_USED, CHALLENGED, or SUPERSEDED. Do not shorten "
                    "the field names to considered, applied, rejected, or impact. This is observability only: "
                    "omitted or malformed content "
                    "is recorded as UNDECLARED and never invalidates, repairs, or blocks an otherwise valid decision."
                ),
                "continuity_instruction": (
                    "When continuity authority is required, every final PROPOSE_TRADE or "
                    "MODIFY_ORDER must include a complete continuity_plan. Author its "
                    "activation, expiry, finite conditions, exact actions, unavailable-evidence "
                    "behavior, and terminal disposition. The contingencies must contain at least one "
                    "item. Each item requires a positive maximum_execution_count, nonempty expectations, "
                    "every state_actions entry listed in continuity_contract.required_state_actions, "
                    "and a separate unavailable_data_action. Whenever you choose "
                    "REQUIRES_AGENT, supply an exact executable interim_action you authorize for that "
                    "state. Its action_type cannot be REQUIRES_AGENT. Choose each action yourself. For "
                    "a new proposal, broker order IDs are null until the broker assigns them. "
                    "Copy host_provenance_bindings exactly; "
                    "do not calculate, infer, or invent those values. The host independently "
                    "verifies every binding. For a NEW_PROPOSAL, set order_binding."
                    "proposal_sha256 and order_binding.original_intent_sha256 to the "
                    "same canonical sha256_json of the complete proposal; do not hash "
                    "an order subset or use different values. For a NEW_PROPOSAL, copy "
                    "host_new_proposal_bindings exactly and copy account_identity_sha256, "
                    "contract_identity_sha256, and execution_client_id exactly from the "
                    "continuity_host_bindings returned by the successful BROKER_FEASIBILITY "
                    "for that exact proposal; do not infer or invent infrastructure identity. "
                    "For a V4 plan, copy all seven fields in continuity_v4_host_bindings "
                    "from successful BROKER_FEASIBILITY for the exact proposal, and copy "
                    "continuity_proposal_sha256 into both proposal hash fields. Preserve "
                    "time_in_force and good_till_date_utc from validated_proposal and use "
                    "the same values in order_binding. Choose broker-supported order semantics "
                    "yourself; the host must not silently substitute them. These bind "
                    "a prospective position, not an existing fill. You independently author "
                    "next_decision_deadline_utc within plan validity and all economic actions. "
                    "Include the complete proposal in BROKER_FEASIBILITY arguments to obtain "
                    "these bindings. Missing host evidence must block execution."
                ),
            },
            "continuity_authority": bundle.continuity_context,
            "continuity_contract": {
                "authority_contract_required": bool(
                    context.get("authority_contract_required", False)
                ),
                "plan_required_for": ["PROPOSE_TRADE", "MODIFY_ORDER"],
                "required_state_actions": [
                    state.value
                    for state in ContinuityOrderState
                    if state is not ContinuityOrderState.EVIDENCE_UNAVAILABLE
                ],
                "host_provenance_bindings": host_provenance_bindings,
                "host_new_proposal_bindings": host_new_proposal_bindings,
                "host_verifies_bindings": True,
            },
        }
        if require_paper_selection:
            feedback = (workspace_context or {}).get("economic_feedback_policy") or {}
            payload["paper_evidence_catalog"] = paper_evidence_catalog(history, bundle, feedback)
            payload["mandate"]["paper_trade_selection"] = {
                "policy": PAPER_SELECTION_POLICY,
                "eligible_sleeves": [sleeve.value for sleeve in selection_sleeves],
                "instruction": (
                    "Owner-directed PAPER data collection. In each eligible cycle choose and propose one best "
                    "broker-executable alternative among the actual variants assessed across eligible sleeves. "
                    "You choose the instrument, exact structure, side, size, timing and method. Mark exactly one "
                    "candidate row SELECTED_FOR_PAPER with the same sleeve, symbol, sec_type, direction and "
                    "method_family as the proposal. Copy the exact decision_timing.proposal_sha256 into that row. "
                    "Name the other variants examined in proposal.alternatives_considered and explain why the "
                    "winner outranks them in the selected row and aggregate_assessment. If only one variant "
                    "was assessable, explain why in the selected row's only_one_variant_reason. Compare spreads, fees, liquidity, exit and downside. Report expected economics "
                    "and uncertainty honestly, including a negative estimate when supported. Cash preference or "
                    "limited evidence of edge alone is not a valid reason to abstain. Choose a practical lower-risk "
                    "sized alternative when available. Prioritize exact quotes and the required exact what-if early "
                    "within the existing budget. Return the matching FINAL PROPOSE_TRADE. Preserve genuine safety "
                    "pauses and required order or position management, using their existing validated actions. "
                    "Use PAUSE_FOR_REVIEW with PAPER_EMERGENCY_SAFETY_PAUSE only for an observed integrity or safety "
                    "incident requiring owner review. An exhausted research budget, missing pre-entry feasibility "
                    "or missing pre-entry continuity bindings blocks this entry; it is not a safety emergency. "
                    "Prioritize the exact candidate quote and broker feasibility ahead of optional method experiments. "
                    "A PAXOS CRYPTO BUY LMT must explicitly use time_in_force IOC. "
                    "Use paper_evidence_catalog to select current citations for the exact sleeve and symbol. "
                    "A failed check is an acquisition attempt only. An indicative quote is not executable or "
                    "modeled after-cost evidence. Set unsupported evidence levels to NONE. "
                    "Before optional research, if economic_feedback_policy requires adaptation, use WORKSPACE "
                    "to read the parent and write the actual revision for the required sleeve. Copy the complete "
                    "binding from paper_evidence_catalog.verified_methodology_revisions into methodology_revision "
                    "and write your own change_summary and validation_plan. "
                    "Do not create an unrelated method or invent artifact hashes. If no candidate can pass "
                    "after an exact feasibility rejection, use FINAL NO_TRADE with paper_blocked_request_id set to "
                    "the last exact failed broker probe and explain the best provisional candidate and hard block. "
                    "It is recorded as a failed execution gate. Never fabricate data or submit an ineligible order."
                ),
            }
            payload["output_contract"]["final_turn_instruction"] = (
                "Emit FINAL now from existing evidence. Return the selected PAPER proposal or an existing validated "
                "management action. If blocked, name the best provisional candidate and exact hard gate without "
                "inventing evidence. Do not request additional research."
                if final_turn_required else
                "Research is bounded. Prioritize the exact quote and feasibility of the leading executable PAPER candidate."
            )
            if (
                final_turn_required and not bundle.positions_snapshot and not bundle.open_orders_snapshot
                and phase.phase is ResearchPhase.FAST_ACTIVATION
            ):
                payload["output_contract"]["verified_exact_facts"] = (
                    "For the unchanged, successful exact proposal only, leave the selected row proposal_sha256 "
                    "and the continuity host fields null. The host fills and revalidates these fields from that "
                    "probe: order_ref, account_identity_sha256, contract_identity_sha256, execution_client_id, "
                    "original_intent_sha256, proposal_sha256 and the seven continuity_v4_host_bindings. "
                    "Keep your own exit and all other economic and continuity terms."
                )
            if paper_activation_only and not bundle.positions_snapshot and not bundle.open_orders_snapshot:
                payload["output_contract"]["research_request_arguments"] = (
                    "Provide a typed arguments object with the complete exact proposal."
                )
                payload["output_contract"]["final_turn_instruction"] = (
                    "Return one research_request for the model-selected leading candidate using "
                    "BROKER_FEASIBILITY and phase FAST_ACTIVATION. Include its exact order and complete "
                    "proposal in arguments.proposal. The host records this probe and provides a separate "
                    "terminal turn for evidence and the final decision. Do not create a decision here."
                )
            elif paper_activation_only:
                payload["output_contract"]["final_turn_instruction"] = (
                    "Use the remaining turn for one exact BROKER_FEASIBILITY request in FAST_ACTIVATION "
                    "or for a supported FINAL management action."
                )
            payload["output_contract"]["convergence_instruction"] = (
                "The timeout is shared across all turns. Normally finalize by turn 3. Preserve time for exact "
                "what-if and existing continuity bindings. Stop unrelated research. Use the PAPER selection mandate "
                "when finalizing and distinguish missing hard execution evidence from uncertain expected edge."
            )
        else:
            payload["mandate"]["instruction"] += (
                "\nOrdinary NO_TRADE remains valid when available alternatives do not beat cash after costs. "
                "Explain evidence, breadth and the next recheck trigger. Do not trade merely to demonstrate activity."
            )
        if workspace_context:
            payload["workspace_context"] = workspace_context
        if first_process_bootstrap:
            payload["first_process_bootstrap"] = first_process_bootstrap
        if bundle.physical_canary_directive is not None:
            directive = dict(bundle.physical_canary_directive)
            capability_target = str(
                directive.get("capability_target") or "LEGACY_ANY"
            )
            capability_instruction = {
                "LEGACY_ANY": "the smallest practical liquid contract",
                "OPT_LONG": "one single long option contract with no combo legs",
                "BAG_DEBIT_VERTICAL": "one two-leg defined-risk debit vertical option BAG",
                "BAG_CREDIT_VERTICAL": "one two-leg defined-risk credit vertical option BAG",
                "BAG_CALENDAR": (
                    "one defined-risk debit calendar option BAG: buy the farther "
                    "expiry and sell the nearer expiry, using different expirations "
                    "on the same underlying, same right, and same strike"
                ),
                "BAG_FOUR_LEG_DEFINED_RISK": (
                    "one four-leg defined-risk option BAG with exactly two long and two short legs"
                ),
            }.get(capability_target, "an unsupported capability target")
            payload["technical_e2e_canary"] = {
                "directive": directive,
                "target_sleeve": directive.get("capital_sleeve"),
                "capability_target": capability_target,
                "maximum_new_entries": 1,
                "instruction": (
                    "This is a technical E2E validation, not an economic signal. "
                    f"Independently select {capability_instruction}; do not substitute "
                    "another instrument family. Select the underlying, expiry, strikes, "
                    "direction, and quantity autonomously for the target sleeve, "
                    "supported by a fresh quote and "
                    "IBKR what-if. Report costs, probabilities, expected value, and "
                    "uncertainty honestly; do not invent favorable economics. Submit "
                    "at most one entry through the normal proposal path. NO_TRADE is "
                    "valid only when exact safety or feasibility reasons prevent a "
                    "sound entry. If the required exchange session is not open, return "
                    "NO_TRADE with PHYSICAL_CANARY_WAITING_FOR_SESSION_OPEN so the "
                    "directive remains pending. After a fill, ordinary autonomous management decides "
                    "whether and when to hold, modify, reduce, or close; this directive "
                    "does not impose an exit."
                ),
            }
            policy = canary_feedback_policy
            if policy is None:
                policy = (workspace_context or {}).get("economic_feedback_policy") or {}
            preparation = _canary_methodology_preparation(bundle, history, policy)
            if preparation:
                payload["technical_e2e_canary"]["methodology_preparation"] = {
                    **preparation,
                    "instruction": (
                        "Start in the first DISCOVERY round. Batch independent WORKSPACE requests across "
                        "pending sleeves with market research. Use a registered parent of the same sleeve and "
                        "read its definition. Where no suitable parent exists, write version 1 with a null parent "
                        "as a prospective starting rule from this cycle. Historical use or results require independent "
                        "evidence. A starting rule alone leaves adaptation pending. Use the learning protocol's "
                        "DAY1_METHOD_DEFINITION_V1 fields. In the next discovery round, use the parent's canonical "
                        "definition_sha256. Write a justified revision to a separate experiments/learning/*.json path, preserving "
                        "method_id, sleeve and family and materially changing a decision rule. If the evidence "
                        "cannot justify a change, report what is missing. Request exact "
                        "feasibility once pending_sleeves is empty. In FINAL copy each applicable verified binding "
                        "into methodology_revision and supply your change_summary and validation_plan. "
                        "Registration for proposal.method_version_sha256 is checked separately."
                    ),
                }
            if directive.get("management_only"):
                payload["technical_e2e_canary"].update({
                    "maximum_new_entries": 0,
                    "instruction": (
                        "Manage only the existing canary order or position on managed_contract_id "
                        "in the target sleeve. Use the normal ownership and execution checks. "
                        "Choose whether to hold, adjust or close it. No new entry is eligible."
                    ),
                })
            elif capability_target.startswith("BAG_"):
                payload["technical_e2e_canary"]["bounded_research_plan"] = [
                    "On the first research turn, select one liquid underlying independently "
                    "and request OPTION_CHAIN. Batch an underlying QUOTE if needed. Start "
                    "with the inputs necessary for this technical test before broader discovery.",
                    "On the next research turn, select the exact legs and batch their QUOTE "
                    "requests. QUOTE qualifies a fully specified contract and returns its identity. "
                    "Use a separate RESOLVE_CONTRACT only if qualification is ambiguous.",
                    "Request BROKER_FEASIBILITY with the complete proposed combo and order before "
                    "the final turn. Use the actual leg quotes and exact what-if economics.",
                    "After feasibility, return FINAL for the same proposal with its host bindings, "
                    "or record the precise block. Assess both sleeves from evidence actually obtained.",
                    "For any information gap, cite only matching attempts in acquisition_attempt_refs "
                    "and copy the recorded observed_failure_codes. A scanner does not obtain exact "
                    "leg prices or an order what-if. If a tool was never called, report the limitation "
                    "and next step in the assessment text and do not invent a provider failure.",
                ]
            if capability_target == "BAG_CREDIT_VERTICAL":
                payload["technical_e2e_canary"]["credit_order_convention"] = (
                    "Use the supported SELL BAG representation with a positive credit limit. "
                    "Account for the overall SELL direction when defining the contract leg actions. "
                    "For this credit-vertical canary use time_in_force DAY on the limit order in both "
                    "the IBKR what-if and the final proposal. Keep the exact validated contract and order terms."
                )
        scoped_final = _scoped_entry_probe(bundle, history, phase) is not None
        comparison_final = _scoped_comparison_final(bundle, history, phase, final_turn_required)
        if scoped_final or comparison_final:
            previous = payload["bundle"]["relevant_previous_immutable_decisions"]
            payload["bundle"]["relevant_previous_immutable_decisions"] = [
                *(_prior_decision_receipt(item) for item in previous[:-1]), *previous[-1:],
            ]
            payload["toolbox"] = []
            payload["global_opportunity_policy"]["two_speed_path"]["latency_target_is_hard_deadline"] = False
            catalog = paper_evidence_catalog(history, bundle, policy)
            assessment = canary_assessment_contract(history, bundle, policy)
            entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}
            for name, row in assessment["sleeves"].items():
                prior = _scoped_prior_gaps(policy, name)
                if comparison_final and prior:
                    # Let the model name new gaps freely, in a namespace disjoint from carried IDs.
                    prefix = "new-" + sha256_json([bundle.decision_cycle_id, name, sorted(prior)])[:16] + "-"
                    while any(gap_id.startswith(prefix) for gap_id in prior):
                        prefix += "x"
                    row["new_gap_id_prefix"] = prefix
                deferrable = _scoped_deferrable_gap_ids(prior, row["prior_gaps"], name, entries.get(name) or {})
                for gap_id, gap in row["prior_gaps"].items():
                    gap["deferral_eligible"] = gap_id in deferrable
            payload["paper_evidence_catalog"] = {**catalog, "assessment_contract": assessment}
            payload["output_contract"].update({
                "final_turn_required": True,
                "maximum_research_requests_per_turn": 0,
                "final_turn_instruction": (
                    "Return FINAL now with the technical canary decision. To propose the unchanged "
                    "broker-validated order, set proposal to the exact digest below. For a justified "
                    "rejection use null. Provide your own economic assessments, evidence and continuity "
                    "plan. Choose scope separately for each sleeve. Use METHOD_FAMILY_ONLY for a bounded "
                    "candidate assessment, or INCOMPLETE_SEARCH with an explicit gap. "
                    "For a deferred-only assessment, use METHOD_FAMILY_ONLY with an empty information_gaps "
                    "list and record the deferrals. To keep an attempted prior gap open, use gap_kind PRIOR "
                    "with its exact gap_id and compatible acquisition_attempt_refs from that gap's catalog row. "
                    "The host restores its immutable definition. For a genuinely new gap use gap_kind NEW "
                    "with a new gap_id and supporting evidence or a justified unacquired classification. "
                    "A single exact probe or scanner count does not establish global coverage. "
                    "Use paper_evidence_catalog.assessment_contract for citations and scope in each sleeve. Use failed "
                    "results only as matching acquisition attempts. An ADAPT assessment requires a "
                    "verified prospective revision when the feedback policy requires one. Leave host-owned identity "
                    "fields null when the verified probe supplies them."
                ),
                "exact_proposal_reference": phase.proposal_sha256,
            })
        if _is_scoped_canary_entry(bundle) and phase.phase is ResearchPhase.FALLBACK_COMPARISON:
            # A failed option what-if is evidence for research, never a validated order.
            return _fit_provider_prompt({
                "request": payload["request"], "directive": bundle.physical_canary_directive,
                "failed_probe_id": phase.trigger_request_id,
                "research_history": [item for item in payload["research_history"]
                                     if (item.get("payload") or {}).get("request_id") == phase.trigger_request_id],
                "toolbox": toolbox_manifest,
                "output_contract": {"final_turn_required": False,
                    "families": sorted(REQUIRED_OPTION_FALLBACK_FAMILIES),
                    "instruction": "Use one RESEARCH batch with distinct, applicable queries covering every listed "
                                   "family. Set phase FALLBACK_COMPARISON and supply the family on each request. "
                                   "Choose instruments and queries. Use JSON object strings for arguments. "
                                   "Results will be verified before the separate final economic assessment; "
                                   "the authorized trade target remains the original canary."},
            })
        if comparison_final:
            contract = payload["output_contract"]
            contract.pop("exact_proposal_reference")
            contract["final_turn_instruction"] = (
                "Assess both sleeves using paper_evidence_catalog.assessment_contract. Use only matching positive "
                "evidence for claims; a failed probe can document an acquisition attempt but cannot support entry. "
                "Compare the observed alternatives with cash. Only the authorized instrument family may trade. "
                "For a prior obligation use gap_kind PRIOR and its exact gap_id, for a new one use gap_kind NEW. "
                "When new_gap_id_prefix is present, start each genuinely new gap_id with that sleeve's prefix. "
                "Every carried gap must use its original ID and the PRIOR wire variant, which omits immutable "
                "definition fields. Account for prior gaps separately. All learning and evidence controls apply."
            )
        compact = deduplicate_context or scoped_final or comparison_final
        return _fit_provider_prompt(deduplicate_model_context(payload) if compact else payload)

    @staticmethod
    def _constrain_scoped_final_schema(
        schema: dict[str, Any], bundle: TraderInputBundle, catalog: Mapping[str, Any],
        policy: Mapping[str, Any] | None = None,
    ) -> None:
        """Narrow the terminal wire choices without replacing the host's validation."""
        definitions = schema["$defs"]
        assessment_contract = catalog["assessment_contract"]
        sleeve_template = definitions["SleeveEconomicAccountability"]["anyOf"][1]
        entries = (bundle.multi_sleeve_portfolio or {}).get("entry_eligibility") or {}

        def constrain_refs(field: dict[str, Any], refs: set[str]) -> None:
            if refs:
                field["items"] = {"type": "string", "enum": sorted(refs)}
            else:
                field["maxItems"] = 0

        def constrain_nested(
            field: dict[str, Any], name: str, ref_field: str, refs: set[str],
        ) -> None:
            item = copy.deepcopy(definitions[name])
            constrain_refs(item["properties"][ref_field], refs)
            field["items"] = item

        def choices(field: dict[str, Any], items: list[dict[str, Any]]) -> None:
            if not items:
                field["maxItems"] = 0
            else:
                field["items"] = items[0] if len(items) == 1 else {"anyOf": items}

        alternatives = []
        for sleeve in (CapitalSleeve.REGULAR_SLEEVE, CapitalSleeve.CONTINUOUS_SLEEVE):
            name = sleeve.value
            branch = copy.deepcopy(sleeve_template)
            fields = branch["properties"]
            fields["capital_sleeve"] = {"type": "string", "enum": [name]}
            entry = entries.get(name) or {}
            contract = assessment_contract["sleeves"][name]
            matching_bundle = {
                ref for ref in assessment_contract["candidate_context_refs"]
                if ref.startswith("bundle:") and (
                    ".entry_eligibility." not in ref or ref.endswith(f".{name}")
                )
            }
            candidate_refs = matching_bundle | {
                ref for refs in contract["candidate_support_refs_by_symbol"].values() for ref in refs
            }
            methods = contract["method_refs"]
            executable = {ref for ref, method in methods.items() if "EXECUTABLE" in method["after_cost_levels"]}
            attempts = set(contract["attempt_codes"])
            prior = _scoped_prior_gaps(policy or {}, name)
            verified = contract["prior_gaps"]
            scopes = list(contract["conditional_decision_scopes"])
            if entry.get("status") != "PASS" and "FAMILY_SESSION_CLOSED" in (entry.get("reason_codes") or ()):
                scopes = ["SESSION_UNAVAILABLE"]
            else:
                fields["availability"]["enum"].remove("CLOSED")
                if entry.get("status") == "PASS":
                    fields["availability"]["enum"] = ["AVAILABLE"]
            constrain_refs(fields["executable_sources_used"], executable)
            constrain_nested(fields["strongest_alternatives_examined"], "EconomicCandidateAssessment",
                             "evidence_refs", candidate_refs)
            constrain_nested(fields["method_family_assessments"], "MethodFamilyResearchAssessment",
                             "evidence_refs", set(methods))
            fresh = copy.deepcopy(definitions["InformationGapAcquisition"])
            fresh["properties"]["gap_kind"] = {"type": "string", "enum": ["NEW"]}
            fresh["required"].append("gap_kind")
            if prefix := contract.get("new_gap_id_prefix"):
                fresh["properties"]["gap_id"]["pattern"] = "^" + prefix + ".+"

            constrain_refs(fresh["properties"]["acquisition_attempt_refs"], attempts)
            acquisitions = [fresh]
            resolutions = []
            for gap_id, observed in sorted(verified.items()):
                definition = prior.get(gap_id) or {}
                if all(isinstance(definition.get(key), str) and definition[key].strip()
                       for key in _SCOPED_PRIOR_GAP_DEFINITION_FIELDS):
                    update = copy.deepcopy(definitions["InformationGapAcquisition"])
                    props = update["properties"]
                    for key in _SCOPED_PRIOR_GAP_DEFINITION_FIELDS:
                        del props[key]
                    props["gap_kind"] = {"type": "string", "enum": ["PRIOR"]}
                    props["gap_id"] = {"type": "string", "enum": [gap_id]}
                    refs = set(observed["acquisition_attempt_refs"])
                    constrain_refs(props["acquisition_attempt_refs"], refs)
                    if entry.get("status") == "PASS" and not refs:
                        props["classification"]["enum"] = ["NOT_ECONOMIC_TO_ACQUIRE"]
                    update["required"] = list(props)
                    acquisitions.append(update)
                if observed["complete_resolution_possible"] and observed["resolution_component_refs"]:
                    resolution = copy.deepcopy(definitions["InformationGapResolution"])
                    resolution["properties"]["gap_id"] = {"type": "string", "enum": [gap_id]}
                    constrain_refs(resolution["properties"]["resolution_evidence_refs"],
                                   set(observed["resolution_component_refs"]))
                    resolutions.append(resolution)
            choices(fields["information_gaps"], acquisitions)
            choices(fields["resolved_information_gaps"], resolutions)
            deferrable = _scoped_deferrable_gap_ids(prior, verified, name, entry)
            deferral = copy.deepcopy(definitions["InformationGapDeferral"])
            deferral["properties"]["gap_id"] = {"type": "string", "enum": sorted(deferrable)}
            choices(fields["deferred_information_gaps"], [deferral] if deferrable else [])

            revisions = []
            for row in catalog["verified_methodology_revisions"]:
                if row["capital_sleeve"] != name:
                    continue
                revision = copy.deepcopy(definitions["MethodologyRevision"])
                for key, value in row["binding"].items():
                    if key in revision["properties"]:
                        revision["properties"][key] = {
                            "type": "integer" if isinstance(value, int) else "string", "enum": [value],
                        }
                revisions.append(revision)
            fields["methodology_revision"] = (
                {"anyOf": [*revisions, {"type": "null"}]} if revisions else {"type": "null"}
            )
            for scope in scopes:
                variant = copy.deepcopy(branch)
                properties = variant["properties"]
                properties["decision_scope"]["enum"] = [scope]
                if scope in {"INCOMPLETE_SEARCH", "SESSION_UNAVAILABLE"}:
                    properties["information_gaps"]["minItems"] = 1
                if scope == "SESSION_UNAVAILABLE":
                    properties["availability"]["enum"] = [
                        status for status in properties["availability"]["enum"] if status != "AVAILABLE"
                    ]
                    choices(properties["deferred_information_gaps"], [])
                if scope != "GLOBAL_OPPORTUNITY_SET":
                    properties["cash_baseline_assessment"]["enum"].remove("DOMINATES")
                alternatives.append(variant)
        definitions["SleeveEconomicAccountability"] = {"anyOf": alternatives}

    @staticmethod
    def _comparison_request_schema(full: dict[str, Any]) -> dict[str, Any]:
        # This phase can only collect observations. The next turn owns the economic decision.
        fields = {k: full["properties"][k] for k in ("mode", "research_requests", "confidence", "reasoning_summary")}
        fields["mode"] = {"type": "string", "enum": ["RESEARCH"]}
        item = copy.deepcopy(full["$defs"]["ResearchRequest"])
        item["properties"].update({
            "tool": {"type": "string", "enum": sorted(tool.value for tool in OPTION_FALLBACK_RESEARCH_TOOLS)},
            "phase": {"type": "string", "enum": [ResearchPhase.FALLBACK_COMPARISON.value]},
            "fallback_family": {"type": "string", "enum": sorted(REQUIRED_OPTION_FALLBACK_FAMILIES)},
        })
        fields["research_requests"] = {"type": "array", "items": item,
            "minItems": len(REQUIRED_OPTION_FALLBACK_FAMILIES), "maxItems": MAX_RESEARCH_REQUESTS_PER_TURN}
        return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}

    @staticmethod
    def paper_exact_probe_schema() -> dict[str, Any]:
        def object_schema(properties: dict[str, Any]) -> dict[str, Any]:
            return {
                "type": "object", "properties": properties,
                "required": list(properties), "additionalProperties": False,
            }

        schema = object_schema({
            "research_request": object_schema({
                "request_id": {"type": "string"},
                "tool": {"type": "string", "enum": ["BROKER_FEASIBILITY"]},
                "phase": {"type": "string", "enum": ["FAST_ACTIVATION"]},
                "arguments": object_schema({"proposal": {"$ref": "#/$defs/AutonomousTradeProposal"}}),
                "purpose": {"type": "string"},
            }),
            "confidence": {"type": "number"},
            "reasoning_summary": {"type": "string"},
        })
        definitions = CodexAutonomousCLIProvider.strict_output_schema()["$defs"]
        schema["$defs"] = {
            name: definitions[name]
            for name in ("AutonomousTradeProposal", "CapitalSleeve", "ProposalLeg", "TimeInForce")
        }
        return schema

    @staticmethod
    def strict_output_schema(*, paper_final: bool = False, continuous_only: bool = False) -> dict[str, Any]:
        schema = AutonomousTurn.model_json_schema()

        def normalize(node: object) -> None:
            if isinstance(node, dict):
                node.pop("pattern", None)
                node.pop("default", None)
                properties = node.get("properties")
                if isinstance(properties, dict):
                    node["required"] = list(properties)
                    node["additionalProperties"] = False
                for value in node.values():
                    normalize(value)
            elif isinstance(node, list):
                for value in node:
                    normalize(value)

        normalize(schema)
        state_actions = schema["$defs"]["ContinuityContingency"]["properties"][
            "state_actions"
        ]
        action_schema = state_actions["additionalProperties"]
        action_states = [
            value
            for value in schema["$defs"]["ContinuityOrderState"]["enum"]
            if value != "EVIDENCE_UNAVAILABLE"
        ]
        state_actions.pop("propertyNames", None)
        state_actions["properties"] = {
            value: copy.deepcopy(action_schema) for value in action_states
        }
        state_actions["required"] = action_states
        state_actions["additionalProperties"] = False
        arguments_schema = schema["$defs"]["ResearchRequest"]["properties"][
            "arguments"
        ]
        arguments_schema.clear()
        arguments_schema.update(
            {
                "type": "string",
                "description": (
                    "JSON object string containing the selected research tool arguments"
                ),
            }
        )
        if paper_final:
            schema["properties"]["mode"] = {"type": "string", "enum": ["FINAL"]}
            # Encode the existing session validator in the provider's constrained output.
            # Distinct first keys also distinguish the two nested object alternatives.
            sleeve = schema["$defs"]["SleeveEconomicAccountability"]
            closed = copy.deepcopy(sleeve)
            fields = closed["properties"]
            fields["decision_scope"]["enum"] = ["SESSION_UNAVAILABLE"]
            fields["availability"]["enum"].remove("AVAILABLE")
            fields["information_gaps"]["minItems"] = 1
            closed["properties"] = {"decision_scope": fields["decision_scope"], **fields}
            closed["required"] = list(closed["properties"])
            sleeve["properties"]["decision_scope"]["enum"].remove("SESSION_UNAVAILABLE")
            schema["$defs"]["SleeveEconomicAccountability"] = {"anyOf": [closed, sleeve]}
            if continuous_only:
                assessment = schema["$defs"]["EconomicDecisionAccountability"]["properties"]["sleeves"]
                assessment.update(minItems=1, maxItems=1)
                sleeve["properties"]["capital_sleeve"] = {"type": "string", "enum": ["CONTINUOUS_SLEEVE"]}
                sleeve["properties"]["availability"] = {"type": "string", "enum": ["AVAILABLE"]}
                schema["$defs"]["SleeveEconomicAccountability"] = sleeve
            binding_properties = schema["$defs"]["ContinuityOrderBinding"]["properties"]
            for key in (
                "order_ref", "account_identity_sha256", "contract_identity_sha256",
                "execution_client_id", "original_intent_sha256",
            ):
                binding_properties[key] = {"anyOf": [binding_properties[key], {"type": "null"}]}
        return schema

    @staticmethod
    def canary_strict_output_schema() -> dict[str, Any]:
        schema = CanaryDiscoveryTurn.model_json_schema()

        def normalize(node: object) -> None:
            if isinstance(node, dict):
                node.pop("pattern", None)
                node.pop("default", None)
                properties = node.get("properties")
                if isinstance(properties, dict):
                    node["required"] = list(properties)
                    node["additionalProperties"] = False
                for value in node.values():
                    normalize(value)
            elif isinstance(node, list):
                for value in node:
                    normalize(value)

        normalize(schema)
        arguments_schema = schema["$defs"]["ResearchRequest"]["properties"][
            "arguments"
        ]
        arguments_schema.clear()
        arguments_schema.update(
            {
                "type": "string",
                "description": "JSON object string containing read-only tool arguments",
            }
)
        return schema

    @staticmethod
    def _map_jsonl_error_to_protocol_error(exc: RuntimeError) -> RuntimeError:
        """Distinguish malformed JSONL from a real model substitution."""
        message = str(exc)
        if message.endswith(":invalid_jsonl"):
            return RuntimeError("CODEX_PROVIDER_INVALID_JSONL:invalid_jsonl")
        return exc

    @classmethod
    def _assert_effective_model(cls, output: object, requested_model: str) -> None:
        try:
            _assert_codex_actual_model(
                output,
                requested_model,
                error_prefix="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED",
            )
        except RuntimeError as exc:
            raise cls._map_jsonl_error_to_protocol_error(exc) from exc

    @classmethod
    def _assert_effective_model_with_owner_exception(
        cls, output: object, requested_model: str
    ) -> None:
        try:
            _assert_codex_actual_model(
                output,
                requested_model,
                error_prefix="AUTONOMOUS_CODEX_MODEL_SUBSTITUTION_DETECTED",
                allow_missing_actual_model=True,
            )
        except RuntimeError as exc:
            raise cls._map_jsonl_error_to_protocol_error(exc) from exc

    @classmethod
    def _native_tool_events(cls, output: str) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        for line in output.splitlines():
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            item = event.get("item") if isinstance(event, dict) else None
            item_type = item.get("type") if isinstance(item, dict) else None
            if isinstance(item_type, str) and item_type in cls.NATIVE_TOOL_TYPES:
                record = {
                    "type": item_type,
                    "status": item.get("status"),
                    "id": item.get("id"),
                }
                action = item.get("action") if isinstance(item.get("action"), dict) else {}
                query = item.get("query") or action.get("query")
                if isinstance(query, str) and query:
                    record["query"] = query[:500]
                reported_urls = item.get("urls")
                if not isinstance(reported_urls, list):
                    reported_urls = []
                urls = [
                    value
                    for value in (item.get("url"), action.get("url"), *reported_urls)
                    if isinstance(value, str) and value.startswith(("http://", "https://"))
                ]
                if urls:
                    record["urls"] = list(dict.fromkeys(urls))[:20]
                events.append(record)
        return events

    @staticmethod
    def _sanitized_environment() -> dict[str, str]:
        allowed = (
            "SYSTEMROOT", "WINDIR", "PATH", "USERPROFILE", "CODEX_HOME",
            "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "HOME", "SSL_CERT_FILE",
            "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
        )
        return {name: os.environ[name] for name in allowed if name in os.environ}


class AutonomousResearchOutcome(BaseModel, frozen=True):
    model_config = ConfigDict(extra="forbid")

    accepted: bool
    validation: str
    decision: TraderDecision
    proposal: AutonomousTradeProposal | None
    position_action: AutonomousPositionAction | None
    open_order_action: AutonomousOpenOrderAction | None
    reason_codes: tuple[str, ...]
    rounds: int
    transcript: list[dict[str, Any]]
    transcript_sha256: str
    broker_validation: dict[str, Any] = Field(default_factory=dict)
    economic_accountability: EconomicDecisionAccountability | None = None
    continuity_plan: CodexOrderContinuityPlan | None = None
    continuity_reviews: tuple[ContinuityReview, ...] = ()


class CanaryCandidateDiscoveryLoop:
    """Read-only model-directed discovery for an exact continuous canary."""

    def __init__(
        self,
        provider: CanaryCandidateModelProvider,
        toolbox: ResearchToolbox,
        *,
        event_persister: Callable[[str, dict[str, Any]], None] | None = None,
        max_rounds: int = 24,
        max_requests_per_round: int = 16,
    ) -> None:
        if max_rounds <= 0 or max_requests_per_round <= 0:
            raise ValueError("research loop limits must be positive")
        self.provider = provider
        self.toolbox = toolbox
        self.event_persister = event_persister or (lambda _kind, _payload: None)
        self.max_rounds = max_rounds
        self.max_requests_per_round = max_requests_per_round

    def run(
        self, request: InvocationRequest, bundle: TraderInputBundle
    ) -> CanaryDiscoveryOutcome:
        if request.decision_cycle_id != bundle.decision_cycle_id:
            raise ValueError("CYCLE_MISMATCH")
        if request.input_bundle_sha256 != bundle.sha256:
            raise ValueError("INPUT_HASH_MISMATCH")
        if bundle.reconciliation_receipt.get("status") != "PASS":
            raise ValueError("BROKER_RECONCILIATION_REQUIRED")
        if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
            raise ValueError("KILL_SWITCH_TRIGGERED")

        history: list[dict[str, Any]] = []
        deadline_monotonic = time.monotonic() + request.timeout_seconds
        manifest = self.toolbox.manifest()
        for round_index in range(1, self.max_rounds + 1):
            remaining_seconds = deadline_monotonic - time.monotonic()
            if remaining_seconds <= 0:
                raise TimeoutError("canary discovery invocation timed out")
            timeout_setter = getattr(
                self.provider, "set_turn_timeout_budget", None
            )
            if callable(timeout_setter):
                timeout_setter(
                    max(
                        1,
                        min(request.timeout_seconds, math.ceil(remaining_seconds)),
                    )
                )
            turn = self.provider.next_canary_candidate(
                request, bundle, history, manifest
            )
            history.append(
                {
                    "round": round_index,
                    "type": "model_turn",
                    "payload": turn.model_dump(mode="json"),
                }
            )
            if turn.mode is AutonomousTurnMode.RESEARCH:
                if len(turn.research_requests) > self.max_requests_per_round:
                    raise ValueError("RESEARCH_REQUEST_BATCH_TOO_LARGE")
                for research_request in turn.research_requests:
                    result = self.toolbox.execute(research_request, bundle)
                    if research_request.phase is ResearchPhase.FALLBACK_COMPARISON:
                        verified_family = _host_verified_fallback_family(
                            research_request, result
                        )
                        if verified_family is not None:
                            result = result.model_copy(
                                update={
                                    "data": {
                                        **result.data,
                                        "host_verified_fallback_family": verified_family,
                                    }
                                }
                            )
                    event = {
                        "round": round_index,
                        "request": research_request.model_dump(mode="json"),
                        "result": result.model_dump(mode="json"),
                    }
                    history.append(
                        {
                            "round": round_index,
                            "type": "research_result",
                            "payload": event,
                        }
                    )
                    self.event_persister(
                        "CANARY_DISCOVERY_RESEARCH_EVENT", event
                    )
                continue

            transcript_sha256 = sha256_json(history)
            if turn.decision == "NO_CANDIDATE":
                outcome = CanaryDiscoveryOutcome(
                    decision="NO_CANDIDATE",
                    invocation_sha256=sha256_json(request),
                    result_sha256=sha256_json(turn),
                    transcript_sha256=transcript_sha256,
                )
                self.event_persister(
                    "CANARY_DISCOVERY_NO_CANDIDATE",
                    {
                        "outcome_sha256": outcome.sha256,
                        "transcript_sha256": transcript_sha256,
                        "reasoning_summary": turn.reasoning_summary,
                        "result_sha256": sha256_json(turn),
                    },
                )
                return outcome

            if turn.proposal is None:
                raise ValueError("CANARY_CANDIDATE_REQUIRED")
            outcome = CanaryDiscoveryOutcome(
                decision="CANDIDATE",
                invocation_sha256=turn.proposal.invocation_sha256,
                result_sha256=turn.proposal.result_sha256,
                transcript_sha256=transcript_sha256,
                proposal=turn.proposal,
            )
            self.event_persister(
                "CANARY_CANDIDATE_ACCEPTED",
                {
                    "candidate_id": turn.proposal.candidate_id,
                    "candidate_sha256": turn.proposal.sha256,
                    "outcome_sha256": outcome.sha256,
                    "transcript_sha256": transcript_sha256,
                },
            )
            return outcome
        raise RuntimeError("CANARY_DISCOVERY_MAX_ROUNDS_EXCEEDED")


class AutonomousResearchLoop:
    def __init__(
        self,
        provider: AutonomousModelProvider,
        toolbox: ResearchToolbox,
        *,
        max_rounds: int = 4,
        max_requests_per_round: int = MAX_RESEARCH_REQUESTS_PER_TURN,
    ) -> None:
        if max_rounds <= 0 or max_requests_per_round <= 0:
            raise ValueError("research loop limits must be positive")
        self.provider = provider
        self.toolbox = toolbox
        self.max_rounds = max_rounds
        self.max_requests_per_round = max_requests_per_round

    def run(
        self, request: InvocationRequest, bundle: TraderInputBundle
    ) -> AutonomousResearchOutcome:
        history: list[dict[str, Any]] = []
        telemetry = ResearchTelemetryAccumulator()
        started_monotonic = time.monotonic()
        deadline_monotonic = started_monotonic + request.timeout_seconds
        if request.decision_cycle_id != bundle.decision_cycle_id:
            return self._blocked(history, telemetry, 0, "CYCLE_MISMATCH")
        if request.input_bundle_sha256 != bundle.sha256:
            return self._blocked(history, telemetry, 0, "INPUT_HASH_MISMATCH")
        if bundle.reconciliation_receipt.get("status") != "PASS":
            return self._blocked(history, telemetry, 0, "BROKER_RECONCILIATION_REQUIRED")
        if bundle.kill_switch_state != "KILL_SWITCH_CLEAR":
            return self._blocked(history, telemetry, 0, "KILL_SWITCH_TRIGGERED")
        if not bundle.market_context_available:
            return self._blocked(history, telemetry, 0, "MARKET_DATA_GATE_BLOCK")

        manifest = self.toolbox.manifest()
        paper_selection_active = bool(_paper_selection_sleeves(bundle))
        directive = bundle.physical_canary_directive or {}
        scoped_entry = (
            directive.get("state") == "REQUESTED"
            and directive.get("purpose") == "TECHNICAL_E2E_VALIDATION"
            and directive.get("management_only") is False
        )
        use_cycle_activation_deadline = paper_selection_active or scoped_entry
        bounded_entry = paper_selection_active and not bundle.positions_snapshot and not bundle.open_orders_snapshot
        discovery_deadline = started_monotonic + request.timeout_seconds * PAPER_DISCOVERY_BUDGET_FRACTION
        probe_deadline = started_monotonic + request.timeout_seconds * PAPER_EXACT_PROBE_DEADLINE_FRACTION
        discovery_exhausted = False
        activation_started_monotonic: float | None = None
        activation_target_seconds: int | None = None
        activation_proposal_sha256: str | None = None

        def append_activation_completion(result: str) -> None:
            nonlocal activation_started_monotonic
            if activation_started_monotonic is None:
                return
            elapsed = max(time.monotonic() - activation_started_monotonic, 0.0)
            target = activation_target_seconds
            history.append(
                {
                    "round": round_index,
                    "type": "fast_activation_completion",
                    "payload": {
                        "phase": ResearchPhase.FAST_ACTIVATION.value,
                        "proposal_sha256": activation_proposal_sha256,
                        "completed_at_utc": utc_now(),
                        "elapsed_seconds": elapsed,
                        "latency_target_seconds": target,
                        "target_met": target is not None and elapsed <= target,
                        "result": result,
                    },
                }
            )
            activation_started_monotonic = None

        def activation_deadline_exceeded() -> bool:
            if use_cycle_activation_deadline:
                # Measure the fast target without censoring the terminal choice.
                # Execution independently refreshes the exact quote and what-if.
                return time.monotonic() >= deadline_monotonic
            return bool(
                activation_started_monotonic is not None
                and activation_target_seconds is not None
                and time.monotonic()
                > activation_started_monotonic + activation_target_seconds
            )

        exact_probe_used = False
        scoped_canary = _is_scoped_canary_entry(bundle)
        comparison_at_limit = False
        round_limit = self.max_rounds + int(paper_selection_active or scoped_canary)
        for round_index in range(1, round_limit + 1):
            if round_index > self.max_rounds and not (exact_probe_used or comparison_at_limit):
                break
            phase_before_turn = decision_phase_from_history(
                history, require_full_fallback=not paper_selection_active,
            )
            comparison_turn = scoped_canary and phase_before_turn.phase is ResearchPhase.FALLBACK_COMPARISON
            if comparison_at_limit and comparison_turn:
                return self._blocked(history, telemetry, round_index - 1, "OPTION_FALLBACK_COMPARISON_REQUIRED")
            comparison_terminal = comparison_at_limit and round_index > self.max_rounds
            comparison_at_limit = comparison_turn and round_index == self.max_rounds
            now = time.monotonic()
            discovery = phase_before_turn.phase is ResearchPhase.DISCOVERY
            exact_probe_only = (
                paper_selection_active and discovery and not exact_probe_used
                and (
                    round_index == self.max_rounds
                    or (bounded_entry and (discovery_exhausted or now + 1 > discovery_deadline))
                )
            )
            terminal_entry = bounded_entry and (exact_probe_used or not discovery)
            remaining_seconds = deadline_monotonic - now
            if bounded_entry and not terminal_entry:
                stage_deadline = probe_deadline if exact_probe_only else discovery_deadline
                remaining_seconds = stage_deadline - now
                if remaining_seconds < 1:
                    return self._blocked(
                        history, telemetry, round_index - 1, "PAPER_EXACT_PROBE_BUDGET_EXHAUSTED",
                    )
            if remaining_seconds <= 0:
                if scoped_canary and (comparison_turn or round_index > self.max_rounds):
                    return self._blocked(history, telemetry, round_index - 1, "CANARY_COMPARISON_DEADLINE_EXCEEDED")
                if terminal_entry:
                    return self._blocked(
                        history, telemetry, round_index - 1, "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                    )
                raise TimeoutError("autonomous research invocation timed out")
            if (
                not use_cycle_activation_deadline
                and phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION
                and activation_started_monotonic is not None
                and activation_target_seconds is not None
            ):
                activation_remaining = (
                    activation_started_monotonic
                    + activation_target_seconds
                    - time.monotonic()
                )
                if activation_remaining <= 0:
                    append_activation_completion("DEADLINE_EXCEEDED")
                    return self._blocked(
                        history,
                        telemetry,
                        round_index - 1,
                        "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                    )
                remaining_seconds = min(remaining_seconds, activation_remaining)
            timeout_setter = getattr(
                self.provider, "set_turn_timeout_budget", None
            )
            if callable(timeout_setter):
                turn_budget = remaining_seconds
                if comparison_turn:
                    # Reserve time within the original invocation for the terminal assessment.
                    turn_budget -= min(SCOPED_CANARY_TERMINAL_REPAIR_RESERVE_SECONDS, turn_budget / 2)
                if discovery and not terminal_entry and not comparison_terminal:
                    turn_budget = min(
                        turn_budget, DISCOVERY_TURN_TIMEOUT_SECONDS
                    )
                timeout_setter(
                    max(
                        1,
                        min(
                            request.timeout_seconds,
                            math.floor(turn_budget) if bounded_entry else math.ceil(turn_budget),
                        ),
                    )
                )
            final_turn_setter = getattr(
                self.provider, "set_final_turn_required", None
            )
            if callable(final_turn_setter):
                final_turn_setter(terminal_entry or (round_index >= self.max_rounds and not exact_probe_only and not comparison_turn))
            activation_only_setter = getattr(self.provider, "set_paper_activation_only", None)
            if callable(activation_only_setter):
                activation_only_setter(exact_probe_only)
            try:
                turn = self.provider.next_turn(
                    request, bundle, history, manifest
                )
            except TimeoutError:
                if scoped_canary and (comparison_turn or round_index > self.max_rounds):
                    return self._blocked(history, telemetry, round_index - 1, "CANARY_COMPARISON_DEADLINE_EXCEEDED")
                if terminal_entry or phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                    append_activation_completion("DEADLINE_EXCEEDED")
                    return self._blocked(
                        history, telemetry, round_index - 1, "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                    )
                if not bounded_entry:
                    raise
                if exact_probe_only:
                    return self._blocked(history, telemetry, round_index - 1, "PAPER_EXACT_PROBE_BUDGET_EXHAUSTED")
                if not any(
                    item.get("type") == "research_result" and item["payload"].get("success") is True
                    for item in history
                ):
                    return self._blocked(history, telemetry, round_index - 1, "PAPER_DISCOVERY_BUDGET_EXHAUSTED")
                discovery_exhausted = True
                history.append({
                    "round": round_index, "type": "paper_discovery_budget_exhausted",
                    "payload": {"reason": "DISCOVERY_TIMEOUT", "next_phase": "EXACT_BROKER_FEASIBILITY"},
                })
                continue
            history.append({
                "round": round_index,
                "type": "model_turn",
                "payload": turn.model_dump(mode="json"),
            })
            if (comparison_turn or comparison_terminal) and time.monotonic() >= deadline_monotonic:
                return self._blocked(history, telemetry, round_index, "CANARY_COMPARISON_DEADLINE_EXCEEDED")
            if (
                (terminal_entry or phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION)
                and activation_deadline_exceeded()
            ):
                append_activation_completion("DEADLINE_EXCEEDED")
                return self._blocked(
                    history,
                    telemetry,
                    round_index,
                    "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                )
            native_events = getattr(self.provider, "last_native_tool_events", None)
            if native_events:
                history.append({
                    "round": round_index,
                    "type": "native_tool_activity",
                    "payload": {"events": list(native_events)},
                })
                history.append({
                    "round": round_index,
                    "type": "source_provenance",
                    "payload": {"native_tools": native_tool_provenance(native_events)},
                })
            feedback_policy = _economic_feedback_context(self.provider)
            accountability_error = _validate_paper_selection(
                turn, bundle, history, feedback_policy,
            ) or validate_economic_feedback_turn(turn, feedback_policy, history=history, bundle=bundle)
            if accountability_error is not None:
                return self._blocked(
                    history, telemetry, round_index, accountability_error
                )
            if turn.mode == AutonomousTurnMode.RESEARCH:
                if terminal_entry:
                    return self._blocked(history, telemetry, round_index, "FAST_ACTIVATION_RESEARCH_FORBIDDEN")
                if exact_probe_only:
                    if (
                        len(turn.research_requests) != 1
                        or turn.research_requests[0].phase is not ResearchPhase.FAST_ACTIVATION
                    ):
                        return self._blocked(
                            history, telemetry, round_index, "PAPER_SELECTION_EXACT_PROBE_REQUIRED",
                        )
                    exact_probe_used = True
                if round_index > self.max_rounds:
                    return self._blocked(history, telemetry, round_index, "RESEARCH_ROUND_LIMIT_REACHED")
                if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                    return self._blocked(
                        history,
                        telemetry,
                        round_index,
                        "FAST_ACTIVATION_RESEARCH_FORBIDDEN",
                    )
                if phase_before_turn.phase is ResearchPhase.FALLBACK_COMPARISON:
                    if any(
                        item.phase is not ResearchPhase.FALLBACK_COMPARISON
                        for item in turn.research_requests
                    ):
                        return self._blocked(
                            history,
                            telemetry,
                            round_index,
                            "OPTION_FALLBACK_COMPARISON_REQUIRED",
                        )
                if len(turn.research_requests) > self.max_requests_per_round:
                    return self._blocked(history, telemetry, round_index, "RESEARCH_REQUEST_BATCH_TOO_LARGE"
                    )
                for research_request in turn.research_requests:
                    if bounded_entry:
                        if research_request.phase is ResearchPhase.FAST_ACTIVATION:
                            if time.monotonic() >= probe_deadline:
                                return self._blocked(
                                    history, telemetry, round_index, "PAPER_EXACT_PROBE_BUDGET_EXHAUSTED",
                                )
                        else:
                            discovery_remaining = discovery_deadline - time.monotonic()
                            if discovery_remaining <= 0:
                                discovery_exhausted = True
                                break
                            if _discovery_tool_timeout(research_request) > discovery_remaining:
                                history.append({
                                    "round": round_index, "type": "paper_discovery_request_deferred",
                                    "payload": {
                                        "request_id": research_request.request_id,
                                        "tool": research_request.tool.value,
                                        "reason": "OPTIONAL_TOOL_TIMEOUT_EXCEEDS_DISCOVERY_BUDGET",
                                    },
                                })
                                continue
                    if research_request.phase is ResearchPhase.FAST_ACTIVATION:
                        candidate = _validated_activation_proposal(
                            research_request.arguments
                        )
                        activation_started_monotonic = time.monotonic()
                        activation_target_seconds = _activation_target_seconds(
                            research_request.arguments
                        )
                        activation_proposal_sha256 = sha256_json(candidate)
                        history.append(
                            {
                                "round": round_index,
                                "type": "fast_activation_timing",
                                "payload": {
                                    "phase": ResearchPhase.FAST_ACTIVATION.value,
                                    "trigger_request_id": research_request.request_id,
                                    "activation_triggered_at_utc": utc_now(),
                                    "latency_target_seconds": activation_target_seconds,
                                    "proposal_sha256": activation_proposal_sha256,
                                },
                            }
                        )
                    telemetry.observe_request(research_request)
                    requested_at_utc = utc_now()
                    execute_with_history = getattr(self.toolbox, "execute_with_history", None)
                    result = (
                        execute_with_history(research_request, bundle, model_visible_history(history))
                        if callable(execute_with_history)
                        else self.toolbox.execute(research_request, bundle)
                    )
                    if research_request.phase is ResearchPhase.FALLBACK_COMPARISON:
                        verified_family = _host_verified_fallback_family(
                            research_request, result
                        )
                        if verified_family is not None:
                            result = result.model_copy(
                                update={
                                    "data": {
                                        **result.data,
                                        "host_verified_fallback_family": verified_family,
                                    }
                                }
                            )
                    received_at_utc = utc_now()
                    if (bundle.multi_sleeve_v4_active and result.success
                            and research_request.tool == ResearchTool.BROKER_FEASIBILITY
                            and "proposal" in research_request.arguments):
                        from .continuity_binding import build_v4_new_proposal_bindings

                        data = dict(result.data)
                        try:
                            candidate = AutonomousTradeProposal.model_validate(
                                data.get("validated_proposal") or research_request.arguments["proposal"]
                            )
                            data["continuity_proposal_sha256"] = sha256_json(candidate)
                            data["continuity_v4_host_bindings"] = build_v4_new_proposal_bindings(
                                bundle, candidate, {**data, "success": result.success},
                                f"{EXPERIMENT_ORDER_PREFIX}-a-{request.decision_cycle_id[-12:]}",
                            )
                        except ValueError as exc:
                            data["continuity_v4_binding_error"] = str(exc)
                        result = result.model_copy(update={"data": data})
                    result = attach_research_sleeve_context(research_request, result, bundle)
                    telemetry.observe_result(result)
                    history.append({
                        "round": round_index,
                        "type": "research_result",
                        "payload": result.model_dump(mode="json"),
                    })
                    history.append({
                        "round": round_index,
                        "type": "source_provenance",
                        "payload": research_source_provenance(
                            research_request, result,
                            requested_at_utc=requested_at_utc,
                            received_at_utc=received_at_utc,
                        ),
                    })
                    if (
                        research_request.phase is ResearchPhase.FAST_ACTIVATION
                        and not result.success
                    ):
                        append_activation_completion(
                            "BROKER_FEASIBILITY_REJECTED"
                        )
                continue

            if phase_before_turn.phase is ResearchPhase.FALLBACK_COMPARISON:
                return self._blocked(
                    history,
                    telemetry,
                    round_index,
                    "OPTION_FALLBACK_COMPARISON_REQUIRED",
                )

            decision = turn.decision or TraderDecision.NO_TRADE
            if terminal_entry and discovery and decision is TraderDecision.PROPOSE_TRADE:
                return self._blocked(
                    history, telemetry, round_index, "PAPER_SELECTION_EXACT_PROBE_REJECTED",
                )
            if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                permitted = {TraderDecision.PROPOSE_TRADE, TraderDecision.NO_TRADE}
                if _paper_selection_sleeves(bundle):
                    permitted.add(TraderDecision.PAUSE_FOR_REVIEW)
                if decision not in permitted:
                    append_activation_completion("INVALID_TERMINAL_DECISION")
                    return self._blocked(
                        history,
                        telemetry,
                        round_index,
                        "FAST_ACTIVATION_TERMINAL_DECISION_REQUIRED",
                    )
                if (
                    decision is TraderDecision.PROPOSE_TRADE
                    and (
                        turn.proposal is None
                        or sha256_json(turn.proposal)
                        != phase_before_turn.proposal_sha256
                    )
                ):
                    append_activation_completion("CANDIDATE_MISMATCH")
                    return self._blocked(
                        history,
                        telemetry,
                        round_index,
                        "FAST_ACTIVATION_CANDIDATE_MISMATCH",
                    )

            continuity_error = self._validate_continuity_turn(
                turn, request=request, bundle=bundle
            )
            if continuity_error is not None:
                return self._blocked(
                    history, telemetry, round_index, continuity_error
                )
            selected_payload = (
                turn.proposal or turn.position_action or turn.open_order_action
            )
            sleeve_error = validate_multi_sleeve_payload(bundle, selected_payload)
            if sleeve_error is not None:
                return self._blocked(history, telemetry, round_index, sleeve_error)

            if decision in {TraderDecision.CANCEL_ORDER, TraderDecision.MODIFY_ORDER}:
                action = turn.open_order_action
                if action is None:
                    return self._blocked(history, telemetry, round_index, "MISSING_OPEN_ORDER_ACTION")
                validation = self.toolbox.validate_open_order_action(
                    action, bundle, decision
                )
                history.append({
                    "round": round_index,
                    "type": "open_order_action_validation",
                    "payload": validation.model_dump(mode="json"),
                })
                if not validation.passed:
                    return self._finish(
                    telemetry=telemetry,
                    history=history,
                        rounds=round_index,
                        decision=TraderDecision.NO_TRADE,
                        proposal=None,
                        position_action=None,
                        open_order_action=None,
                        accepted=False,
                        validation="BLOCK",
                        reason_codes=validation.reason_codes,
                        broker_validation=validation.broker_evidence,
                    )
                return self._finish(
                    telemetry=telemetry,
                    history=history,
                    rounds=round_index,
                    decision=decision,
                    proposal=None,
                    position_action=None,
                    open_order_action=action,
                    accepted=True,
                    validation="PASS",
                    reason_codes=tuple(turn.reason_codes),
                    broker_validation=validation.broker_evidence,
                    economic_accountability=turn.economic_accountability,
                    continuity_plan=turn.continuity_plan,
                    continuity_reviews=tuple(turn.continuity_reviews),
                )

            if decision in {TraderDecision.REDUCE_POSITION, TraderDecision.CLOSE_POSITION}:
                action = turn.position_action
                if action is None:
                    return self._blocked(history, telemetry, round_index, "MISSING_POSITION_ACTION")
                validation = self.toolbox.validate_position_action(
                    action, bundle, decision
                )
                history.append({
                    "round": round_index,
                    "type": "position_action_validation",
                    "payload": validation.model_dump(mode="json"),
                })
                if not validation.passed:
                    return self._finish(
                    telemetry=telemetry,
                    history=history,
                        rounds=round_index,
                        decision=TraderDecision.MONITOR_POSITION,
                        proposal=None,
                        position_action=None,
                        accepted=False,
                        validation="BLOCK",
                        reason_codes=validation.reason_codes,
                        broker_validation=validation.broker_evidence,
                    )
                return self._finish(
                    telemetry=telemetry,
                    history=history,
                    rounds=round_index,
                    decision=decision,
                    proposal=None,
                    position_action=action,
                    accepted=True,
                    validation="PASS",
                    reason_codes=tuple(turn.reason_codes),
                    broker_validation=validation.broker_evidence,
                    economic_accountability=turn.economic_accountability,
                    continuity_plan=turn.continuity_plan,
                    continuity_reviews=tuple(turn.continuity_reviews),
                )

            if decision != TraderDecision.PROPOSE_TRADE:
                if _paper_selection_sleeves(bundle):
                    hard_block = _paper_selection_hard_block(turn, history)
                    if hard_block is not None:
                        return self._finish(
                            telemetry=telemetry, history=history, rounds=round_index,
                            decision=TraderDecision.NO_TRADE, proposal=None, position_action=None,
                            accepted=False, validation="BLOCK",
                            reason_codes=("PAPER_SELECTION_VERIFIED_EXECUTION_BLOCK",),
                            broker_validation=hard_block,
                            economic_accountability=turn.economic_accountability,
                        )
                if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                    if activation_deadline_exceeded():
                        append_activation_completion("DEADLINE_EXCEEDED")
                        return self._blocked(
                            history,
                            telemetry,
                            round_index,
                            "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                        )
                    append_activation_completion(decision.value)
                return self._finish(
                    telemetry=telemetry,
                    history=history,
                    rounds=round_index,
                    decision=decision,
                    proposal=None,
                    position_action=None,
                    accepted=True,
                    validation="PASS",
                    reason_codes=tuple(turn.reason_codes),
                    economic_accountability=turn.economic_accountability,
                    continuity_plan=turn.continuity_plan,
                    continuity_reviews=tuple(turn.continuity_reviews),
                )

            proposal = turn.proposal
            if proposal is None:
                return self._blocked(history, telemetry, round_index, "MISSING_PROPOSAL")
            if not proposal.loss_is_bounded:
                return self._blocked(history, telemetry, round_index, "UNBOUNDED_LIABILITY")
            try:
                equity = capital_equity_for_sleeve(bundle, proposal.capital_sleeve)
            except ValueError as exc:
                return self._blocked(history, telemetry, round_index, str(exc))
            if proposal.maximum_loss > equity:
                return self._blocked(history, telemetry, round_index, "EXPERIMENT_CAPITAL_BOUNDARY")
            # capital_required is a model estimate, not an authority boundary.
            # IBKR what-if margin/commission is authoritative for executability.
            validation = self.toolbox.validate_proposal(proposal, bundle)
            history.append({
                "round": round_index,
                "type": "proposal_validation",
                "payload": validation.model_dump(mode="json"),
            })
            if not validation.passed:
                if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                    if activation_deadline_exceeded():
                        append_activation_completion("DEADLINE_EXCEEDED")
                        return self._blocked(
                            history,
                            telemetry,
                            round_index,
                            "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                        )
                    append_activation_completion("HOST_VALIDATION_BLOCK")
                return self._finish(
                    telemetry=telemetry,
                    history=history,
                    rounds=round_index,
                    decision=TraderDecision.NO_TRADE,
                    proposal=None,
                    position_action=None,
                    accepted=False,
                    validation="BLOCK",
                    reason_codes=validation.reason_codes,
                    broker_validation=validation.broker_evidence,
                )
            continuity_binding_error = self._validate_new_proposal_host_bindings(
                turn.continuity_plan,
                request=request,
                broker_evidence=validation.broker_evidence,
                bundle=bundle,
                proposal=proposal,
            )
            if continuity_binding_error is not None:
                if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                    if activation_deadline_exceeded():
                        append_activation_completion("DEADLINE_EXCEEDED")
                        return self._blocked(
                            history,
                            telemetry,
                            round_index,
                            "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                        )
                    append_activation_completion("HOST_BINDING_BLOCK")
                return self._finish(
                    telemetry=telemetry,
                    history=history,
                    rounds=round_index,
                    decision=TraderDecision.NO_TRADE,
                    proposal=None,
                    position_action=None,
                    accepted=False,
                    validation="BLOCK",
                    reason_codes=(continuity_binding_error,),
                    broker_validation=validation.broker_evidence,
                )
            if phase_before_turn.phase is ResearchPhase.FAST_ACTIVATION:
                if activation_deadline_exceeded():
                    append_activation_completion("DEADLINE_EXCEEDED")
                    return self._blocked(
                        history,
                        telemetry,
                        round_index,
                        "FAST_ACTIVATION_DEADLINE_EXCEEDED",
                    )
                append_activation_completion(decision.value)
            return self._finish(
                    telemetry=telemetry,
                    history=history,
                rounds=round_index,
                decision=decision,
                proposal=proposal,
                position_action=None,
                accepted=True,
                validation="PASS",
                reason_codes=tuple(turn.reason_codes),
                broker_validation=validation.broker_evidence,
                economic_accountability=turn.economic_accountability,
                continuity_plan=turn.continuity_plan,
                continuity_reviews=tuple(turn.continuity_reviews),
            )

        return self._blocked(history, telemetry, round_index, "RESEARCH_ROUND_LIMIT_REACHED")

    @staticmethod
    def _validate_economic_accountability_turn(
        turn: AutonomousTurn,
        *,
        bundle: TraderInputBundle,
        history: Sequence[Mapping[str, Any]] = (),
        feedback_policy: dict[str, Any] | None = None,
    ) -> str | None:
        if turn.mode is AutonomousTurnMode.RESEARCH:
            if turn.economic_accountability is not None:
                return "ECONOMIC_ACCOUNTABILITY_FORBIDDEN_DURING_RESEARCH"
        elif bundle.multi_sleeve_v4_active and turn.economic_accountability is None:
            return "ECONOMIC_ACCOUNTABILITY_REQUIRED"
        return _validate_paper_selection(
            turn, bundle, history, feedback_policy,
        ) or validate_economic_feedback_turn(turn, feedback_policy, history=history, bundle=bundle)

    @staticmethod
    def _validate_new_proposal_host_bindings(
        plan: CodexOrderContinuityPlan | None,
        *,
        request: InvocationRequest,
        broker_evidence: dict[str, Any],
        bundle: TraderInputBundle | None = None,
        proposal: AutonomousTradeProposal | None = None,
    ) -> str | None:
        if plan is None:
            return None
        what_if = broker_evidence.get("what_if")
        host = (
            what_if.get("continuity_host_bindings")
            if isinstance(what_if, dict)
            else None
        )
        if not isinstance(host, dict):
            return "CONTINUITY_PLAN_HOST_BINDING_EVIDENCE_MISSING"
        binding = plan.order_binding
        expected_order_ref = (
            f"{EXPERIMENT_ORDER_PREFIX}-a-{request.decision_cycle_id[-12:]}"
        )
        if any(
            (
                binding.order_ref != expected_order_ref,
                binding.account_identity_sha256
                != host.get("account_identity_sha256"),
                binding.contract_identity_sha256
                != host.get("contract_identity_sha256"),
                binding.execution_client_id
                != host.get("execution_client_id"),
            )
        ):
            return "CONTINUITY_PLAN_HOST_BINDING_MISMATCH"
        if plan.schema == "CODEX_ORDER_CONTINUITY_PLAN_V4":
            from .continuity_binding import build_v4_new_proposal_bindings

            if bundle is None or proposal is None:
                return "V4_CONTINUITY_HOST_EVIDENCE_REQUIRED"
            try:
                expected = build_v4_new_proposal_bindings(bundle, proposal, what_if, expected_order_ref)
            except ValueError:
                return "V4_CONTINUITY_HOST_EVIDENCE_REQUIRED"
            values = plan.model_dump(mode="json")
            if any(values.get(key) != value for key, value in expected.items()):
                return "V4_CONTINUITY_HOST_BINDING_MISMATCH"
        return None

    @staticmethod
    def _validate_continuity_turn(
        turn: AutonomousTurn,
        *,
        request: InvocationRequest,
        bundle: TraderInputBundle,
    ) -> str | None:
        plan = turn.continuity_plan
        required = bool(
            bundle.continuity_context.get("authority_contract_required", False)
        )
        decision = turn.decision or TraderDecision.NO_TRADE
        if decision == TraderDecision.CANCEL_ORDER and plan is not None:
            return "CONTINUITY_PLAN_FORBIDDEN_FOR_CANCEL"
        if required and decision in {
            TraderDecision.PROPOSE_TRADE,
            TraderDecision.MODIFY_ORDER,
        } and plan is None:
            return "CONTINUITY_PLAN_REQUIRED"
        if plan is None:
            return None
        if decision not in {
            TraderDecision.PROPOSE_TRADE,
            TraderDecision.MODIFY_ORDER,
            TraderDecision.NO_TRADE,
        }:
            return "CONTINUITY_PLAN_DECISION_MISMATCH"
        if (
            plan.decision_cycle_id != request.decision_cycle_id
            or plan.invocation_id != request.invocation_id
            or plan.input_bundle_sha256 != bundle.sha256
            or plan.created_by_model != request.actual_model
        ):
            return "CONTINUITY_PLAN_PROVENANCE_MISMATCH"
        if plan.model_attestation_sha256 != sha256_json(
            {"actual_model": request.actual_model}
        ):
            return "CONTINUITY_PLAN_MODEL_ATTESTATION_MISMATCH"
        context = bundle.continuity_context
        for field in (
            "epoch_id",
            "definition_sha256",
            "clock_event_sha256",
            "owner_authorization_sha256",
        ):
            expected = context.get(field)
            if expected is not None and getattr(plan, field) != expected:
                return "CONTINUITY_PLAN_AUTHORITY_BINDING_MISMATCH"
        if decision == TraderDecision.PROPOSE_TRADE:
            if turn.proposal is None:
                return "CONTINUITY_PLAN_PROPOSAL_MISSING"
            proposal_hash = sha256_json(turn.proposal)
            if (plan.order_binding.original_tif != (turn.proposal.time_in_force or TimeInForce.DAY)
                    or plan.order_binding.original_good_till_date_utc != turn.proposal.good_till_date_utc):
                return "CONTINUITY_PLAN_ORDER_SEMANTICS_MISMATCH"
            if (
                plan.order_binding.binding_type != OrderBindingType.NEW_PROPOSAL
                or plan.order_binding.proposal_sha256 != proposal_hash
                or plan.order_binding.original_intent_sha256 != proposal_hash
            ):
                return "CONTINUITY_PLAN_PROPOSAL_MISMATCH"
            return None
        if plan.order_binding.binding_type != OrderBindingType.EXISTING_ORDER:
            return "CONTINUITY_PLAN_ORDER_BINDING_MISMATCH"
        action = turn.open_order_action
        if decision == TraderDecision.MODIFY_ORDER:
            if action is None or (
                plan.order_binding.order_ref != action.order_ref
                or plan.order_binding.ibkr_order_id != action.order_id
                or plan.order_binding.perm_id != action.perm_id
                or plan.order_binding.execution_client_id != action.client_id
                or plan.order_binding.contract_identity_sha256
                != sha256_json({"conId": action.contract_id})
            ):
                return "CONTINUITY_PLAN_ORDER_BINDING_MISMATCH"
            if plan.order_binding.original_intent_sha256 != sha256_json(action):
                return "CONTINUITY_PLAN_ACTION_MISMATCH"
            return None
        matches = [
            item
            for item in bundle.open_orders_snapshot
            if str(item.get("orderRef") or "") == plan.order_binding.order_ref
            and int(item.get("orderId") or 0)
            == int(plan.order_binding.ibkr_order_id or 0)
            and int(item.get("permId") or 0)
            == int(plan.order_binding.perm_id or 0)
            and int(item.get("clientId") or -1)
            == plan.order_binding.execution_client_id
        ]
        if len(matches) != 1:
            return "CONTINUITY_PLAN_ORDER_BINDING_MISMATCH"
        return None

    def _blocked(
        self,
        history: list[dict[str, Any]],
        telemetry: ResearchTelemetryAccumulator,
        rounds: int,
        reason: str,
    ) -> AutonomousResearchOutcome:
        return self._finish(
            telemetry=telemetry,
            history=history,
            rounds=rounds,
            decision=TraderDecision.NO_TRADE,
            proposal=None,
            position_action=None,
            accepted=False,
            validation="BLOCK",
            reason_codes=(reason,),
        )

    @staticmethod
    def _finish(
        *,
        telemetry: ResearchTelemetryAccumulator,
        history: list[dict[str, Any]],
        rounds: int,
        decision: TraderDecision,
        proposal: AutonomousTradeProposal | None,
        position_action: AutonomousPositionAction | None,
        accepted: bool,
        validation: str,
        reason_codes: tuple[str, ...],
        broker_validation: dict[str, Any] | None = None,
        economic_accountability: EconomicDecisionAccountability | None = None,
        open_order_action: AutonomousOpenOrderAction | None = None,
        continuity_plan: CodexOrderContinuityPlan | None = None,
        continuity_reviews: tuple[ContinuityReview, ...] = (),
    ) -> AutonomousResearchOutcome:
        declared: dict[str, Any] | None = None
        malformed_attribution = False
        for item in reversed(history):
            if item.get("type") != "model_turn":
                continue
            payload = item.get("payload")
            if isinstance(payload, dict):
                raw_attribution = payload.get("advisory_prior_attribution")
                if raw_attribution is not None:
                    try:
                        declared = AdvisoryPriorAttribution.model_validate(
                            json.loads(str(raw_attribution))
                        ).model_dump(mode="json")
                    except (json.JSONDecodeError, TypeError, ValueError, ValidationError):
                        malformed_attribution = True
            break
        attribution_payload: dict[str, Any] = {
            "schema": "CODEX_ADVISORY_PRIOR_ATTRIBUTION_V1",
            "prior_id": TRADING_SKILL_KITS_PRIOR_ID,
            "status": "UNDECLARED",
            "considered_prior_ids": [],
            "applied_prior_ids": [],
            "rejected_prior_ids": [],
            "impact_summary": "No advisory-prior attribution was declared; decision validity is unchanged.",
        }
        if declared is not None:
            attribution_payload.update(declared)
        elif malformed_attribution:
            attribution_payload["reason_code"] = "MALFORMED_ATTRIBUTION_IGNORED"
        history.append({
            "round": rounds,
            "type": "research_prior_attribution",
            "payload": attribution_payload,
        })
        history.append({
            "round": rounds,
            "type": "research_telemetry_summary",
            "payload": telemetry.summary(),
        })
        transcript_hash = sha256_json(history)
        return AutonomousResearchOutcome(
            accepted=accepted,
            validation=validation,
            decision=decision,
            proposal=proposal,
            position_action=position_action,
            open_order_action=open_order_action,
            reason_codes=reason_codes,
            rounds=rounds,
            transcript=history,
            transcript_sha256=transcript_hash,
            broker_validation=broker_validation or {},
            economic_accountability=economic_accountability,
            continuity_plan=continuity_plan,
            continuity_reviews=continuity_reviews,
        )

