"""Reconcile the published mixed-asset ledger and vary only observed spread cash costs.

This is a fixed-fill cash sensitivity, not a rerun of the trading strategy. Expiry
and physical-delivery cash flows are retained exactly. Missing quotes on those
events mean UNKNOWN, not a zero observed spread. No broker/network access.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import median

D = Decimal
ZERO = D("0")
PINNED_COMMIT = "8bd3474df8bedb62048de0ca12ddc55a54c5e508"
SOURCE_HASHES = {
    "comparacion.csv": "1348ae4b9c4cfd98c79710439d05c58b8a526f16f996f6ff66d8f99b48ef0f65",
    "operaciones.csv": "651a8963a1a0d7efd753504c862d3e2d26012ab4899a287ff26a76f106d54c4e",
    "fills_qc.csv": "1a541808261d147e241d58a65edc773b354c5a6c6604913de752caa777b854c3",
    "corridas_nativas.json": "a55fbe4c5836b7d8d6cf5d4a1118a788e575707ed139b998a6225162f2e8a6d7",
}
FROZEN_EVENTS = {"VENCIMIENTO", "ENTREGA_ACCIONES"}
FACTORS = (D("0.75"), D("1.00"), D("1.25"), D("1.50"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    try:
        result = D(str(value).replace("$", "").replace(",", ""))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("invalid numeric amount") from exc
    require(result.is_finite(), "nonfinite numeric amount")
    return result


def near(actual, expected, label, tolerance=D("0.000001")):
    require(abs(actual - expected) <= tolerance, f"{label}: {actual} != {expected}")


def fill_attribution(raw):
    """Use multiplier 100 for option events, 1 for linked stock events."""
    quantity, price, fee = (number(raw[k]) for k in ("cantidad", "precio", "comision"))
    multiplier = number(raw["multiplicador"])
    is_option = raw["contrato"] == raw["opcion_origen"]
    require(multiplier == (100 if is_option else 1), "wrong contract multiplier")
    require(quantity != 0 and quantity == quantity.to_integral_value(), "invalid quantity")
    require(price >= 0 and fee >= 0, "negative price or fee")
    timestamp = datetime.fromisoformat(raw["hora_et"])
    require(timestamp.tzinfo is not None, "execution timestamp lacks timezone")
    gross = -quantity * multiplier * price
    frozen = raw["motivo"] in FROZEN_EVENTS
    if frozen:
        require(not raw["bid_envio"] and not raw["ask_envio"], "unexpected quote on frozen event")
        if raw["motivo"] == "VENCIMIENTO":
            require(is_option and quantity < 0, "invalid option expiry event")
        else:
            require(not is_option, "physical delivery must use stock multiplier")
        bid = ask = midpoint_cash = spread = extra = None
    else:
        require(bool(raw["bid_envio"]) and bool(raw["ask_envio"]), "missing market-fill quote")
        bid, ask = number(raw["bid_envio"]), number(raw["ask_envio"])
        require(ask >= bid > 0, "invalid or crossed quote")
        midpoint_cash = -quantity * multiplier * (bid + ask) / 2
        spread = abs(quantity) * multiplier * (ask - bid) / 2
        side = ask if quantity > 0 else bid
        extra = quantity * multiplier * (price - side)
        near(midpoint_cash - spread - extra, gross, "fill attribution")
    return {"portfolio": raw["cartera"], "contract": raw["contrato"],
            "origin": raw["opcion_origen"], "order": raw["orden"],
            "time_et": raw["hora_et"], "reason": raw["motivo"],
            "quantity": quantity, "multiplier": multiplier, "price": price,
            "fee": fee, "bid": bid, "ask": ask, "gross_cashflow": gross,
            "net_cashflow": gross - fee, "midpoint_cashflow": midpoint_cash,
            "spread_cost": spread, "additional_execution_cost": extra,
            "quote_status": "UNKNOWN_FROZEN_EVENT" if frozen else "OBSERVED_AT_ORDER_SEND",
            "is_option": is_option}


def stressed_cashflow(fill, factor):
    factor = number(factor)
    require(factor >= 0, "negative spread factor")
    # None is preserved in the ledger; zero here means no adjustment to that event.
    adjustment = ZERO if fill["spread_cost"] is None else (factor - 1) * fill["spread_cost"]
    return fill["net_cashflow"] - adjustment


def reconcile_rows(comparisons, operations, raw_fills, runs):
    names = [row["brazo"] for row in comparisons]
    require(len(set(names)) == len(names), "duplicate portfolio")
    run_map = {row["corrida"]: row for row in runs}
    require(len(run_map) == len(runs), "duplicate QC run")
    fills = [fill_attribution(row) for row in raw_fills]
    seen, inventory = set(), defaultdict(Decimal)
    by_portfolio, by_origin = defaultdict(list), defaultdict(list)
    for fill in fills:
        require(fill["portfolio"] in names, "fill for unknown portfolio")
        identity = (fill["portfolio"], fill["order"], fill["contract"], fill["time_et"])
        require(identity not in seen, "duplicate execution event")
        seen.add(identity)
        inventory[fill["portfolio"], fill["contract"]] += fill["quantity"]
        by_portfolio[fill["portfolio"]].append(fill)
        by_origin[fill["portfolio"], fill["origin"]].append(fill)
    require(all(value == 0 for value in inventory.values()), "nonzero ending inventory")
    op_seen, op_portfolios, audited_operations = set(), defaultdict(list), []
    for op in operations:
        key = op["brazo"], op["contrato"]
        require(key not in op_seen, "duplicate operation origin")
        op_seen.add(key)
        require(op["brazo"] in names and key in by_origin, "operation without fills")
        linked = by_origin[key]
        entries = [f for f in linked if f["reason"] == "ENTRY"]
        require(len(entries) == 1 and entries[0]["is_option"] and entries[0]["quantity"] > 0,
                "operation requires one positive option entry")
        near(entries[0]["quantity"], number(op["contratos"]), "operation entry quantity")
        gross = sum((f["gross_cashflow"] for f in linked), ZERO)
        fees = sum((f["fee"] for f in linked), ZERO)
        net = gross - fees
        near(gross, number(op["bruto"]), "operation gross")
        near(fees, number(op["comisiones"]), "operation fees")
        near(net, number(op["neto"]), "operation net")
        require(op["brazo"].startswith("baseamplia-") or op["ticker"] == op["elegido_0925"],
                "ranked operation does not match frozen favorite")
        result = {"portfolio": op["brazo"], "origin": op["contrato"], "date": op["fecha"],
                  "gross": gross, "fees": fees, "net": net, "fill_events": len(linked),
                  "outside_top1": op["ticker"] != op["elegido_0925"]}
        op_portfolios[op["brazo"]].append(result)
        audited_operations.append(result)
    require(set(by_origin) == op_seen, "fill origin without published operation")
    portfolios = []
    for comparison in comparisons:
        name = comparison["brazo"]
        require(name in run_map, "portfolio without native QC receipt")
        run, rows, ops = run_map[name], by_portfolio[name], op_portfolios[name]
        stats = run["metricas"]
        require(run["backtestId"] == comparison["qc"], "QC backtest identity mismatch")
        require(len(ops) == int(comparison["entradas"]) == int(stats["Entries"]) == int(stats["Closed"]),
                "portfolio operation count mismatch")
        require(sum(op["net"] > 0 for op in ops) == int(comparison["ganadoras"]), "winner count mismatch")
        expected_worst = number(comparison["peor"]) if comparison["peor"] else None
        require(min((op["net"] for op in ops), default=None) == expected_worst, "worst trade mismatch")
        require(number(stats["Holdings"]) == number(stats["Unrealized"]) == 0, "QC residual holdings")
        gross = sum((f["gross_cashflow"] for f in rows), ZERO)
        fees = sum((f["fee"] for f in rows), ZERO)
        net = gross - fees
        near(fees, number(comparison["fees"]), "portfolio fees")
        near(fees, -number(stats["Fees"]), "QC fees")
        near(net, sum((op["net"] for op in ops), ZERO), "operations versus cash ledger")
        near(net, number(comparison["neto"]), "portfolio net", D("0.011"))
        near(net, number(stats["Net Profit"]), "QC net", D("0.011"))
        quoted = [f for f in rows if f["spread_cost"] is not None]
        unknown = [f for f in rows if f["spread_cost"] is None]
        spread = sum((f["spread_cost"] for f in quoted), ZERO)
        extra = sum((f["additional_execution_cost"] for f in quoted), ZERO)
        frozen_cash = sum((f["gross_cashflow"] for f in unknown), ZERO)
        midpoint_reference = sum((f["midpoint_cashflow"] for f in quoted), ZERO) + frozen_cash
        near(midpoint_reference - spread - extra - fees, net, "portfolio attribution")
        entries = [f for f in rows if f["reason"] == "ENTRY"]
        spreads = [(f["ask"] - f["bid"]) / f["ask"] for f in entries]
        reasons = Counter(f["reason"] for f in rows)
        outside = [op for op in ops if op["outside_top1"]]
        portfolios.append({"name": name, "operations": len(ops), "wins": sum(op["net"] > 0 for op in ops),
            "actual_gross": gross, "actual_fees": fees, "actual_net": net,
            "reported_net": number(comparison["neto"]), "rounding_difference": net - number(comparison["neto"]),
            "known_spread_cost": spread, "additional_execution_cost": extra,
            "midpoint_plus_frozen_events": midpoint_reference,
            "unknown_quote_event_count": len(unknown), "unquoted_event_gross_cashflow": frozen_cash,
            "entry_spread_median": median(spreads) if spreads else None,
            "entry_spread_above_10pct": sum(s > D("0.10") for s in spreads),
            "event_reasons": dict(reasons), "outside_top1_count": len(outside),
            "outside_top1_net": sum((op["net"] for op in outside), ZERO)})
    return {"status": "PASS", "scope": "Published ledger reconciliation; fixed-fill sensitivity is not a strategy backtest",
            "counts": {"portfolios": len(comparisons), "operations": len(operations), "fills": len(fills),
                       "quoted_fills": sum(f["spread_cost"] is not None for f in fills),
                       "unquoted_events": sum(f["spread_cost"] is None for f in fills),
                       "option_events": sum(f["is_option"] for f in fills),
                       "stock_events": sum(not f["is_option"] for f in fills)},
            "portfolios": portfolios, "operations": audited_operations, "ledger": fills}


def reconcile(source):
    source = Path(source)
    inputs = {}
    hashes = {}
    for name in SOURCE_HASHES:
        data = (source / name).read_bytes()
        hashes[name] = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8-sig")
        inputs[name] = json.loads(text) if name.endswith(".json") else list(csv.DictReader(text.splitlines()))
    report = reconcile_rows(inputs["comparacion.csv"], inputs["operaciones.csv"],
                            inputs["fills_qc.csv"], inputs["corridas_nativas.json"])
    matched = hashes == SOURCE_HASHES
    report.update(source_commit=PINNED_COMMIT if matched else None,
                  source_bytes_match_pinned_commit=matched, source_sha256=hashes)
    return report


def as_json(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value).__name__)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    home = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=home.parent / "ampliacion_en_curso")
    parser.add_argument("--output", type=Path, default=home / "evidence" / "accounting")
    args = parser.parse_args()
    report = reconcile(args.input)
    args.output.mkdir(parents=True, exist_ok=True)
    ledger = report.pop("ledger")
    scenarios = []
    for portfolio in report["portfolios"]:
        rows = [row for row in ledger if row["portfolio"] == portfolio["name"]]
        for factor in FACTORS:
            net = sum((stressed_cashflow(row, factor) for row in rows), ZERO)
            scenarios.append({"portfolio": portfolio["name"], "spread_factor": factor,
                "baseline_net": portfolio["actual_net"], "known_spread_cost": portfolio["known_spread_cost"],
                "cash_adjustment": net - portfolio["actual_net"], "scenario_net": net,
                "frozen_unknown_quote_events": portfolio["unknown_quote_event_count"],
                "classification": "CONDITIONAL_FIXED_FILL_CASH_SENSITIVITY"})
    report["scenario_count"] = len(scenarios)
    report["model"] = {
        "formula": "scenario_net = original_net - (factor - 1) * sum(observed_half_spread_cash_cost)",
        "factors": FACTORS, "single_variable": "observed quoted spread cost multiplier",
        "preserved": ["fills", "quantities", "timings", "fees", "additional execution differences",
                      "expiry and physical delivery cash flows"],
        "not_recomputed": ["selection", "signals", "entries", "exits", "position sizes", "capital eligibility", "margin calls"],
        "unknown": "Unquoted expiry/delivery events retain original cash flows; their spread/slippage is not inferred",
        "limitation": "No counterfactual prices or achievable fills are asserted. These are conditional cash overlays."}
    write_csv(args.output / "fill_ledger.csv", ledger)
    write_csv(args.output / "scenarios.csv", scenarios)
    (args.output / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=as_json) + "\n", encoding="utf-8")
    manifest = {"source_commit": report["source_commit"], "inputs": report["source_sha256"],
                "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "artifacts": {name: hashlib.sha256((args.output / name).read_bytes()).hexdigest()
                              for name in ("fill_ledger.csv", "scenarios.csv", "audit.json")}}
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "source_commit": report["source_commit"],
                      "counts": report["counts"], "scenarios": len(scenarios)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
