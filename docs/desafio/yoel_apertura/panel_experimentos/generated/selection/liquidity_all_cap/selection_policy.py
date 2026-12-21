"""Pure policies for isolated Yoel selection/liquidity experiments.

Timestamps are LEAN's naive algorithm time, explicitly America/New_York.
Quotes must use the same clock. This module sends no orders and fetches no data.
"""
from datetime import datetime
from math import isfinite, isclose

SCHEMA = "yoel-ranked-prefix/v1"


def _limit(k):
    if isinstance(k, bool) or k not in (1, 2):
        raise ValueError("rank_k must be 1 or 2")


def cutoff_for_day(day):
    cutoff = datetime.strptime(day, "%Y%m%d").replace(hour=9, minute=25)
    if cutoff.strftime("%Y%m%d") != day:
        raise ValueError("non-canonical session key")
    return cutoff


def ordered_prefix(scored, family, identities, is_clean, limit=2):
    """Keep original (-score, ticker) ordering and historical split eligibility.

    A clean predicate is evaluated lazily, as in the original winner search.
    No option availability, quote or outcome is an input to this ranking.
    """
    _limit(limit)
    seen = set()
    normalized = []
    for negative_score, name in scored:
        value = float(negative_score)
        if not isfinite(value) or value >= 0 or name in seen or not name:
            raise ValueError("invalid or duplicate scored candidate")
        seen.add(name)
        normalized.append((value, name))
    result = []
    for negative_score, name in sorted(normalized):
        if name in family and is_clean(name):
            sid = str(identities[name])
            if not sid:
                raise ValueError("missing historical security identity")
            result.append([name, sid, -negative_score])
            if len(result) == limit:
                break
    return result


def _validate_records(records, limit):
    if not isinstance(records, list) or len(records) > limit:
        raise ValueError("rank records exceed declared prefix")
    seen_names, seen_ids = set(), set()
    for row in records:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("rank record must be [ticker, sid, score]")
        name, sid, score = row
        if (not isinstance(name, str) or not name or not isinstance(sid, str) or not sid
                or not isfinite(float(score)) or float(score) <= 0
                or name in seen_names or sid in seen_ids):
            raise ValueError("invalid or duplicate rank record")
        seen_names.add(name); seen_ids.add(sid)
    if records != sorted(records, key=lambda x: (-float(x[2]), x[0])):
        raise ValueError("rank records out of deterministic score/ticker order")


def make_day_record(day, asof, families):
    cutoff = cutoff_for_day(day)
    if asof.tzinfo is not None or asof != cutoff:
        raise ValueError("ranking must freeze at 09:25 algorithm time in New York")
    if len(families) != 2:
        raise ValueError("expected expanded cap family and six-ETF reference")
    for rows in families:
        _validate_records(rows, 2)
    return {"asof": asof.isoformat(), "max_input_end": asof.isoformat(),
            "families": [[list(row) for row in rows] for rows in families]}


def assert_top1_parity(days, legacy):
    """Fail closed on source/data revision rather than call a new control equal."""
    if set(days) != set(legacy):
        raise ValueError("reference session coverage differs")
    for day, record in days.items():
        if len(legacy[day]) != 2:
            raise ValueError("legacy reference family mismatch")
        for column, rows in enumerate(record["families"]):
            head = rows[0] if rows else ["", "", 0]
            old = legacy[day][column]
            if (head[:2] != old[:2]
                    or not isclose(float(head[2]), float(old[2]), rel_tol=1e-12, abs_tol=1e-12)):
                raise ValueError("top-1 parity failed for " + day + " column " + str(column))


def load_rank_rows(payload, first, last, column, k, expected_family="cap"):
    """Read immutable versioned prefix or the original top-1 format.

    Returns selected rows and cutoff per session. Legacy cannot supply k=2.
    A versioned file's full prefix is validated even when reading only k=1.
    """
    _limit(k)
    if column not in (0, 1):
        raise ValueError("column must identify cap (0) or reference ETFs (1)")
    if first > last:
        raise ValueError("reversed date interval")
    modern = "schema" in payload
    if modern:
        if (payload["schema"] != SCHEMA or payload.get("timezone") != "America/New_York"
                or payload.get("family") != expected_family or payload.get("rank_limit") != 2):
            raise ValueError("unsupported ranking schema or family")
        days = payload["days"]
    else:
        if k != 1:
            raise ValueError("legacy winner-only object cannot provide rank_k=2")
        days = payload
    selected, cutoffs = {}, {}
    for day, record in days.items():
        cutoff = cutoff_for_day(day)
        if not first <= day <= last:
            continue
        if modern:
            asof = datetime.fromisoformat(record["asof"])
            last_input = datetime.fromisoformat(record["max_input_end"])
            if (asof.tzinfo is not None or last_input.tzinfo is not None
                    or asof != cutoff or last_input > asof):
                raise ValueError("ranking cutoff or input timestamp exceeds 09:25")
            families = record["families"]
            if len(families) != 2:
                raise ValueError("invalid ranking families")
            for rows in families:
                _validate_records(rows, 2)
            rows = families[column][:k]
        else:
            if not isinstance(record, list) or len(record) != 2:
                raise ValueError("invalid legacy ranking")
            row = record[column]
            if row == ["", "", 0]:
                rows = []
            else:
                _validate_records([row], 1)
                rows = [row]
        selected[day] = [list(row) for row in rows]
        cutoffs[day] = cutoff
    return selected, cutoffs


def selected_record(records, ticker, sid, cutoff, decision_time):
    if decision_time.tzinfo is not None or cutoff.tzinfo is not None or decision_time < cutoff:
        raise ValueError("selection requested before frozen cutoff")
    for record in records:
        if record[0] == ticker:
            if record[1] != sid:
                raise ValueError("security identity changed since ranking")
            return record
    return None


def entry_spread_decision(*, bid, ask, quote_time, decision_time,
                          is_fill_forward, bid_size, ask_size, limit=None):
    """LIQ-01: contemporaneous (ask-bid)/ask, equality accepted.

    Disabled mode preserves the incumbent's subsequent depth/sizing logic.
    Enabled mode rejects missing/stale/future/FF quotes and nonpositive sizes.
    Rejection does not return an alternative contract or ranking candidate.
    """
    if limit is None:
        return {"allowed": True, "reason": "disabled", "spread_pct": None}
    if not isfinite(float(limit)) or not 0 < float(limit) <= 1:
        raise ValueError("max_entry_spread_pct must be in (0,1]")
    if quote_time is None or quote_time != decision_time or is_fill_forward:
        return {"allowed": False, "reason": "quote_not_current", "spread_pct": None}
    try:
        b, a, bs, az = map(float, (bid, ask, bid_size, ask_size))
    except (ValueError, TypeError):
        return {"allowed": False, "reason": "invalid_quote", "spread_pct": None}
    if not all(map(isfinite, (b, a, bs, az))) or not 0 < b <= a or min(bs, az) <= 0:
        return {"allowed": False, "reason": "invalid_quote", "spread_pct": None}
    spread = (a - b) / a
    allowed = spread <= float(limit) or isclose(spread, float(limit), rel_tol=0, abs_tol=1e-12)
    return {"allowed": allowed, "reason": "accepted" if allowed else "spread_exceeds_limit",
            "spread_pct": spread}
