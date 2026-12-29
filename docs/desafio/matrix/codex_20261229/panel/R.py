"""Revisión R de Matrix V15. Uso: python R.py resultado (requiere NumPy).

Lee senales_{all,ex}.csv y detalle_{all,ex}.csv. Solo imprime diagnósticos.
No usa los resúmenes ni reconstruye las cotizaciones.
"""
import argparse
import csv
from pathlib import Path

import numpy as np


def leer(ruta, campos):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            yield {k: fila[k] for k in campos.split()}


def estimar(historial, vol, lado):
    """Ridge con intercepto libre y tres especificaciones sobre el mismo pasado."""
    if len(historial) < 20 or sum(d == lado for _, d, _ in historial) < 5:
        return {}
    v, d, y = np.asarray(historial).T
    escala = v.std() or 1.0
    z = (v - v.mean()) / escala
    hoy = (vol - v.mean()) / escala
    x = np.column_stack((np.ones(len(y)), d, z, d * z))
    pred = {}
    for n, modelo in enumerate(("D", "DV", "R"), 2):
        a = x[:, :n]
        penal = np.diag([0] + [5] * (n - 1))
        beta = np.linalg.solve(a.T @ a + penal, a.T @ y)
        pred[modelo] = round(float(beta @ [1, lado, hoy, lado * hoy][:n]), 6)
    return pred


def reconstruir(s, brazos):
    # W38 da Scanner a 10:32 y toda descartada ejecutable a 10:38,
    # incluso sin confirmación o con veto. Se incorpora al terminar el día.
    historial = {0: [], 1: []}
    acepta = {k: [] for k in ("D", "DV", "R")}
    for fila, obs in zip(s, brazos["W38"]):
        tramo = int(fila["S"])
        h = historial[tramo]
        assert len(h) == int(fila["n"])
        lado = {"put": -1, "call": 1}[fila["tipo"]]
        vol = float(fila["log_vol"])
        pred = estimar(h, vol, lado)
        for modelo, reglas in acepta.items():
            valor = fila[modelo]
            assert (modelo in pred) == bool(valor)
            if valor:
                # La volatilidad exportada tiene precisión limitada.
                assert abs(float(valor) - pred[modelo]) < 0.0001
                assert (float(valor) > 0) == (pred[modelo] > 0)
            reglas.append(not valor or pred[modelo] > 0)
        if obs[0]:
            assert obs[3] == (632 if tramo else 638)
            h.append((vol, lado, obs[1]))
    return {k: np.array(v) for k, v in acepta.items()}


def resumen(nombre, datos):
    op, neto, estres, _ = datos.T
    curva = np.r_[0, neto.cumsum()]
    dd = (curva - np.maximum.accumulate(curva)).min()
    print(f"{nombre:6} op={op.sum():g} neto={neto.sum():g} "
          f"peor={neto.min():g} DD={dd:g} estres={estres.sum():g}")


def comparar(base, nuevo, meses, pesos):
    delta = nuevo[:, 1:3] - base[:, 1:3]
    mensual = np.zeros((36, 2))
    np.add.at(mensual, meses, delta)
    # Intervalos descriptivos. El contraste incremental sobre QAP no
    # pertenece a los 60 contrastes registrados contra V14-E.
    limites = np.quantile(pesos @ mensual, [0.025, 0.975], axis=0)
    for j, etiqueta in enumerate(("neto", "estres")):
        d = delta[:, j]
        print(f"  delta {etiqueta}={d.sum():g} sin mejor dia incremental="
              f"{d.sum()-d.max():g} IC95%=[{limites[0,j]:g}, {limites[1,j]:g}]")


def revisar(ruta, universo, pesos):
    s = list(leer(ruta / f"senales_{universo}.csv",
                  "i dia S tipo ticker log_vol n D DV R"))
    s.sort(key=lambda r: r["dia"])
    ids = [r["i"] for r in s]
    assert len(set(ids)) == len(s) == len({r["dia"] for r in s})
    if universo == "ex":
        assert all(r["ticker"] != "NVDA" for r in s)
    meses = np.array([(int(r["dia"][:4])-2024)*12 + int(r["dia"][5:7])-1 for r in s])
    assert np.all((0 <= meses) & (meses < 36))
    registros = {k: {} for k in ("V14-E", "R", "D", "DV", "QAP", "RQAP", "W38")}
    campos = "i metodo trade neto estres entrada"
    for fila in leer(ruta / f"detalle_{universo}.csv", campos):
        if fila["metodo"] in registros:
            t = registros[fila["metodo"]]
            assert fila["i"] not in t
            t[fila["i"]] = [float(fila[k]) for k in ("trade", "neto", "estres", "entrada")]
    assert all(set(t) == set(ids) for t in registros.values())
    brazos = {k: np.array([t[i] for i in ids]) for k, t in registros.items()}
    pasa = reconstruir(s, brazos)
    puntuado = np.array([bool(r["R"]) for r in s])
    grupos = [(nombre, tipo, np.array([r["S"] == bit and r["tipo"] == tipo for r in s]))
              for bit, nombre in (("1", "Scanner"), ("0", "Rescate"))
              for tipo in ("call", "put")]
    print("\n", "Con NVDA" if universo == "all" else "Sin NVDA", "- USD")
    for nombre, tipo, g in grupos:
        print(nombre, tipo, f"con modelo={(g & puntuado).sum()}/{g.sum()} "
              f"vetos={(g & ~pasa['R']).sum()} R!=DV={(g & (pasa['R'] != pasa['DV'])).sum()}")
    for clave, destino in (("V14-E", "R"), ("QAP", "RQAP")):
        base, nuevo = brazos[clave], brazos[destino]
        resumen(clave, base)
        resumen(destino, nuevo)
        comparar(base, nuevo, meses, pesos)
        for modelo, acepta in pasa.items():
            simulado = base * acepta[:, None]
            if clave == "V14-E" or modelo == "R":
                esperado = brazos[modelo] if clave == "V14-E" else nuevo
                np.testing.assert_array_equal(simulado, esperado)
            if modelo != "R":
                cambios = (simulado[:, 0] != nuevo[:, 0]).sum()
                dn, de = (nuevo - simulado)[:, 1:3].sum(axis=0)
                print(f"  R frente a {modelo} sobre {clave}: cambios={cambios} delta={dn:g} estres={de:g}")
        for nombre, tipo, g in grupos:
            op = g & (base[:, 0] == 1)
            veto = op & ~pasa["R"]
            print(f"  {nombre} {tipo}: operaciones={op.sum()} con modelo={(op & puntuado).sum()} "
                  f"vetos={veto.sum()} neto={base[g,1].sum():g} -> {nuevo[g,1].sum():g}")
            for i in np.flatnonzero(veto):
                print(f"    {s[i]['dia']} {s[i]['ticker']} omitido={base[i,1]:g} estres={base[i,2]:g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultado", type=Path, help="Directorio de CSV derivados")
    carpeta = parser.parse_args().resultado
    pesos = np.random.default_rng(152912).multinomial(36, [1/36]*36, size=50000)
    for etiqueta in ("all", "ex"):
        revisar(carpeta, etiqueta, pesos)
