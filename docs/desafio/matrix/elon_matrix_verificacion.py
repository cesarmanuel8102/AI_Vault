#!/usr/bin/env python3
"""Verificación Matrix de ELON ORB10/SPCX desde los logs primarios QC.
No retoca parámetros ni propone filtros: recomputa, empareja A/B,
correlaciones primitivas con multiplicidad, estabilidad temporal,
leave-one-out, bootstrap por bloques semanales y modelo OOS mitad/mitad.
"""
import json, re, math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

BASE = Path.home() / "workspace/goals/sistema-que-aprende-y-opera-con-ganancias-sostenidas-90"
LOG_A = BASE / "hidden_files/qc_lab/ELON_ORB10_SPCX_OOS_logs_2026-12-24.txt"
LOG_B = BASE / "hidden_files/qc_lab/ELON_ORB10_SPCX_OPCIONES_logs_2026-12-24.txt"
OUT_JSON = BASE / "hidden_files/matrix/elon_matrix_verificacion.json"
OUT_CSV = BASE / "hidden_files/matrix/elon_matrix_pareado.csv"

def mins(t):
    h, m = map(int, t.split(":")); return h * 60 + m - (9 * 60 + 30)

rows_a = []
pat_a = re.compile(r"TRADE (\d{4}-\d{2}-\d{2}) (long|short) ent (\d{2}:\d{2}) ([\d.]+) sal (\d{2}:\d{2}) ([\d.]+) (tp|sl|tiempo) rango_pct ([\d.]+) bruto (-?[\d.]+) R (-?[\d.]+) MFE ([\d.]+)")
for line in LOG_A.read_text().splitlines():
    m = pat_a.search(line)
    if m:
        d, side, te, pe, tx, px, exit_, rng, bruto, R, mfe = m.groups()
        rows_a.append(dict(fecha=d, lado=side, ent=te, precio_ent=float(pe), sal=tx,
                           precio_sal=float(px), salida_a=exit_, rango_pct=float(rng),
                           bruto_log=float(bruto), R_log=float(R), mfe=float(mfe)))
A = pd.DataFrame(rows_a)
A["fecha"] = pd.to_datetime(A.fecha)
sign = np.where(A.lado == "long", 1, -1)
A["bruto_recomp"] = sign * (A.precio_sal - A.precio_ent) / A.precio_ent
A["R_recomp"] = A.bruto_recomp / (0.4 * A.rango_pct)
for nombre, coste in [("base", 0.001), ("x2", 0.002)]:  # 5/10 pb por lado, ida+vuelta
    A[f"neto_pct_{nombre}"] = A.bruto_recomp - coste
    A[f"R_neto_{nombre}"] = A[f"neto_pct_{nombre}"] / (0.4 * A.rango_pct)
A["ent_min"] = A.ent.map(mins); A["dur_min"] = A.sal.map(mins) - A.ent_min
A["coste_R_base"] = 0.001 / (0.4 * A.rango_pct)

rows_b = []
pat_b = re.compile(r"TRADE (\d{4}-\d{2}-\d{2}) (long|short) ent (\d{2}:\d{2}) spot ([\d.]+) K ([\d.]+) exp (\S+) dte (\d+) delta ([\d.]+) qty (\d+) ask ([\d.]+) fill ([\d.]+) sal (\d{2}:\d{2}) (tp|sl|tiempo) bid ([\d.]+) fill ([\d.]+) pnl (-?[\d.]+) pnl_x2 (-?[\d.]+) R (-?[\d.]+) R_x2 (-?[\d.]+) spread_ent ([\d.]+) spread_sal ([\d.]+)")
for line in LOG_B.read_text().splitlines():
    m = pat_b.search(line)
    if m:
        g = m.groups()
        rows_b.append(dict(fecha=g[0], lado_b=g[1], ent_b=g[2], spot=float(g[3]), K=float(g[4]),
                           exp=g[5], dte=int(g[6]), delta=float(g[7]), qty=int(g[8]),
                           ask=float(g[9]), fill_ent=float(g[10]), sal_b=g[11], salida_b=g[12],
                           bid=float(g[13]), fill_sal=float(g[14]), pnl=float(g[15]),
                           pnl_x2=float(g[16]), R_b=float(g[17]), R_b_x2=float(g[18]),
                           spread_ent=float(g[19]), spread_sal=float(g[20])))
