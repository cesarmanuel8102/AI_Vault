"""Deterministic mechanical reference (arm C) for the Day1 screener trial.

Operates on the same frozen ranking as arms A/B, using the same cost rules and
normalized notional. Only direct instruments (STK/ETF/CRYPTO) are eligible; the
comparison A/B-vs-C is therefore limited to the common direct-instrument universe.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any


DIRECT_TYPES = {"STK", "ETF", "CRYPTO"}


def _is_direct(entry: dict[str, Any]) -> bool:
    return entry.get("is_direct") is True and str(entry.get("sec_type", "")).upper() in DIRECT_TYPES


def mechanical_entries(ranking_entries: list[dict[str, Any]], protocol: dict[str, Any]) -> list[dict[str, Any]]:
    cfg = protocol["mechanical"]
    top_n = int(cfg.get("top_n", 3))
    min_score = Decimal(str(cfg.get("min_score", "0")))
    direction = cfg.get("direction", "LONG").upper()

    candidates = [
        e for e in ranking_entries
        if _is_direct(e)
        and str(e.get("direction", "")).upper() == direction
        and Decimal(str(e.get("score", 0))) >= min_score
    ]
    return candidates[:top_n]
