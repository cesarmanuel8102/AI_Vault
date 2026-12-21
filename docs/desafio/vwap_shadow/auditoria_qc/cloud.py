"""python cloud.py creates a NEW cloud backtest. --collect PROJECT BT only reads."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from uuid import uuid4

from lean.container import container
from lean.models.api import QCLanguage


ROOT = Path(__file__).resolve().parent
CASES = {"SPY_MAR": 2, "SPY_LOSS": 1, "SPY_APR": 2, "IWM_LOSS": 1, "IWM_JUN": 2}


def collect(client, project, backtest, source):
    while True:
        run = client.backtests.get(project, backtest)
        if run.error:
            raise RuntimeError("QC reports a backtest error")
        if run.completed:
            break
        time.sleep(10)
    assert run.progress == 1 and run.statistics["Total Orders"] == "0"
    stats = run.runtimeStatistics
    evidence = {}
    for case, n in CASES.items():
        counts = json.loads(stats[case])
        assert counts["expected"] > 0
        events = {}
        for key, value in sorted(stats.items()):
            if key.startswith(case + "_"):
                stamp, group = key[len(case)+1:].split("_")
                events.setdefault(stamp, {}).update(json.loads(value))
        assert len(events) == n and all("spot_step_pct" in e and "size_ok" in e
                                        for e in events.values())
        evidence[case] = dict(counts=counts, exits=events)
    remote = client.files.get(project, "main.py").content
    assert remote.splitlines() == source.splitlines()
    record = dict(project=project, backtest=backtest, status=run.status,
                  orders=0, progress=run.progress,
                  source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                  cases=evidence)
    (ROOT / "evidencia.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, metavar=("PROJECT", "BT"))
    args = parser.parse_args()
    source = (ROOT / "main.py").read_text(encoding="utf-8-sig")
    client = container.api_client
    if args.collect:
        project, backtest = args.collect
        collect(client, int(project), backtest, source)
        return
    project = client.projects.create("VWAP-auditoria-" + uuid4().hex[:12],
                                     QCLanguage.Python, None).projectId
    client.files.update(project, "main.py", source)
    compile_id = client.compiles.create(project).compileId
    while True:
        state = client.compiles.get(project, compile_id).state.value
        if state == "BuildSuccess":
            break
        if state == "BuildError":
            raise RuntimeError("QC compilation failed")
        time.sleep(3)
    backtest = client.backtests.create(project, compile_id, "Diagnostico", {}).backtestId
    print(f"Project {project}, backtest {backtest}", flush=True)
    collect(client, project, backtest, source)


if __name__ == "__main__":
    main()
