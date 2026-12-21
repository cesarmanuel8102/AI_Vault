"""Generate isolated QC projects from pinned published sources, never edit them.

Local Python compilation is not a QuantConnect compile/backtest receipt.
"""
import argparse
import hashlib
import json
from pathlib import Path

BASE_COMMIT = "8bd3474df8bedb62048de0ca12ddc55a54c5e508"
RANK_BLOB = "e49f1e133d56b7ed7813b04517b0d8bd3555ea31"
TRADES_BLOB = "29e629f050eb7b283d824f30c651019a23054ef4"
ALL_CAP_BLOB = "a73c0d46ae5c87b3e22f7fca2e2c697f37d1dd73"
CORE_BLOBS = {"first_rebound_core.py": "919d3259f578dd8a2401ed1c1fb16ddb88ca2a34",
              "zero_dte_core.py": "27d9da6237a250a1b9199bab089eb1b388fcca38"}


def digest(data): return hashlib.sha256(data).hexdigest()


def source(path, expected_blob):
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != expected_blob:
        raise ValueError("source differs from pinned Git blob: " + str(path))
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def replace_once(code, old, new, label, mutations):
    if code.count(old) != 1:
        raise ValueError("anchor mismatch: " + label)
    mutations.append({"label": label, "old_sha256": digest(old.encode()),
                      "new_sha256": digest(new.encode()), "occurrences": 1})
    return code.replace(old, new)


def instrument_store_reads(code, mutations):
    """Hash the same returned string that callers actually consume, once."""
    old = "self.object_store.read("
    count = code.count(old)
    if count < 1:
        raise ValueError("no Object Store inputs to bind")
    code = code.replace(old, "self._panel_read(")
    mutations.append({"label": "object_store_read_calls", "occurrences": count,
                      "old": old, "new": "self._panel_read("})
    code = replace_once(code, "from AlgorithmImports import *\n",
                        "from AlgorithmImports import *\nimport hashlib\n",
                        "data_hash_import", mutations)
    helper = '''    def _panel_read(self,key):
        raw=self.object_store.read(key)
        self.log("PANELDATA|"+json.dumps({"key":key,"sha256":hashlib.sha256(raw.encode("utf-8")).hexdigest()},separators=(",",":")))
        return raw

    def initialize(self):'''
    return replace_once(code, "    def initialize(self):", helper, "bind_consumed_data", mutations)


def build_rank(code):
    mutations = []
    def patch(old, new, label):
        nonlocal code
        code = replace_once(code, old, new, label, mutations)
    patch("import json\n", "import json,hashlib\nfrom selection_policy import SCHEMA, ordered_prefix, make_day_record, assert_top1_parity\n", "policy_import")
    patch('        self.family=self.get_parameter("family")\n', '''        self.family=self.get_parameter("family")
        if self.family!="cap":raise ValueError("SEL-02 fixes the expanded cap universe")
        self.rank_reference_key=self.get_parameter("rank_reference_key")
        if not self.rank_reference_key:raise ValueError("original ranking reference required")
        self.rank_reference_raw=self.object_store.read(self.rank_reference_key)
        self.rank_reference=json.loads(self.rank_reference_raw)
        self.ranked_days={}
''', "explicit_reference_and_fixed_family")
    old = '''            for family in (family_members,self.six):
                scores=[n for _,n in scored if n in family]
                winner=None
                for n in scores:
                    if n not in clean:
                        split_dates=[p.end_time.date() for p in self.history[Split](self.symbols[n],now-timedelta(days=24),now)
                            if p.type==SplitType.SPLIT_OCCURRED and p.end_time<=now]
                        clean[n]=not split_dates or (max(split_dates)<now.date() and
                            sum(x is not None and d>=max(split_dates) for x,d in zip(self.hist[n],self.recent_days))>=8)
                    if clean[n]:winner=n;break
                picks.append([winner,str(self.symbols[winner].id),-next(sc for sc,sym in scored if sym==winner)] if winner else ["","",0])
            self.picks[day]=picks
'''
    new = '''            def is_clean(n):
                if n not in clean:
                    split_dates=[p.end_time.date() for p in self.history[Split](self.symbols[n],now-timedelta(days=24),now)
                        if p.type==SplitType.SPLIT_OCCURRED and p.end_time<=now]
                    clean[n]=not split_dates or (max(split_dates)<now.date() and
                        sum(x is not None and d>=max(split_dates) for x,d in zip(self.hist[n],self.recent_days))>=8)
                return clean[n]
            ranked_families=[]
            identities={n:str(self.symbols[n].id) for _,n in scored}
            for family in (family_members,self.six):
                ranked=ordered_prefix(scored,family,identities,is_clean,2)
                ranked_families.append(ranked)
                picks.append(ranked[0] if ranked else ["","",0])
            self.picks[day]=picks
            self.ranked_days[day]=make_day_record(day,now,ranked_families)
'''
    patch(old, new, "persist_two_clean_ranks_same_score_and_cutoff")
    patch('''        encoded=json.dumps(self.picks,separators=(',',':'))
        key=str(self.project_id)+"/"+self.family+"-"+self.start_key+"-"+self.end_key+".json"
        assert self.object_store.save(key,encoded) and self.object_store.read(key)==encoded
''', '''        assert_top1_parity(self.ranked_days,self.rank_reference)
        payload={"schema":SCHEMA,"family":self.family,"timezone":"America/New_York",
            "rank_limit":2,"base_commit":"''' + BASE_COMMIT + '''",
            "reference_key":self.rank_reference_key,
            "reference_sha256":hashlib.sha256(self.rank_reference_raw.encode()).hexdigest(),
            "days":self.ranked_days}
        encoded=json.dumps(payload,separators=(',',':'))
        key=str(self.project_id)+"/panel-ranked-"+self.family+"-"+self.start_key+"-"+self.end_key+"-v1.json"
        assert self.object_store.save(key,encoded) and self.object_store.read(key)==encoded
        self.log("RANK_PREFIX|"+json.dumps({"key":key,"sha256":hashlib.sha256(encoded.encode()).hexdigest(),
            "days":len(self.ranked_days),"top1_parity":"PASS"},separators=(',',':')))
        self.set_runtime_statistic("Top1 parity", "PASS")
        self.set_runtime_statistic("Rank schema", SCHEMA)
''', "versioned_output_after_reference_parity")
    code = instrument_store_reads(code, mutations)
    compile(code, "rank_prefix/main.py", "exec")
    return code, mutations


