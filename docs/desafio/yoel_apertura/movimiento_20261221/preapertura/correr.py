from pathlib import Path
from lean.container import container
from lean.models.api import QCLanguage
import hashlib
import json
import time

root = Path(__file__).resolve().parent
api = container.api_client


def save(name, data):
    (root / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")


def run():
    source = (root / "main.py").read_text(encoding="utf-8-sig")
    digest = hashlib.sha256(source.encode()).hexdigest()
    path = root / "ids.json"
    ids = json.loads(path.read_text()) if path.exists() else {}
    if not ids:
        project = api.projects.create("Preapertura estudio 0925 " + str(int(time.time())), QCLanguage.Python, None)
        ids.update(projectId=project.projectId)
        save("ids.json", ids)
    p = ids["projectId"]
    if ids.get("source") != digest:
        api.files.update(p, "main.py", source)
        cid = api.compiles.create(p).compileId
        while True:
            state = api.compiles.get(p, cid)
            if state.state.value == "BuildSuccess":
                break
            if state.state.value == "BuildError":
                raise RuntimeError(str(state))
            time.sleep(2)
        ids = dict(projectId=p, compileId=cid, source=digest)
        save("ids.json", ids)
    if "backtestId" not in ids:
        while True:
            try:
                ids["backtestId"] = api.backtests.create(p, ids["compileId"], "Lista 0925 principal", {}).backtestId
                break
            except Exception as e:
                if "no spare nodes" not in str(e).lower():
                    raise
                print("Esperando nodo", flush=True)
                time.sleep(15)
        save("ids.json", ids)
    keys = {k: ids[k] for k in ("backtestId", "projectId")}
    print(keys, flush=True)
    last = None
    while True:
        result = api.get("backtests/read", keys)["backtest"]
        status = result["status"], result["progress"]
        if status != last:
            print(status, flush=True)
            last = status
        if result.get("error") or (result["completed"] and result["progress"] == 1):
            save("resultado_qc.json", result)
            if result.get("error"):
                raise RuntimeError(result["error"])
            break
        time.sleep(15)


if __name__ == "__main__":
    run()

