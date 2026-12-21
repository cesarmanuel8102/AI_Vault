"""Lanzador de observación de usuario. Un proceso local por sesión XNYS."""
import argparse
import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import bil
import economia
from recorder import FIRST, ET, Paper, read_stream, session
import exchange_calendars as xcals


def report(root, through, cal):
    """Coverage uses the entire calendar even when the host was off for a session."""
    snapshots, outcomes, coverage = [], [], []
    for label in cal.sessions_in_range(FIRST.isoformat(), through.isoformat()):
        folder = root / "vwap" / label.date().isoformat()
        statuses = {s["etf"]: s for s in read_stream(folder, "sesion") if s.get("etf")}
        for ticker in ("SPY", "IWM"):
            entry = statuses.get(ticker)
            coverage.append(dict(dia=str(label.date()), etf=ticker,
                                 estado=entry["estado"] if entry else "sin_cierre_de_sesion",
                                 senales=entry.get("senales") if entry else None))
        entries = list(read_stream(folder, "snapshots"))
        exits = list(read_stream(folder, "resultados"))
        ids = {e["id"] for e in entries}
        for notice in read_stream(folder, "avisos"):
            if notice["id"] not in ids:
                # For abrupt shutdown, retain sealed opportunity, mark missing entry data.
                entries.append({**notice, "faltantes": {"entrada": "sin_snapshot_sellado"}})
        snapshots.extend(entries)
        outcomes.extend(exits)
    return {"cobertura": coverage, "informe": economia.tabla(economia.calcular(snapshots, outcomes))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    root = args.private_dir.resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[4]):
        raise ValueError("El directorio privado debe quedar fuera del repositorio")
    now = datetime.now(timezone.utc)
    day = now.astimezone(ET).date()
    cal = xcals.get_calendar("XNYS")
    if day < FIRST or not cal.is_session(day.isoformat()):
        return 0
    log_dir = root / "informes"
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    logging.basicConfig(filename=log_dir / f"{stamp}.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    rc = 0
    if not args.report_only:
        try:
            bil.capture(root)
        except Exception:
            logging.exception("No se actualizó el yield. Solo se admite un respaldo vigente.")
        try:
            rc = asyncio.run(session(day, root, cal, Paper()))
        except Exception:
            logging.exception("Fallo de sesión; se conserva el archivo privado y su cobertura.")
            rc = 2
    if datetime.now(timezone.utc) >= cal.session_close(day.isoformat()).to_pydatetime() or rc:
        result = report(root, day, cal)
        with (log_dir / f"{stamp}-resumen.json").open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, default=float, allow_nan=False)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
