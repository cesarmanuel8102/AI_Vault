"""Recorder de una sesión VWAP PAPER. CLI y archivos descritos en RECORDER.md."""
import argparse
import asyncio
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import exchange_calendars as xcals
import bil
import economia
from recorder_ib import CLIENT_ID, HOST, PORT, Paper, pick_legs
from senales import Barra, Controles, ET, PASO, Sesion

SYMS = ("SPY", "IWM")
MIN = timedelta(minutes=1)
HOUR = 60 * MIN
FIRST = date(2026, 12, 21)  # first XNYS session after frozen commit
PRIVATE = Path("D:/Day1_VWAP_Shadow/datos")
COMMIT = "87dd79b9031ba8c2f05b68a9a02db94fad6c1e75"


def now():
    return datetime.now(timezone.utc)


async def until(at):
    while (seconds := (at - now()).total_seconds()) > 0:
        await asyncio.sleep(min(30, seconds))


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


class Archive:
    def __init__(self, root, day):
        self.root = root
        self.folder = root / day.isoformat()
        self.folder.mkdir(parents=True, exist_ok=False, mode=0o700)
        self.last = {}
        if os.name == "nt":
            # Restrict new evidence before the first write, even on a shared drive.
            sid = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"],
                                          text=True).strip().split('","')[-1].strip('"')
            subprocess.run(["icacls", str(self.folder), "/inheritance:r", "/grant:r",
                            f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F"],
                           check=True, capture_output=True)

    def put(self, stream, **fields):
        row = dict(fields, written_utc=now().isoformat(), previous=self.last.get(stream))
        row.pop("sha256", None)
        if stream == "avisos":
            row["notice_ts"] = row["written_utc"]
            row["close_to_notice_ms"] = 1000 * (datetime.fromisoformat(row["notice_ts"])
                                                - datetime.fromisoformat(row["E"])).total_seconds()
        row["sha256"] = hashlib.sha256(encode(row)).hexdigest()
        with (self.folder / (stream + ".jsonl")).open("ab") as f:
            f.write(encode(row) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.last[stream] = row["sha256"]
        return row


def read_stream(folder, stream):
    path = folder / (stream + ".jsonl")
    if not path.exists():
        return
    prev = None
    with path.open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            digest = row.pop("sha256")
            if row["previous"] != prev or hashlib.sha256(encode(row)).hexdigest() != digest:
                raise ValueError(f"cadena de evidencia inválida en {path}")
            prev = digest
            yield row


def previous_sessions(cal, day):
    d = day.isoformat()
    prev = []
    for _ in range(5):
        d = cal.previous_session(d).date().isoformat()
        prev.append(d)
    return prev[::-1]


def queues(cal, day, archive):
    qs = {s: Controles(s) for s in SYMS}
    # Replay decisions only, advancing the clock even on days with no recorder.
    expired = {}
    for label in cal.sessions_in_range(FIRST.isoformat(), day.isoformat()):
        d = label.date()
        for q in qs.values():
            for eid in q.abrir(d):
                expired[eid] = d.isoformat()
        if d < day:
            for row in read_stream(archive.root / d.isoformat(), "controles_vencidos"):
                expired.pop(row["event_id"], None)
            for row in read_stream(archive.root / d.isoformat(), "avisos"):
                expected = qs[row["etf"]].registrar(row["registro"])
                if row["rol"] == "control" and expected != row["event_id"]:
                    raise ValueError("asignación previa inconsistente")
    for eid, expired_day in expired.items():
        archive.put("controles_vencidos", event_id=eid, vencido=expired_day)
    return qs


def err(exc):
    return f"{type(exc).__name__}: {exc}"


async def observed(awaitable, missing, name):
    try:
        return await awaitable
    except Exception as exc:
        missing[name] = err(exc)
        return None


async def quote(paper, contract, at, missing, label, notice_ts):
    if contract is None:
        missing[label] = "sin_contrato"
        return []
    open_window = now() < at + MIN
    q = await observed(paper.quote(contract, at, notice_ts), missing, label)
    if q is None and open_window:
        # History can end before the first valid update while the minute is open.
        await until(at + MIN + timedelta(seconds=2))
        q = await observed(paper.quote(contract, at, notice_ts), missing, label)
    if q:
        missing.pop(label, None)
    return [q] if q else []


async def measure(paper, archive, notice, catalogs):
    e = datetime.fromisoformat(notice["E"])
    notice_ts = datetime.fromisoformat(notice["notice_ts"])
    sym = notice["etf"]
    chosen = {}
    expiry = None
    for stage, at in (("snapshots", e), ("resultados", e + HOUR)):
        await until(at + timedelta(seconds=4))
        missing = {}
        result = dict(notice) if stage == "snapshots" else {"id": notice["id"], "notice_ts": notice["notice_ts"]}
        result["faltantes"] = dict(notice["faltantes"]) if stage == "snapshots" else {}
        if stage == "snapshots" and now() >= e + HOUR:
            missing["entrada"] = "equipo_detenido_hasta_horizonte"
        else:
            etf, cash = await asyncio.gather(
                quote(paper, paper.stocks.get(sym), at, missing, "etf", notice_ts),
                quote(paper, paper.stocks.get("BIL"), at, missing, "bil_quote", notice_ts))
            result.update(etf_nbbo=etf, bil_quote=cash)
            if notice["rol"] == "evento":
                if stage == "snapshots":
                    catalog = catalogs.get(sym)
                    if catalog is None:
                        missing["cadena"] = "sin_catalogo_verificado"
                    else:
                        _, expiry, sides = catalog
                        side = sides["C" if notice["direccion"] == 1 else "P"]
                        result["cadena"] = {expiry: {k: [] for k in side}} if expiry else {}
                        if expiry and not side:
                            missing["strikes"] = "sin_detalles_para_derecho"
                        if etf and side:
                            keys = pick_legs(side, etf[0]["bid"], etf[0]["ask"], notice["direccion"])
                            chosen = {k: side[k] for k in keys}
                elif expiry:
                    result["cadena"] = {expiry: {}}

                async def leg(k, contract):
                    qs = await quote(paper, contract, at, missing, f"nbbo_{k}", notice_ts)
                    if stage == "snapshots":
                        info = await observed(paper.option_info(contract, e), missing, f"meta_{k}")
                        result.setdefault("option_metadata", {})[k] = info
                        for field in ("oi", "delta", "iv", "volumen"):
                            if (info or {}).get(field) is None:
                                missing[f"{field}_{k}"] = "no_observado"
                        if qs and info:
                            qs[0].update(info)
                    result["cadena"][expiry][k] = qs
                await asyncio.gather(*(leg(k, c) for k, c in chosen.items()))
        if stage == "snapshots" and now() >= e + HOUR:
            # A suspended laptop must never insert entry evidence after the outcome.
            result = dict(notice, faltantes=dict(notice["faltantes"]))
            missing["entrada"] = "archivo_entrada_tardio"
            chosen = {}
        result["faltantes"].update(missing)
        result["stage"] = "entrada" if stage == "snapshots" else "salida"
        groups = {"ETF": result.get("etf_nbbo"), "BIL": result.get("bil_quote")}
        groups.update({k: qs for side in (result.get("cadena") or {}).values()
                       for k, qs in side.items() if k in chosen})
        result["quote_before_notice"] = {
            name: qs[0].get("source_ts_before_notice") if qs else None
            for name, qs in groups.items()}
        archive.put(stage, **result)


async def session(day, private, cal, paper):
    op = cal.session_open(day.isoformat()).to_pydatetime().astimezone(ET)
    close = cal.session_close(day.isoformat()).to_pydatetime().astimezone(ET)
    archive = Archive(private / "vwap", day)
    archive.put("sesion", estado="inicio", apertura=op.isoformat(), cierre=close.isoformat(),
                preregistro_commit=COMMIT, client_id=CLIENT_ID, puerto=PORT, senales=None)
    machines = {s: Sesion(s, day, close.time()) for s in SYMS}
    tasks = []
    counts = {s: Counter() for s in SYMS}
    valid = Counter()
    failures = Counter()
    ended = False
    catalogs = {}
    borrow = {}
    subscriptions = []
    try:
        if now() >= close:
            raise ValueError("arranque_posterior_al_cierre")
        qs = queues(cal, day, archive)
        prev = previous_sessions(cal, day)
        await until(op - 10 * MIN)
        for attempt in range(5):
            try:
                await paper.connect()
                break
            except Exception as exc:
                paper.ib.disconnect()
                archive.put("incidencias", campo="gateway", intento=attempt+1, motivo=err(exc))
                if attempt == 4 or now() >= op:
                    raise RuntimeError("gateway_inaccesible") from exc
                await until(min(op, now() + 2 * MIN))
        for sym, reason in paper.qualification_errors.items():
            archive.put("incidencias", campo="contrato", etf=sym, motivo=reason)
        try:
            rate = bil.load_yield(private, now())
        except Exception as exc:
            rate = None
            archive.put("incidencias", campo="bil_yield", motivo=err(exc))
        archive.put("insumos", bil=rate)
        async def catalog(sym):
            missing = {}
            cat = await observed(paper.chain(sym, day), missing, "cadena")
            if cat:
                expiries, expiry, sides = cat
                archive.put("cadenas", etf=sym, vencimientos=expiries, vencimiento=expiry,
                            strikes={r: {k: c.conId for k, c in side.items()} for r, side in sides.items()})
                catalogs[sym] = cat
            else:
                archive.put("incidencias", etf=sym, faltantes=missing)
        tasks.extend(asyncio.create_task(catalog(s)) for s in SYMS)

        def update_borrow(t):
            if t.marketDataType == 1 and any(x.tickType == 89 for x in t.ticks):
                stamp = now()
                if op <= stamp < close and t.shortableShares >= 0:
                    borrow[t.contract.symbol] = dict(ts=stamp.isoformat(), acciones=t.shortableShares,
                                                     tasa=None, prestable=None)
        for sym in SYMS:
            if sym in paper.stocks:
                ticker = paper.ib.reqMktData(paper.stocks[sym], "236", False, False)
                ticker.updateEvent += update_borrow
                subscriptions.append(ticker)

        async def collect_symbol(sym):
            m = machines[sym]
            start = op
            while start < close:
                end = start + PASO
                await until(end + timedelta(seconds=2))
                reasons = {}
                bar = await observed(paper.bar(sym, start), reasons, "barra")
                timely = now() < end + MIN
                if not timely:
                    m.fallo("observacion_tardia")
                if bar:
                    b = Barra(**bar)
                    if b.error() is None:
                        valid[sym] += 1
                    records = m.ingerir(b, observado=now())
                    point = m.puntos[-1] if m.puntos and m.puntos[-1].barra.inicio == start else None
                    archive.put("barras", etf=sym, **dict(bar, inicio=start.isoformat()),
                                vwap=point.vwap if point else None, sigma=point.sigma if point else None,
                                z=point.z if point else None,
                                motivo=b.error(), oportuna=timely)
                else:
                    m.fallo("barra_ausente")
                    records = []
                    archive.put("barras", etf=sym, inicio=start.isoformat(), datos=None, faltantes=reasons)
                for reg in records:
                    counts[sym][reg["tipo"]] += 1
                    if reg["tipo"] not in ("CONTROL", "VWAP"):
                        archive.put("suprimidas", registro=reg)
                        continue
                    matched = qs[sym].registrar(reg)
                    event = reg["tipo"] == "VWAP"
                    p = borrow.get(sym)
                    if p and datetime.fromisoformat(p["ts"]) >= end:
                        p = None
                    missing = {}
                    if rate is None:
                        missing["bil_yield"] = "sin_yield_verificado"
                    if reg["d"] == -1:
                        missing["prestamo"] = "localizacion_y_tasa_no_verificadas"
                    notice = dict(id=reg["id"], registro=reg, etf=sym, direccion=reg["d"],
                                  E=reg["E"], periodo="prospectivo", rol="evento" if event else "control",
                                  event_id=reg["id"] if event else matched, cubeta_rv60=reg["cubeta"],
                                  sesiones_previas=prev, prestamo=p if reg["d"] == -1 else None,
                                  bil=[dict(rate, tasa=rate["annual_rate"], ts=rate["captured_utc"])] if rate else [],
                                  brazos=["ETF","VERTICAL","BIL"] if event else ["ETF"], faltantes=missing)
                    sealed = archive.put("avisos", **notice)
                    notice["aviso_sha256"] = sealed["sha256"]
                    notice["notice_ts"] = sealed["notice_ts"]
                    notice["close_to_notice_ms"] = sealed["close_to_notice_ms"]
                    tasks.append(asyncio.create_task(measure(paper, archive, notice, catalogs)))
                start = end

        collectors = [asyncio.create_task(collect_symbol(s)) for s in SYMS]
        tasks.extend(collectors)
        await asyncio.gather(*collectors)
        await asyncio.gather(*tasks)
        ended = True
    except Exception as exc:
        archive.put("incidencias", campo="sesion", motivo=err(exc))
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for ticker in subscriptions:
            if paper.ib.isConnected():
                paper.ib.cancelMktData(ticker.contract)
        paper.ib.disconnect()
        snapshots = {r["id"] for r in read_stream(archive.folder, "snapshots")}
        results = {r["id"] for r in read_stream(archive.folder, "resultados")}
        for notice in read_stream(archive.folder, "avisos"):
            for stream, ids in (("snapshots", snapshots), ("resultados", results)):
                if notice["id"] not in ids:
                    archive.put(stream, **dict(notice, faltantes={**notice["faltantes"], stream:"sesion_interrumpida"}))
        for stream in ("snapshots","resultados"):
            (archive.folder / (stream+".jsonl")).touch(exist_ok=True)
            for r in read_stream(archive.folder, stream):
                failures[r["id"]] += len(r["faltantes"])
        heads = dict(archive.last)
        for s, m in machines.items():
            missing = m.finalizar()
            complete = ended and missing is None
            archive.put("sesion", etf=s, sellos_archivo=heads, estado="completa" if complete else "incompleta",
                        barras_esperadas=int((close-op)/PASO), barras_validas=valid[s],
                        primer_fallo=missing, estados=dict(m.conteos), observados=dict(counts[s]),
                        senales=counts[s]["VWAP"] if complete else None,
                        campos_faltantes=sum(n for k,n in failures.items() if f"-{s}-" in k))
    return 0 if ended and all(m.error is None for m in machines.values()) else 2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-dir", type=Path, default=PRIVATE)
    p.add_argument("--session", type=date.fromisoformat, default=now().astimezone(ET).date())
    p.add_argument("--preflight", action="store_true")
    a = p.parse_args(argv)
    cal = xcals.get_calendar("XNYS")
    root = a.private_dir.resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[4]):
        p.error("el archivo privado debe quedar fuera del worktree")
    trading = cal.is_session(a.session.isoformat())
    if a.preflight:
        try:
            stored = bil.load_yield(root, now())
            yield_status = "disponible" if stored else "ausente"
        except (OSError, ValueError, TypeError, KeyError) as exc:
            yield_status = err(exc)
        print(json.dumps(dict(session=str(a.session), sesion_xnys=trading,
              bil_archivado_al_preflight=yield_status, sesion_ya_iniciada=(root/"vwap"/str(a.session)).exists(),
              apertura=str(cal.session_open(str(a.session))) if trading else None,
              cierre=str(cal.session_close(str(a.session))) if trading else None,
              private_dir=str(root), directorio_existe=root.is_dir(),
              endpoint=f"{HOST}:{PORT}", client_id=CLIENT_ID, economia=economia.calcular.__name__)))
        return 0
    if not trading:
        print("XNYS cerrado; sin sesión.")
        return 0
    if a.session != now().astimezone(ET).date() or a.session < FIRST:
        p.error("la captura exige la sesión XNYS actual posterior al commit del prerregistro")
    return asyncio.run(session(a.session, root, cal, Paper()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
