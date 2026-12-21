from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, time
from lean.container import container
from lean.models.api import QCLanguage

r = Path(__file__).resolve().parent
base = r.parents[1] / 'controles_2_5'
windows = ['extra', 'replica', 'original', 'recent']
names = ['main.py', 'first_rebound_core.py', 'zero_dte_core.py']

def save(name, data):
    path = r / name
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding='utf-8')
    tmp.replace(path)

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def prepare():
    for name in names:
        code = (base / name).read_text(encoding='utf-8-sig')
        if name == 'main.py':
            changes = [
                ('"underlying": symbol,', '"underlying": symbol,\n            "signal_atr": atr,'),
                ('if pnl >= self.take_profit and self._depth(position["contract"])[1]>0:', '''advance = position["direction"] * (underlying_now - position["underlying_entry"])
            if advance >= 0.5 * position["signal_atr"] and self._depth(position["contract"])[1]>0:
                self.log("ATRHIT|" + json.dumps([position["contract"].value, self.utc_time.isoformat(), position["direction"], position["underlying_entry"], underlying_now, position["signal_atr"]]))'''),
                ('self.entries += 1', '''self.entries += 1
            self.log("ATRIN|" + json.dumps([ticket.order_id, ticker, context["created"].isoformat(), context["signal_atr"], context["direction"], self.positions[ticker]["underlying_entry"]]))'''),
                ('"Take Profit", f"{self.take_profit:.2%}"', '"Target rule", "0.5 x signal H1 ATR14 from underlying at fill"'),
            ]
            for old, new in changes:
                assert code.count(old) == 1, old
                code = code.replace(old, new)
        compile(code, name, 'exec')
        (r / name).write_text(code, encoding='utf-8')
    params = {w: read(base / (w+'-m5.json'))['parameterSet'] for w in windows}
    assert all(p['checks']=='m5' and float(p['allocation'])==.1 and int(p['failure_minutes'])==15 and int(p['target_dte'])==0 for p in params.values())
    save('parametros.json', params)
    return params

def main():
    params = prepare()
    fingerprint = {n: hashlib.sha256((r/n).read_bytes()).hexdigest() for n in names}
    api = container.api_client
    if not (r/'compilacion.json').exists():
        p = api.projects.create('Yoel Salidas ATR05 M5 '+str(int(time.time())), QCLanguage.Python, None).projectId
        save('proyecto.json', p)
        for n in names:
            (api.files.update if n=='main.py' else api.files.create)(p,n,(r/n).read_text(encoding='utf-8'))
        cid=api.compiles.create(p).compileId
        while True:
            result=api.compiles.get(p,cid)
            if result.state.value=='BuildSuccess': break
            if result.state.value=='BuildError': raise RuntimeError(result)
            time.sleep(2)
        save('compilacion.json',dict(projectId=p,compileId=cid,sha256=fingerprint))
    comp=read(r/'compilacion.json')
    assert comp['sha256']==fingerprint
    p,cid=comp['projectId'],comp['compileId']
    for w in windows:
        if not (r/(w+'-id.json')).exists():
            while True:
                try:
                    bid=api.backtests.create(p,cid,'ATR05-'+w,params[w]).backtestId
                    break
                except Exception as e:
                    if 'no spare nodes' not in str(e).lower(): raise
                    print(w,'esperando nodo',datetime.now(timezone.utc),flush=True)
                    time.sleep(18)
            save(w+'-id.json',dict(projectId=p,backtestId=bid))
        ids=read(r/(w+'-id.json'))
        print(w, ids, flush=True)
        if not (r/(w+'.json')).exists():
            while True:
                bt=api.get('backtests/read',ids)['backtest']
                if bt.get('error'): raise RuntimeError(bt['error'])
                if bt['completed'] and bt['progress']==1 and 'Entries' in bt['runtimeStatistics']: break
                time.sleep(8)
            save(w+'.json',bt)
        if not (r/(w+'-trace.json')).exists():
            logs={}
            for tag in ['BOOK','CHECK','ATRHIT','ATRIN']:
                lines=[]
                while True:
                    resp=api.post('backtests/read/log',{**ids,'start':len(lines),'end':len(lines)+150,'query':tag+'|'})
                    page=resp['logs']
                    lines+=page
                    if len(lines)>=int(resp['length']): break
                    if not page: raise RuntimeError('Incomplete logs '+tag)
                logs[tag]=[json.loads(x.split(tag+'|',1)[1]) for x in lines if tag+'|' in x]
            save(w+'-trace.json',logs)
        print(w,'descargado',flush=True)

if __name__=='__main__':
    main()