B = pd.DataFrame(rows_b); B["fecha"] = pd.to_datetime(B.fecha)
B["pnl_sin_fees"] = (B.fill_sal - B.fill_ent) * B.qty * 100
B["fees_implicitos"] = B.pnl_sin_fees - B.pnl
B["coste_extra_x2"] = B.pnl - B.pnl_x2
B["prima_sobre_spot"] = B.fill_ent / B.spot
B["spread_ent_sobre_prima"] = B.spread_ent / B.fill_ent
B["spread_sal_sobre_prima"] = B.spread_sal / B.fill_ent
B["moneyness"] = B.K / B.spot - 1

M = A.merge(B, on="fecha", how="outer", indicator=True, suffixes=("", "_b"))
M["dif_R_b_menos_a_base"] = M.R_b - M.R_neto_base
M["semana"] = M.fecha.dt.strftime("%G-W%V")
M["mes"] = M.fecha.dt.strftime("%Y-%m")
M.to_csv(OUT_CSV, index=False)

def boot_block(df, col, seed=20261224, n=20000):
    rng = np.random.default_rng(seed)
    groups = [g[col].to_numpy() for _, g in df.groupby("semana")]
    means = []
    for _ in range(n):
        pick = [groups[i] for i in rng.integers(0, len(groups), len(groups))]
        means.append(np.concatenate(pick).mean())
    means = np.array(means)
    return dict(P_media_mayor_0=float((means > 0).mean()),
                ic95=[float(np.quantile(means, .025)), float(np.quantile(means, .975))],
                n_semanas=len(groups))

def resumen(df, col):
    x = df[col].to_numpy()
    return dict(n=len(x), media=float(x.mean()), mediana=float(np.median(x)),
                acierto=float((x > 0).mean()), peor=float(x.min()), mejor=float(x.max()),
                suma=float(x.sum()))

def corr_table(df, vars_, target):
    out = []
    for v in vars_:
        x, y = df[v].to_numpy(float), df[target].to_numpy(float)
        rp, pp = stats.pearsonr(x, y); rs, ps = stats.spearmanr(x, y)
        out.append(dict(variable=v, pearson=float(rp), p_pearson=float(pp),
                        spearman=float(rs), p_spearman=float(ps)))
    return out

def ridge_oos(df, vars_, target, lam=10.0):
    half = len(df) // 2
    tr, te = df.iloc[:half], df.iloc[half:]
    Xtr, Xte = tr[vars_].to_numpy(float), te[vars_].to_numpy(float)
    mu, sd = Xtr.mean(0), Xtr.std(0); sd[sd == 0] = 1
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    ytr, yte = tr[target].to_numpy(float), te[target].to_numpy(float)
    beta = np.linalg.solve(Xtr.T @ Xtr + lam * np.eye(len(vars_)), Xtr.T @ (ytr - ytr.mean()))
    pred = ytr.mean() + Xte @ beta
    ss_res = float(((yte - pred) ** 2).sum()); ss_mean = float(((yte - ytr.mean()) ** 2).sum())
    return dict(n_train=len(tr), n_test=len(te), R2_oos_vs_media_train=1 - ss_res / ss_mean,
                media_train=float(ytr.mean()), media_test=float(yte.mean()),
                beta=dict(zip(vars_, map(float, beta))))

result = {}
result["conteos"] = dict(A=len(A), B=len(B), pareadas=int((M._merge == "both").sum()),
                         solo_A=int((M._merge == "left_only").sum()),
                         solo_B=int((M._merge == "right_only").sum()),
                         fechas_duplicadas_A=int(A.fecha.duplicated().sum()),
                         fechas_duplicadas_B=int(B.fecha.duplicated().sum()))