def build_topk(code):
    mutations = []
    def patch(old, new, label):
        nonlocal code
        code = replace_once(code, old, new, label, mutations)
    patch("import json\n", "import json\nfrom selection_policy import load_rank_rows, selected_record\n", "policy_import")
    patch('''        self.picks={};self.pickids={}
        ranges=self.get_parameter("segments").split(",")
        for segment in ranges:
            rows=json.loads(self.object_store.read(prefix+"/"+segment+".json"))
            for day,rec in rows.items():
                if first<=day<=last:
                    assert day not in self.picks
                    self.picks[day],self.pickids[day]=rec[column][:2]
        required=int(self.get_parameter("days"))
        assert len(self.picks)==required
        assert self.picks
        self.TICKERS=sorted(set(self.picks.values())-{""})
''', '''        self.rank_k=int(self.get_parameter("rank_k") or 1)
        if self.rank_k==2 and column!=0:raise ValueError("SEL-02 fixes expanded cap column=0")
        self.ranked_picks={};self.rank_cutoffs={}
        ranges=self.get_parameter("segments").split(",")
        for segment in ranges:
            payload=json.loads(self.object_store.read(prefix+"/"+segment+".json"))
            selected,cutoffs=load_rank_rows(payload,first,last,column,self.rank_k)
            for day,records in selected.items():
                assert day not in self.ranked_picks
                self.ranked_picks[day]=records;self.rank_cutoffs[day]=cutoffs[day]
        self.picks={day:rows[0][0] if rows else "" for day,rows in self.ranked_picks.items()}
        self.pickids={day:rows[0][1] if rows else "" for day,rows in self.ranked_picks.items()}
        required=int(self.get_parameter("days"))
        assert len(self.picks)==required
        assert self.picks
        self.TICKERS=sorted({row[0] for rows in self.ranked_picks.values() for row in rows})
''', "versioned_rank_loader_and_k")
    patch('''        for sid in sorted(set(filter(None,self.pickids.values()))):
            ticker=next(self.picks[d] for d in self.picks if self.pickids[d]==sid)
''', '''        sid_names={}
        for rows in self.ranked_picks.values():
            for row in rows:sid_names.setdefault(row[1],row[0])
        for sid in sorted(sid_names):
            ticker=sid_names[sid]
''', "subscribe_only_frozen_prefix_members")
    patch('''            selected=self.picks[day]
            if selected==ticker and str(underlying.id)!=self.pickids[day]:
                self.id_skips+=1;self.pending_signals.pop(ticker);continue
            if self.arm!="todos" and (not selected or (self.arm=="elegido")!=(selected==ticker)):
                self.pending_signals.pop(ticker)
                continue
''', '''            try:
                selected=selected_record(self.ranked_picks[day],ticker,str(underlying.id),self.rank_cutoffs[day],self.time)
            except ValueError:
                if self.time<self.rank_cutoffs[day]:raise
                self.id_skips+=1;self.pending_signals.pop(ticker);continue
            if selected is None:
                self.pending_signals.pop(ticker)
                continue
''', "eligible_members_without_fallback")
    patch('''            assert self.arm=="todos" or (pick and (self.arm=="elegido")==(pick==ticker))
            assert str(context["underlying"].id)==self.pickids[day]
''', '''            rank_record=selected_record(self.ranked_picks[day],ticker,str(context["underlying"].id),self.rank_cutoffs[day],self.time)
            assert rank_record is not None
            self.log("SELECT|"+json.dumps({"time":self.time.isoformat(),"ticker":ticker,"rank_k":self.rank_k,
                "rank_position":self.ranked_picks[day].index(rank_record)+1,
                "cutoff":self.rank_cutoffs[day].isoformat()},separators=(",",":")))
''', "entry_identity_recheck_and_rank_trace")
    patch('''        self.set_runtime_statistic("SID skips", str(self.id_skips))
''', '''        self.set_runtime_statistic("SID skips", str(self.id_skips))
        self.set_runtime_statistic("Rank k", str(self.rank_k))
''', "rank_parameter_receipt")
    code = instrument_store_reads(code, mutations)
    compile(code, "selection_trades/main.py", "exec")
    return code, mutations


