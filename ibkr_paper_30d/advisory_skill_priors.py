from __future__ import annotations

from typing import Any


TRADING_SKILL_KITS_PRIOR_ID = "TRADING_SKILL_KITS_ADVISORY_V1"


def trading_skill_kits_prior() -> dict[str, Any]:
    """Return a bounded, inert summary of the audited trading skill kits.

    The upstream kits are not imported or executed by the PAPER runtime.  This
    payload exposes only reusable research lessons and their limitations.  It
    cannot grant authority, change risk, select a strategy, or create a trade.
    """

    return {
        "prior_id": TRADING_SKILL_KITS_PRIOR_ID,
        "authority": "ADVISORY_NON_BINDING",
        "evidence_scope": "GENERAL_METHODS_NOT_CURRENT_MARKET_EVIDENCE",
        "model_autonomy_preserved": True,
        "broker_connectors_enabled": False,
        "live_trading_authority": False,
        "current_market_evidence": False,
        "requires_strategy": False,
        "requires_instrument": False,
        "requires_universe": False,
        "requires_timeframe": False,
        "requires_signal": False,
        "requires_trade": False,
        "decision_use": (
            "MODEL_MAY_WEIGH_CHALLENGE_IGNORE_COMBINE_OR_SUPERSEDE_WITH_CURRENT_EVIDENCE"
        ),
        "audited_sources": [
            {
                "name": "trader-skill",
                "origin": "https://github.com/Jakeschincariol/trader-skill.git",
                "commit": "5189e79b9a480755a3733ac9713f5353981dbe18",
            },
            {
                "name": "day-trader-skill",
                "origin": "https://github.com/Jakeschincariol/day-trader-skill.git",
                "commit": "3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd",
            },
        ],
        "lessons": [
            {
                "topic": "SOURCE_HIERARCHY",
                "lesson": (
                    "Prefer primary filings, issuer releases, authoritative broker data, and "
                    "current executable quotes. Free aggregators and public feeds can be delayed, "
                    "incomplete, adjusted, or unsuitable as executable evidence."
                ),
            },
            {
                "topic": "DISCOVERY_VERSUS_EXECUTION",
                "lesson": (
                    "Scanners and news can broaden hypotheses, but every candidate still needs "
                    "fresh liquidity, spread, cost, eligibility, and broker-feasibility evidence."
                ),
            },
            {
                "topic": "RISK_AND_BUDGET",
                "lesson": (
                    "State maximum loss, invalidation, sizing economics, and opportunity cost "
                    "before acting; canonical host authority and reconciled sleeve capital remain decisive."
                ),
            },
            {
                "topic": "ENTRY_AND_EXIT",
                "lesson": (
                    "Entry, exit, timing, and technical patterns are hypotheses rather than facts; "
                    "validate them against current data and realistic fill economics."
                ),
            },
            {
                "topic": "DISCLOSURE_LAG",
                "lesson": (
                    "Political disclosures, 13F filings, and similar reports are delayed and must not "
                    "be treated as immediate signals without independent current evidence."
                ),
            },
            {
                "topic": "HISTORICAL_VALIDATION",
                "lesson": (
                    "Backtests and time-machine analysis are useful for falsifying a hypothesis, "
                    "but do not prove a live edge and require out-of-sample and cost-aware validation."
                ),
            },
        ],
        "runtime_exclusions": [
            "trader-broker skill",
            "broker MCP servers",
            "API keys",
            "live-account connections",
            "upstream runtime scripts",
        ],
    }
