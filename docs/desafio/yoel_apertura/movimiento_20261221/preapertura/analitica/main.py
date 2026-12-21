from AlgorithmImports import *
from io import StringIO
import hashlib
import json
import pandas as pd

WINDOWS = ["apertura", "espera", "comun"]


class AnalisisListas(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2025,1,2)
        self.set_end_date(2025,1,2)
        self.set_cash(100000)
        self.add_equity("SPY", Resolution.DAILY)

    def on_end_of_algorithm(self):
        key = "41378025/preapertura-v1/listas_por_fecha_ticker.csv"
        payload = self.object_store.read(key)
        frame = pd.read_csv(StringIO(payload), dtype={name: str for name in
                            ("fecha", "primera_diaria", "ultima_diaria")})
        for arm in ("graf","conf","pre"):
            frame["falta_"+arm] = frame["falta_"+arm].fillna("")
        assert not frame.duplicated(["fecha","ticker"]).any()
        assert frame.fecha.nunique() == 454 and len(frame) == 25424
        sizes = frame.groupby(["fecha","grupo"]).size()
        assert sizes.xs("ETF",level=1).eq(6).all() and sizes.xs("TOP50",level=1).eq(50).all()
        assert frame.decision_et.str.slice(11,19).eq("09:25:00").all()
        for col in ("primera_diaria","ultima_diaria"):
            v = frame.dropna(subset=[col])
            assert v[col].lt(v.fecha).all()
        assert frame.ultimo_minuto_pre.dropna().le(565).all()
        self.set_runtime_statistic("Archivo QC",key)
        self.set_runtime_statistic("CSV validado", "Lectura y estructura comprobadas")
        self.set_runtime_statistic("Sessions exported",str(frame.fecha.nunique()))
        self.set_runtime_statistic("Symbol sessions",str(len(frame)))
        self.extra = {}
        for group, g in frame.groupby("grupo"):
            for arm in ("graf","conf","pre"):
                self.summarize(group, g, arm)

    def cross_open(self, frame):
        key = "41378051/result.json"
        if not self.object_store.contains_key(key):
            self.set_runtime_statistic("Cruce 1030", "Sin archivo")
            return
        rows = json.loads(self.object_store.read(key))["symbols"]
        cmp = pd.DataFrame(rows, columns=["fecha","ticker","cohorte","hot","lado1030",
                                         "expande","evento","firmado1030","pnl1030"])
        assert not cmp.duplicated(["fecha","ticker"]).any()
        joined = frame.merge(cmp, on=["fecha","ticker"], how="left", validate="one_to_one")
        for group, subset in joined.groupby("grupo"):
            for arm in ("graf","conf","pre"):
                picked = subset[subset["elegido_"+arm].eq(1)]
                observed = picked.dropna(subset=["hot"])
                stats = {"elegidos":len(picked), "observados":len(observed)}
                for flag in (0,1):
                    sample = observed[observed.hot.eq(flag)]
                    stats[str(flag)] = [len(sample), rounded(sample.firmado1030.mean()),
                                         int(sample.pnl1030.count()), rounded(sample.pnl1030.mean())]
                self.stat(group, arm, "cruce1030", stats)

    def summarize(self, group, frame, arm):
        why = "falta_" + arm
        selected = "elegido_" + arm
        side = "lado_pre" if arm == "pre" else "lado_graf"
        valid = frame[frame[why].eq("")].copy()
        quota = 1 if group == "ETF" else 10
        sizes = valid.groupby("fecha")[selected].agg(["sum","count"])
        assert (sizes["sum"] == sizes["count"].clip(upper=quota)).all()
        assert valid[selected].eq(valid["rango_"+arm].le(quota).astype(int)).all()
        counts = frame[why].value_counts().to_dict()
        self.stat(group, arm, "cobertura", counts)
        for w in WINDOWS:
            valid[w+"_firmado"] = valid[w+"_ret_largo_pb"] * valid[side]
            for col in ("pnl", "capital"):
                valid[w+"_"+col] = valid[w+"_"+col+"_largo"].where(
                    valid[side].eq(1), valid[w+"_"+col+"_corto"])
            valid[w+"_neto_pb"] = valid[w+"_pnl"] / valid[w+"_capital"] * 10000
        valid["adelanto_pb"] = valid.comun_neto_pb - valid.espera_neto_pb
        terms = ["apertura_abs_pb", "apertura_exc_pb", "apertura_firmado", "apertura_neto_pb",
                 "espera_abs_pb", "espera_exc_pb", "espera_firmado", "espera_neto_pb", "adelanto_pb"]
        for year in ("2025","2026"):
            annual = valid[valid.fecha.str.startswith(year)]
            report = {}
            for flag, sample in annual.groupby(selected):
                means = sample.groupby("fecha")[terms].mean().mean()
                report[str(int(flag))] = {"n":len(sample),"dias":sample.fecha.nunique(),
                                          **{t:rounded(means[t]) for t in terms}}
            annual_means = annual.groupby(["fecha",selected])[terms].mean()
            if {0,1}.issubset(set(annual[selected])):
                diff = annual_means.xs(1,level=1) - annual_means.xs(0,level=1)
                report["delta"] = {t:rounded(diff[t].mean()) for t in terms}
            self.stat(group, arm, year, report)
        for flag, subset in valid.groupby(selected):
            tag = "elegidos" if flag else "resto"
            stats = {"n": len(subset), "dias": subset.fecha.nunique()}
            for term in terms:
                stats[term] = rounded(subset.groupby("fecha")[term].mean().mean())
                stats["n_"+term] = int(subset[term].count())
            known = subset.ruptura.value_counts().to_dict()
            stats["ruptura"] = known
            for w in WINDOWS:
                stats[w+"_pnl_usd"] = rounded(subset[w+"_pnl"].sum(min_count=1))
            self.stat(group, arm, tag, stats)
        daily = valid.groupby(["fecha",selected])[terms].mean()
        spreads = {}
        if {0,1}.issubset(set(valid[selected])):
            paired = daily.xs(1,level=1) - daily.xs(0,level=1)
            for term in terms:
                spreads[term] = rounded(paired[term].mean())
                spreads["dias_"+term] = int(paired[term].count())
        self.stat(group, arm, "diferencial", spreads)

    def stat(self, group, arm, name, value):
        prefix = "Ensayo "+group+" "+arm+" "+name
        terms = ["apertura_abs_pb","apertura_exc_pb","apertura_firmado","apertura_neto_pb",
                 "espera_abs_pb","espera_exc_pb","espera_firmado","espera_neto_pb","adelanto_pb"]
        def publish(suffix, data):
            item = json.dumps(data,separators=(",",":"),default=int)
            assert len(item) <= 198
            self.set_runtime_statistic(prefix+suffix, item)
        if name in ("cobertura","cruce1030"):
            return
        elif name in ("2025","2026"):
            columns = ["apertura_abs_pb","apertura_exc_pb","apertura_firmado","apertura_neto_pb","adelanto_pb"]
            vals = [[value.get(subset,{}).get(t) for t in columns] for subset in ("0","1","delta")]
            publish("",vals)
        elif name == "diferencial":
            publish("",[[value.get(t) for t in terms],[value.get("dias_"+t) for t in terms]])
        else:
            publish("",[[value["n"],value["dias"]]+[value[t] for t in terms],[value["n_"+t] for t in terms]])
            rupturas = value["ruptura"]
            sostenidas = rupturas.get("sostiene",0)
            vueltas = rupturas.get("revierte",0)
            sin = rupturas.get("sin_cruce",0)
            self.extra.setdefault((group,arm),{})[name] = [sostenidas,vueltas,sin,value["n"]-sin-sostenidas-vueltas]+[value[w+"_pnl_usd"] for w in WINDOWS]
            if len(self.extra[(group,arm)]) == 2:
                k = "Ruptura y PnL "+group+" "+arm
                self.set_runtime_statistic(k,json.dumps(self.extra[(group,arm)],separators=(",",":")))


def rounded(value):
    return None if pd.isna(value) else round(float(value), 4)



def bp(value):
    return None if value is None else round(value * 10000, 2)


def ratio(value):
    return None if value is None else round(value, 4)