def build_liquidity(code):
    mutations = []
    def patch(old, new, label):
        nonlocal code
        code = replace_once(code, old, new, label, mutations)
    patch("import json\n", "import json\nfrom selection_policy import entry_spread_decision\n", "policy_import")
    patch('''        self.no_depth=0
''', '''        self.no_depth=0
        spread_param=self.get_parameter("max_entry_spread_pct")
        self.max_entry_spread_pct=None if not spread_param or str(spread_param).lower()=="disabled" else float(spread_param)
        entry_spread_decision(bid=1,ask=1,quote_time=self.time,decision_time=self.time,
            is_fill_forward=False,bid_size=1,ask_size=1,limit=self.max_entry_spread_pct)
        self.liquidity_skips=0
''', "disabled_by_default_liquidity_parameter")
    patch('''            quote,depth=self._depth(contract)
            quantity,wanted=self._size_for_budget(contract,max(ask,float(quote.ask.close)) if depth>0 else ask,depth,budget)
''', '''            quote,depth=self._depth(contract)
            if self.max_entry_spread_pct is not None:
                decision=entry_spread_decision(bid=float(quote.bid.close) if quote is not None else None,
                    ask=float(quote.ask.close) if quote is not None else None,
                    quote_time=quote.end_time if quote is not None else None,decision_time=self.time,
                    is_fill_forward=quote.is_fill_forward if quote is not None else False,
                    bid_size=quote.last_bid_size if quote is not None else 0,
                    ask_size=quote.last_ask_size if quote is not None else 0,limit=self.max_entry_spread_pct)
                self.log("LIQUIDITY|"+json.dumps({"ticker":ticker,"contract":contract.value,
                    "time":self.time.isoformat(),"limit":self.max_entry_spread_pct,**decision},separators=(",",":")))
                if not decision["allowed"]:
                    self.liquidity_skips+=1
                    self.last_attempt[context["regime_key"]]["status"]="LIQUIDITY_REJECT"
                    self._remove_candidates(context["contracts"])
                    self.pending_contracts.pop(ticker,None)
                    continue
            quantity,wanted=self._size_for_budget(contract,max(ask,float(quote.ask.close)) if depth>0 else ask,depth,budget)
''', "current_quote_filter_before_sizing_no_replacement")
    patch('''        self.set_runtime_statistic("SID skips", str(self.id_skips))
''', '''        self.set_runtime_statistic("SID skips", str(self.id_skips))
        self.set_runtime_statistic("Max entry spread pct", str(self.max_entry_spread_pct))
        self.set_runtime_statistic("Liquidity skips", str(self.liquidity_skips))
''', "liquidity_parameter_receipt")
    code = instrument_store_reads(code, mutations)
    compile(code, "liquidity_trades/main.py", "exec")
    return code, mutations


