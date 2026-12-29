"""Revisión A de Matrix V15. Uso: python A.py resultado (Python 3 y NumPy).

Lee senales_{all,ex}.csv y detalle_{all,ex}.csv. Solo imprime agregados.
No requiere contratos, cotizaciones ni el motor de simulación.
"""
import argparse
import csv
from pathlib import Path

import numpy as np


METODOS = ("V14-E", "A38", "A", "W38", "W36", "QA", "QA38")
MESES = [f"{y}-{m:02d}" for y in range(2024, 2027) for m in range(1, 13)]
PARES = (("A", "V14-E"), ("A38", "V14-E"), ("A", "A38"),
         ("A", "W36"), ("A38", "W38"), ("V14-E", "W38"),
         ("W36", "W38"), ("QA", "QA38"))


def leer(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        yield from csv.DictReader(archivo)


def cargar(ruta, universo):
    filas = sorted(leer(ruta / f"senales_{universo}.csv"), key=lambda r: r["dia"])
    ids = [r["i"] for r in filas]
    if len(set(ids)) != len(ids) or len({r["dia"] for r in filas}) != len(ids):
        raise ValueError("Se esperaba una oportunidad por día")
    datos = {k: {} for k in METODOS}
    for r in leer(ruta / f"detalle_{universo}.csv"):
        k, i = r["metodo"], r["i"]
        if k in datos:
            if i in datos[k]:
                raise ValueError(f"Fila repetida en {k}")
            datos[k][i] = r
    for k, grupo in datos.items():
        if set(grupo) != set(ids) or any(grupo[r["i"]]["dia"] != r["dia"] for r in filas):
            raise ValueError(f"Emparejamiento incompleto en {k}")

    def campo(nombre, tipo):
        return {k: np.array([g[i][nombre] for i in ids], dtype=tipo)
                for k, g in datos.items()}

    mes = np.array([MESES.index(r["dia"][:7]) for r in filas])
    senal = {k: np.array([r[k] == "1" for r in filas]) for k in ("S", "A", "E")}
    opera = campo("trade", int)
    neto, estres = campo("neto", float), campo("estres", float)
    pnl = {k: np.column_stack((neto[k], estres[k])) for k in METODOS}
    fin = campo("fin", int) if "fin" in datos["A"][ids[0]] else None
    for k in METODOS:
        if not np.isfinite(pnl[k]).all() or np.any(pnl[k][opera[k] == 0]):
            raise ValueError(f"Resultado ausente o efectivo distinto de cero en {k}")
        opera[k] = opera[k].astype(bool)
    # Reconstruir los tres brazos a partir de las esperas sin señal.
    for k, aviso, espera in (("A", "A", "W36"), ("A38", "A", "W38"),
                              ("V14-E", "E", "W38")):
        activo = senal["S"] | senal[aviso]
        np.testing.assert_array_equal(opera[k], activo & opera[espera])
        np.testing.assert_array_equal(pnl[k], activo[:, None] * pnl[espera])
    return mes, senal, opera, pnl, fin


def par(x):
    return "/".join(f"{v:g}" for v in x)


def revisar(ruta, universo, pesos):
    mes, s, opera, pnl, fin = cargar(ruta, universo)
    rescate = ~s["S"]
    print("\n", universo, "oportunidades", len(mes), "descartadas por S", rescate.sum())
    print("Carteras en USD | operaciones | ganadoras | neto/estrés | peor | caída máxima | neto anual 2024/25/26")
    for k in METODOS:
        n = pnl[k][:, 0]
        saldo = np.r_[0, n.cumsum()]
        dd = (saldo - np.maximum.accumulate(saldo)).min()
        anual = [n[mes // 12 == j].sum() for j in range(3)]
        print(k, opera[k].sum(), (n > 0).sum(), par(pnl[k].sum(0)),
              n[opera[k]].min(), dd, par(anual))

    print("Diferencias neto/estrés | neto sin mejor día diferencial | IC 95% neto | IC 95% estrés")
    for k, base in PARES:
        delta = pnl[k] - pnl[base]
        mensual = np.zeros((36, 2))
        np.add.at(mensual, mes, delta)
        simulacion = pesos @ mensual
        ic = np.quantile(simulacion, [.025, .975], axis=0)
        print(k, "-", base, par(delta.sum(0)), delta[:, 0].sum() - delta[:, 0].max(),
              par(ic[:, 0]), par(ic[:, 1]))
        if (k, base) == ("A", "V14-E"):
            print("  Límites inferiores unilaterales Bonferroni (60)",
                  par(np.quantile(simulacion, .05 / 60, axis=0)))

    print("Rescates | avisos | método | ejecuciones | pérdidas | neto/estrés")
    for nombre, grupo in (("Aviso A", s["A"]), ("A sin E", s["A"] & ~s["E"]),
                          ("A y E", s["A"] & s["E"]), ("E sin A", s["E"] & ~s["A"])):
        grupo = grupo & rescate
        for k in (("V14-E",) if nombre == "E sin A" else ("A", "A38")):
            x = pnl[k][grupo & opera[k]]
            print(nombre, grupo.sum(), k, len(x), (x[:, 0] < 0).sum(), par(x.sum(0)))

    a, b = opera["A"], opera["A38"]
    comunes = rescate & a & b
    grupos = {"Ambas": comunes, "Solo A": rescate & a & ~b, "Solo A38": rescate & ~a & b}
    if fin is not None:
        cambia = fin["A"] != fin["A38"]
        grupos.update({"Igual hora de salida": comunes & ~cambia,
                       "Distinta hora de salida": comunes & cambia})
    print("A menos A38 | operaciones | neto/estrés | neto sin peor día diferencial")
    for nombre, grupo in grupos.items():
        x = (pnl["A"] - pnl["A38"])[grupo]
        if len(x):
            print(nombre, len(x), par(x.sum(0)), x[:, 0].sum() - x[:, 0].min())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultado", type=Path, help="Directorio de los CSV derivados")
    ruta = parser.parse_args().resultado
    pesos = np.random.default_rng(152912).multinomial(36, [1 / 36] * 36, size=50000)
    for universo in ("all", "ex"):
        revisar(ruta, universo, pesos)