result["recomputo_A"] = dict(
    max_abs_dif_bruto=float((A.bruto_recomp - A.bruto_log).abs().max()),
    max_abs_dif_R=float((A.R_recomp - A.R_log).abs().max()),
    compuesto_base=float(np.prod(1 + A.neto_pct_base) - 1),
    compuesto_x2=float(np.prod(1 + A.neto_pct_x2) - 1),
    compuesto_bruto=float(np.prod(1 + A.bruto_recomp) - 1),
    esperanza_R_base=resumen(A, "R_neto_base"), esperanza_R_x2=resumen(A, "R_neto_x2"),
    acierto_bruto=float((A.bruto_recomp > 0).mean()),
    salidas=A.salida_a.value_counts().to_dict(),
    por_lado={k: dict(n=len(g), R_base=resumen(g, "R_neto_base"), R_x2=resumen(g, "R_neto_x2"),
                      compuesto_base=float(np.prod(1 + g.neto_pct_base) - 1))
              for k, g in A.groupby("lado")},
    mitades=[dict(R_base=resumen(g, "R_neto_base"), compuesto_base=float(np.prod(1 + g.neto_pct_base) - 1))
             for g in [A.iloc[:39], A.iloc[39:]]],
    por_mes={k: dict(n=len(g), R_base_media=float(g.R_neto_base.mean()),
                     compuesto_base=float(np.prod(1 + g.neto_pct_base) - 1))
             for k, g in A.groupby(A.fecha.dt.strftime("%Y-%m"))},
    bootstrap_semana_base=boot_block(M, "R_neto_base"),
    bootstrap_semana_x2=boot_block(M, "R_neto_x2"),
    coste_R_base_media=float(A.coste_R_base.mean()),
    rango_pct_media=float(A.rango_pct.mean()), rango_pct_mediana=float(A.rango_pct.median()),
    mfe_medio=float(A.mfe.mean()),
    mfe_medio_ganadoras=float(A.loc[A.bruto_recomp > 0, "mfe"].mean()),
    mfe_medio_perdedoras=float(A.loc[A.bruto_recomp <= 0, "mfe"].mean()),
    dur_mediana=float(A.dur_min.median()),
)
# sensibilidad leave-one-out / quitar mejores
for col in ["R_neto_base", "R_neto_x2"]:
    x = A[col].to_numpy(); loo = [(x.sum() - v) / (len(x) - 1) for v in x]
    result["recomputo_A"][f"loo_{col}"] = dict(media_sin_una_min=float(min(loo)),
                                              media_sin_una_max=float(max(loo)),
                                              fecha_mas_influyente=str(A.fecha.iloc[int(np.argmin(loo))].date()))
    srt = np.sort(x)[::-1]
    result["recomputo_A"][f"sin_mejores_{col}"] = {str(k): float(srt[k:].mean()) for k in [1, 3, 5]}
result["recomputo_B"] = dict(
    pnl_total=float(B.pnl.sum()), pnl_x2_total=float(B.pnl_x2.sum()),
    R=resumen(B, "R_b"), R_x2=resumen(B, "R_b_x2"),
    fees_implicitos_total=float(B.fees_implicitos.sum()),
    fees_por_op_media=float(B.fees_implicitos.mean()),
    coste_extra_x2_total=float(B.coste_extra_x2.sum()),
    salidas=B.salida_b.value_counts().to_dict(),
    por_lado={k: dict(n=len(g), pnl=float(g.pnl.sum()), pnl_x2=float(g.pnl_x2.sum()),
                      R=resumen(g, "R_b"), R_x2=resumen(g, "R_b_x2"))
              for k, g in B.groupby("lado_b")},
    mitades=[dict(pnl=float(g.pnl.sum()), R_media=float(g.R_b.mean()), R_x2_media=float(g.R_b_x2.mean()))
             for g in [B.iloc[:39], B.iloc[39:]]],
    bootstrap_semana_base=boot_block(M, "R_b"), bootstrap_semana_x2=boot_block(M, "R_b_x2"),
    spread_ent_medio=float(B.spread_ent.mean()), spread_sal_medio=float(B.spread_sal.mean()),
    prima_media=float(B.fill_ent.mean()),
    spread_total_sobre_prima_media=float(((B.spread_ent + B.spread_sal) / B.fill_ent).mean()),
)
for col in ["R_b", "R_b_x2"]:
    x = B[col].to_numpy(); loo = [(x.sum() - v) / (len(x) - 1) for v in x]
    result["recomputo_B"][f"loo_{col}"] = dict(media_sin_una_min=float(min(loo)),
                                              media_sin_una_max=float(max(loo)),
                                              fecha_mas_influyente=str(B.fecha.iloc[int(np.argmin(loo))].date()))
    srt = np.sort(x)[::-1]
    result["recomputo_B"][f"sin_mejores_{col}"] = {str(k): float(srt[k:].mean()) for k in [1, 3, 5]}