def build(source_dir, output_dir, dependencies_dir):
    rank = source(source_dir / "rank_tramo.py", RANK_BLOB)
    trades = source(source_dir / "trades_tramo.py", TRADES_BLOB)
    all_cap = source(dependencies_dir / "control_amplio_v2.py", ALL_CAP_BLOB)
    policy = Path(__file__).with_name("selection_policy.py").read_bytes()
    generated = {"rank_prefix": build_rank(rank), "selection_trades": build_topk(trades),
                 "liquidity_trades": build_liquidity(trades), "original_trades": (trades, []),
                 "liquidity_all_cap": build_liquidity(all_cap), "original_all_cap": (all_cap, [])}
    manifest = {"base_commit": BASE_COMMIT, "rank_source_git_blob": RANK_BLOB,
                "trades_source_git_blob": TRADES_BLOB, "all_cap_source_git_blob": ALL_CAP_BLOB,
                "core_source_git_blobs": CORE_BLOBS, "status": "GENERATED_NOT_QC_EXECUTED",
                "projects": {}, "primary_combinations": "one parameter per matched pair"}
    for project, (code, mutations) in generated.items():
        path = output_dir / project
        path.mkdir(parents=True, exist_ok=True)
        (path / "main.py").write_text(code, encoding="utf-8", newline="\n")
        if not project.startswith("original_"): (path / "selection_policy.py").write_bytes(policy)
        if project != "rank_prefix":
            for name, expected_blob in CORE_BLOBS.items():
                source(dependencies_dir / name, expected_blob)
                raw = (dependencies_dir / name).read_bytes()
                compile(raw.decode("utf-8-sig"), name, "exec")
                (path / name).write_bytes(raw)
        manifest["projects"][project] = {"mutations": mutations,
            "files": {f.name: digest(f.read_bytes()) for f in sorted(path.glob("*.py"))}}
    receipts = json.loads((source_dir / "corridas_nativas.json").read_text(encoding="utf-8-sig"))
    controls = {r["corrida"]: r for r in receipts if r["corrida"].startswith("cartera-cap-")}
    cases = {"status": "PREPARED_NOT_RUN", "rank_jobs": [], "pairs": []}
    for span in ("20200101-20221231", "20230101-20251231", "20260101-20261218"):
        first, last = span.split("-")
        cases["rank_jobs"].append({"name": "rank-prefix-cap-"+span, "project": "rank_prefix",
            "parameters": {"family": "cap", "first": first, "last": last,
                           "rank_reference_key": "41383628/cap-"+span+".json"},
            "output_segment": "panel-ranked-cap-"+span+"-v1"})
    for name, receipt in controls.items():
        base = receipt["parametros"]
        sel = dict(base)
        sel["rank_project"] = "__NEW_RANK_PROJECT_ID__"
        sel["segments"] = ",".join("panel-ranked-"+s+"-v1" for s in base["segments"].split(","))
        cases["pairs"].append({"experiment": "SEL-02", "window": name,
            "project": "selection_trades", "requires_rank_jobs": True,
            "control": {**sel, "rank_k": "1"}, "candidate": {**sel, "rank_k": "2"},
            "changed_parameter": "rank_k", "incumbent_reference": {k: receipt[k] for k in ("projectId", "backtestId", "metricas")}})
        cases["pairs"].append({"experiment": "LIQ-01", "window": name,
            "project": "liquidity_trades", "requires_rank_jobs": False,
            "control": {**base, "max_entry_spread_pct": "disabled"},
            "candidate": {**base, "max_entry_spread_pct": "0.10"},
            "changed_parameter": "max_entry_spread_pct", "exploratory_threshold": True,
            "incumbent_reference": {k: receipt[k] for k in ("projectId", "backtestId", "metricas")}})
    all_receipt = next(r for r in receipts if r["corrida"] == "baseamplia-cap-20260101-20261218")
    all_params = all_receipt["parametros"]
    cases["pairs"].insert(0, {"experiment": "LIQ-01", "window": all_receipt["corrida"],
        "priority": 1, "project": "liquidity_all_cap", "requires_rank_jobs": False,
        "control": {**all_params, "max_entry_spread_pct": "disabled"},
        "candidate": {**all_params, "max_entry_spread_pct": "0.10"},
        "changed_parameter": "max_entry_spread_pct", "exploratory_threshold": True,
        "source_binding": "control_amplio_v2 inferred from continuity; original compile receipt unavailable",
        "baseline_gate": "repeat control must reconcile published fills, exercises, stock deliveries and fees before economic comparison",
        "incumbent_reference": {k: all_receipt[k] for k in ("projectId", "backtestId", "metricas")}})
    for pair in cases["pairs"]:
        changed = {key for key in set(pair["control"]) | set(pair["candidate"])
                   if pair["control"].get(key) != pair["candidate"].get(key)}
        if changed != {pair["changed_parameter"]}:
            raise ValueError("primary comparison changes more than one parameter")
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    (output_dir / "cases.json").write_text(json.dumps(cases, indent=2)+"\n", encoding="utf-8")
    return manifest, cases


def main():
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir", type=Path, default=here.parent / "ampliacion_en_curso")
    p.add_argument("--output-dir", type=Path, default=here / "generated" / "selection")
    p.add_argument("--dependencies-dir", type=Path, required=True)
    args = p.parse_args()
    manifest, cases = build(args.source_dir, args.output_dir, args.dependencies_dir)
    print(json.dumps({"status": manifest["status"], "projects": list(manifest["projects"]),
                      "rank_jobs": len(cases["rank_jobs"]), "pairs": len(cases["pairs"])}))


if __name__ == "__main__": main()
