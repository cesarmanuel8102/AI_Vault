"""Frozen, hashed protocol for the Day1 screener shadow trial.

Values come from docs/superpowers/specs/2026-12-05-day1-screener-shadow-trial-design.md
(including owner decisions in section 12). Any change produces a new hash; the
loader refuses a file whose content or screener source no longer matches.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = "DAY1_SCREENER_SHADOW_TRIAL_PROTOCOL_V1"
PROTOCOL_V2 = "DAY1_SCREENER_SHADOW_TRIAL_PROTOCOL_V2"
V2_SOURCE_FILES = frozenset([
    "ibkr_paper_30d/screener_trial/__init__.py",
    "ibkr_paper_30d/screener_trial/__main__.py",
    "ibkr_paper_30d/screener_trial/budget.py",
    "ibkr_paper_30d/screener_trial/context.py",
    "ibkr_paper_30d/screener_trial/counterfactual.py",
    "ibkr_paper_30d/screener_trial/evaluate.py",
    "ibkr_paper_30d/screener_trial/health.py",
    "ibkr_paper_30d/screener_trial/mechanical.py",
    "ibkr_paper_30d/screener_trial/probe_quotes.py",
    "ibkr_paper_30d/screener_trial/protocol.py",
    "ibkr_paper_30d/screener_trial/runner.py",
    "ibkr_paper_30d/screener_trial/screener.py",
    "ibkr_paper_30d/screener_trial/shadow_toolbox.py",
    "ibkr_paper_30d/screener_trial/snapshot.py",
    "ibkr_paper_30d/autonomous_research.py",
    "ibkr_paper_30d/autonomous_runtime.py",
    "ibkr_paper_30d/autonomy_bootstrap.py",
    "ibkr_paper_30d/autonomy_workspace.py",
    "ibkr_paper_30d/autonomy_toolbox.py",
    "ibkr_paper_30d/canonical.py",
    "ibkr_paper_30d/decision_diagnostics.py",
    "ibkr_paper_30d/economic_feedback.py",
    "ibkr_paper_30d/ibkr_research_tools.py",
    "ibkr_paper_30d/learning_cache.py",
    "ibkr_paper_30d/learning_evaluation.py",
    "ibkr_paper_30d/persistence.py",
    "ibkr_paper_30d/provider_consumption.py",
    "ibkr_paper_30d/reporting.py",
    "ibkr_paper_30d/trader_invocation.py"
])


class ProtocolMismatch(RuntimeError):
    pass


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protocol_sha256(protocol: dict[str, Any]) -> str:
    body = {k: v for k, v in protocol.items() if k != "protocol_sha256"}
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def build_protocol(*, screener_path: str | Path, run_salt: str = "day1-screener-trial-v1-order",
                   aa_salt: str = "day1-screener-trial-v1-aa") -> dict[str, Any]:
    return {
        "schema": PROTOCOL_VERSION,
        "spec": "docs/superpowers/specs/2026-12-05-day1-screener-shadow-trial-design.md",
        "arms": {"A": "agent, current search, no ranking",
                 "B": "agent + advisory ranking in workspace_context['advisory_candidate_screen']",
                 "C": "deterministic mechanical reference on the same ranking, no model call",
                 "AA": "second A invocation on a predefined subset"},
        "model": {"requested_model": "gpt-5.6-sol", "reasoning_effort": "max", "max_rounds": 4,
                  "max_requests_per_round": 8, "timeout_seconds": 600},
        "ibkr": {"host": "127.0.0.1", "port": 4002, "readonly": True, "client_ids": [19950, 19959]},
        "broker_feasibility": "NOT_EVALUATED_READ_ONLY",
        "snapshot": {"source": "latest Day1 trader_input_bundles row, sqlite URI mode=ro",
                     "max_bundle_age_s": 900,
                     "eligibility": ["reconciliation PASS", "kill switch CLEAR", "market_context_available",
                                     ">=1 sleeve entry_eligibility PASS"],
                     "exclude_economics_if_day1_acted_on_bundle": True},
        "context": {"source": "production builders on a consistent SQLite backup in D:, frozen per batch",
                    "freeze_includes": ["workspace_context", "first_process_bootstrap",
                                        "learning_method_definitions", "economic_feedback_policy"],
                    "learning_budget_refresher": "DISABLED_FROZEN"},
        "pairing": {"order": "parity of sha256(run_salt||decision_cycle_id): even -> A first",
                    "run_salt": run_salt, "aa_salt": aa_salt, "aa_modulus": 3,
                    "cache_window_s": 1500, "non_comparable_start_gap_s": 1200, "execution": "SEQUENTIAL"},
        "cache": {"cached_tools": ["QUOTE", "HISTORICAL_BARS", "MARKET_SCANNER", "OPTION_CHAIN", "RESOLVE_CONTRACT",
                                   "NEWS_SEARCH", "ACCOUNT_STATE", "POSITIONS", "OPEN_ORDERS"],
                  "never_cached": ["WORKSPACE", "RUN_RESEARCH_SCRIPT", "QUANTCONNECT", "BROKER_FEASIBILITY"],
                  "errors_cached": False},
        "screener": {
            "regular": {"scanner": {"scan_code": "MOST_ACTIVE", "instrument": "STK", "location_code": "STK.US.MAJOR",
                                    "number_of_rows": 50, "market_cap_above": 100000, "stock_type_filter": "CORP"},
                        "etf_scanner": {"scan_code": "MOST_ACTIVE", "instrument": "STK", "location_code": "STK.US.MAJOR",
                                        "number_of_rows": 50, "stock_type_filter": "ETF"},
                        "quoted_stk": 25, "quoted_etf": 15, "min_price": "5", "max_spread_bps": "15",
                        "return_basis": "last_or_mid vs quote.close (previous close)"},
            "continuous": {"universe": "PAXOS contracts certified in bundle.product_capability_snapshot",
                           "excluded": ["DOGE"], "max_contracts": 8, "max_spread_bps": "20",
                           "return_basis": "mid vs close of completed 1h bar 24h earlier (AGGTRADES)"},
            "score": "return - spread", "tie_breaks": ["lower spread", "symbol ascending"],
            "require_live_market_data_type": 1, "top_n_advisory": 10,
            "coverage_note": "PARTIAL_25_STK_15_ETF_OF_MANDATE_50_PLUS_ETFS",
            "screener_sha256": file_sha256(screener_path),
        },
        "mechanical": {"top_n": 3, "min_score": "0", "direction": "LONG", "instruments": "direct only (STK/ETF/CRYPTO)",
                       "comparison_universe": "common direct-instrument universe"},
        "scoring": {"normalized_notional_usd": "1000", "horizons": ["1h", "4h", "24h", "declared"],
                    "entry": "executable side of verification quote if limit compatible else NO_FILL (net 0, counted)",
                    "exit": "executable side of a live quote with verifiable source time at horizon",
                    "bar_close": "SENSITIVITY_ONLY_INFERENCE",
                    "commissions": {"STK": {"per_share": "0.005", "min": "1", "max_pct_of_value": "0.01"},
                                    "CRYPTO": {"pct_of_notional": "0.0018", "min": "1.75"}},
                    "position_actions": "recorded separately, excluded from comparative net"},
        "executable_standard": {
            "market_data_type": 1, "max_verification_delay_s": 5,
            "verification_quote": "tick-by-tick BidAsk for exact contract, runner-taken, same for A/B/C",
            "family_source_time_status": {"CRYPTO": "UPSTREAM_TBT_1S", "STK": "PENDING_PROBE",
                                          "OPT": "PENDING_PROBE", "BAG": "PENDING_PROBE"},
            "sensitivity_if_receipt_only": {"label": "INFERENCE", "max_receipt_lag_s": 2, "max_age_s": 5},
            "multileg": "legs synchronized within 2 s else INDETERMINATE"},
        "ceilings": {"model_invocations": 14, "ibkr_requests": 800, "historical_bars_per_10min": 20,
                     "screener_requests_per_pair": 60},
        "stop_criteria": ["Day1 failure rate of the activity's failure type above its 2 h pre-activity rate",
                          "Day1 kill switch triggered", "pacing error 162/420 on trial clientIds",
                          "C: free < 2 GB", "any ceiling reached"],
        "uncertainty": {"primary": "discordant pairs", "bootstrap": "clustered by session/day",
                        "min_scorable_proposals_per_arm_descriptive": 30},
    }


def write_protocol(protocol: dict[str, Any], path: str | Path) -> str:
    data = copy.deepcopy(protocol)
    data["protocol_sha256"] = protocol_sha256(data)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return data["protocol_sha256"]


def load_protocol(path: str | Path, *, screener_path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("protocol_sha256") != protocol_sha256(data):
        raise ProtocolMismatch("protocol content does not match its embedded hash")
    if data.get("schema") not in {PROTOCOL_VERSION, PROTOCOL_V2}:
        raise ProtocolMismatch("unsupported protocol schema")
    if data["screener"]["screener_sha256"] != file_sha256(screener_path):
        raise ProtocolMismatch("screener source changed after the protocol was frozen")
    if data["schema"] == PROTOCOL_V2:
        if data.get("live_enabled") is not False:
            raise ProtocolMismatch("V2 is offline only")
        manifest = data.get("source_git_blob_sha1")
        if not isinstance(manifest,dict) or set(manifest)!=V2_SOURCE_FILES:
            raise ProtocolMismatch("V2 source manifest incomplete or unexpected")
        root = Path(screener_path).resolve().parents[2]
        for relative, expected in sorted(manifest.items()):
            source = root/relative
            if root not in source.resolve().parents or source.is_symlink():
                raise ProtocolMismatch("V2 source path invalid: "+relative)
            try:
                raw = source.read_bytes()
                actual = hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
            except OSError as exc:
                raise ProtocolMismatch("V2 source unavailable: "+relative) from exc
            if actual != expected:
                raise ProtocolMismatch("V2 source changed: "+relative)
    return data
