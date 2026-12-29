"""Matrix V15. Uso: python P.py resultado [--publico]. Requiere Python 3.10+ y NumPy.

Lee detalle_{all,ex}.csv y, si existen, trayectorias_{all,ex}.csv.
Solo imprime agregados en USD. --publico descarta los campos de cotización.
"""
import argparse
import csv
from pathlib import Path

import numpy as np


def filas(ruta, publico):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        for r in csv.DictReader(archivo):
            if publico:
                for k in ("prima", "sale", "ancho"):
                    r.pop(k, None)
            yield r


def cargar(ruta, publico):
    dias = {}
    for r in filas(ruta, publico):
        dia = dias.setdefault(r["dia"], {})
        if r["metodo"] in dia or (dia and next(iter(dia.values()))["i"] != r["i"]):
            raise ValueError("Se esperaba una oportunidad por día y una fila por método")
        dia[r["metodo"]] = r
    return [dias[k] for k in sorted(dias)]


def columna(libro, clave):
    return np.array([float(r[clave]) for r in libro])


def cartera(nombre, libro):
    operadas = columna(libro, "trade").astype(bool)
    print(f"{nombre:8} {operadas.sum():3} ", end="")
    for campo in ("neto", "estres"):
        x = columna(libro, campo)
        saldo = np.r_[0, x.cumsum()]
        dd = (saldo - np.maximum.accumulate(saldo)).min()
        print(f" {x.sum():8g} {x[operadas].min():7g} {dd:7g}", end="")
    print()


def contraste(base, p, pesos):
    # Incluir meses vacíos. El ajuste de 60 pruebas solo corresponde a V14-E.
    meses = [(int(r["mes"][:4]) - 2024) * 12 + int(r["mes"][5:]) - 1 for r in base]
    for campo in ("neto", "estres"):
        d = columna(p, campo) - columna(base, campo)
        mensual = np.bincount(meses, weights=d, minlength=36)
        replicas = pesos @ mensual
        lo, hi, limite = np.quantile(replicas, [0.025, 0.975, 0.05 / 60])
        print(f"P - V14-E {campo}: IC95% [{lo:g}, {hi:g}], inferior Bonferroni {limite:.2f}")


def comparar(libros, marcas, origen, destino, esperas):
    b, p = libros[origen], libros[destino]
    toma = columna(b, "trade").astype(bool)
    entra = columna(p, "trade").astype(bool)
    rescate = toma & (columna(b, "S") == 0)
    comunes, fuera = rescate & entra, rescate & ~entra
    demora = columna(p, "entrada") - columna(b, "entrada")
    x, y = columna(b, "neto"), columna(p, "neto")
    d = y - x
    s = columna(p, "estres") - columna(b, "estres")
    if (np.any(entra & ~toma) or np.any(~rescate & ((toma != entra) | (d != 0) | (s != 0)))
            or np.any(~np.isin(demora[comunes], [1, 2])) or np.any(y[fuera] != 0)):
        raise ValueError("El emparejamiento contradice el protocolo P")
    print(f"\n{destino} - {origen}: neto {d.sum():g}, estrés {s.sum():g}, "
          f"sin mejor día incremental {d.sum()-d.max():g}")
    print(f"Rescates {comunes.sum()}/{rescate.sum()}, +1/+2 min "
          f"{(demora[comunes]==1).sum()}/{(demora[comunes]==2).sum()}")
    print(f"Comunes {x[comunes].sum():g} -> {y[comunes].sum():g} (Δ {d[comunes].sum():g}), "
          f"omitidas {fuera.sum()} con neto original {x[fuera].sum():g}, "
          f"ganadoras/perdedoras {(x[fuera]>0).sum()}/{(x[fuera]<0).sum()}")
    final = columna(p, "fin") - columna(b, "fin")
    print(f"Salidas antes/después {(final[comunes]<0).sum()}/{(final[comunes]>0).sum()}")
    if all(k in b[0] and k in p[0] for k in ("prima", "sale")):
        ahorro = columna(b, "prima") - columna(p, "prima")
        salida = columna(p, "sale") - columna(b, "sale")
        if np.any(ahorro[comunes] < 1) or np.any((ahorro+salida)[comunes] != d[comunes]):
            raise ValueError("Descomposición incompatible con el detalle")
        print(f"Solo local, comunes: ahorro {ahorro[comunes].sum():g}, "
              f"efecto salida {salida[comunes].sum():g}")
    if origen == "V14-E":
        for nombre, grupo in (("ejecutadas", comunes), ("omitidas", fuera)):
            vals = [marcas[r["i"]] for r, ok in zip(b, grupo) if ok and r["i"] in marcas]
            print(f"{nombre}: media inmediata {x[grupo].mean():.2f}", end="")
            if vals:
                print(f", media de entrar a 10:41 {np.mean(vals):.2f} (n={len(vals)})", end="")
            print()
    # Para RQA restringir también las esperas de A a los rescates admitidos por RQA.
    for nombre in esperas:
        w = libros[nombre]
        z = columna(w, "neto")
        dz = columna(p, "estres") - columna(w, "estres")
        print(f"Frente a {nombre} en elegibles de {origen}: "
              f"espera ejecuta {columna(w,'trade')[rescate].sum():g}, "
              f"Δ {(y-z)[rescate].sum():g}, estrés {dz[rescate].sum():g}, "
              f"Δ en comunes P/base {(y-z)[comunes].sum():g}, espera en omitidas {z[fuera].sum():g}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultado", type=Path)
    parser.add_argument("--publico", action="store_true")
    args = parser.parse_args()
    pesos = np.random.default_rng(152912).multinomial(36, [1/36]*36, size=50000)
    for etiqueta in ("all", "ex"):
        print("\n", "Con NVDA" if etiqueta == "all" else "Sin NVDA directa")
        dias = cargar(args.resultado / f"detalle_{etiqueta}.csv", args.publico)
        ruta = args.resultado / f"trayectorias_{etiqueta}.csv"
        marcas = {r["i"]: float(r["neto"]) for r in filas(ruta, args.publico)
                  if r["entrada"] == "641"} if ruta.exists() else {}
        print("Método    n      neto    peor      DD   estrés    peor      DD")
        libros = {}
        for k in "V14-E P E39 E40 A AP A37 A38alt RQA RQAP".split():
            libros[k] = [dia[k] for dia in dias]
            cartera(k, libros[k])
        contraste(libros["V14-E"], libros["P"], pesos)
        comparar(libros, marcas, "V14-E", "P", ("E39", "E40"))
        comparar(libros, marcas, "A", "AP", ("A37", "A38alt"))
        comparar(libros, marcas, "RQA", "RQAP", ("A37", "A38alt"))


if __name__ == "__main__":
    main()