disc = M[(M.lado != M.lado_b) | (M.ent != M.ent_b) | (M.salida_a != M.salida_b)]
result["pareado"] = dict(
    lado_coincide=int((M.lado == M.lado_b).sum()), entrada_coincide=int((M.ent == M.ent_b).sum()),
    salida_coincide=int((M.salida_a == M.salida_b).sum()),
    discrepancias=[dict(fecha=str(r.fecha.date()), lado=r.lado, ent_a=r.ent, ent_b=r.ent_b,
                        salida_a=r.salida_a, salida_b=r.salida_b,
                        R_a_base=float(r.R_neto_base), R_b=float(r.R_b), pnl_b=float(r.pnl))
                   for r in disc.itertuples()],
    corr_R_a_base_R_b=dict(pearson=float(stats.pearsonr(M.R_neto_base, M.R_b)[0]),
                           spearman=float(stats.spearmanr(M.R_neto_base, M.R_b)[0])),
    dif_R_media=float(M.dif_R_b_menos_a_base.mean()),
    signo_coincide=int((np.sign(M.R_neto_base) == np.sign(M.R_b)).sum()),
    a_gana_b_pierde=int(((M.R_neto_base > 0) & (M.R_b <= 0)).sum()),
    a_pierde_b_gana=int(((M.R_neto_base <= 0) & (M.R_b > 0)).sum()),
    direccion_tp_pero_b_pierde=int(((M.salida_a == "tp") & (M.R_b <= 0)).sum()),
    precio_ent_a_vs_spot_b_pct_media=float(((M.precio_ent - M.spot) / M.spot).abs().mean()),
)
M["lado_num"] = np.where(M.lado == "long", 1, 0)
vars_a = ["rango_pct", "ent_min", "lado_num", "precio_ent"]
vars_b = ["rango_pct", "ent_min", "lado_num", "dte", "delta", "prima_sobre_spot",
          "spread_ent_sobre_prima", "moneyness"]
result["correlaciones_A_R_base"] = corr_table(M, vars_a, "R_neto_base")
result["correlaciones_B_R_base"] = corr_table(M, vars_b, "R_b")
result["correlaciones_dif_B_menos_A"] = corr_table(M, vars_b, "dif_R_b_menos_a_base")
result["bonferroni"] = dict(n_correlaciones=len(vars_a) + 2 * len(vars_b),
                            alfa_005_entre_n=0.05 / (len(vars_a) + 2 * len(vars_b)))
result["modelo_oos_mitad"] = dict(
    A=ridge_oos(M, ["rango_pct", "ent_min", "lado_num"], "R_neto_base"),
    B=ridge_oos(M, ["rango_pct", "ent_min", "lado_num", "dte", "spread_ent_sobre_prima"], "R_b"),
)
# splits descriptivos por mediana (NO reglas)
for nombre, col in [("rango_pct", "rango_pct"), ("spread_ent_sobre_prima", "spread_ent_sobre_prima"),
                    ("dte", "dte"), ("ent_min", "ent_min")]:
    med = M[col].median()
    lo, hi = M[M[col] <= med], M[M[col] > med]
    result.setdefault("splits_mediana_descriptivos", {})[nombre] = dict(
        mediana=float(med),
        bajo=dict(n=len(lo), R_a_base=float(lo.R_neto_base.mean()), R_b=float(lo.R_b.mean())),
        alto=dict(n=len(hi), R_a_base=float(hi.R_neto_base.mean()), R_b=float(hi.R_b.mean())))

OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False))
print(json.dumps(result, indent=2, ensure_ascii=False))
