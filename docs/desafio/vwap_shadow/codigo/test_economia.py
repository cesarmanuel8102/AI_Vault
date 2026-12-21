"""Casos sintéticos. Ningún ejemplo se escribe en un registro de mercado."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

import economia as eco


def ejemplo(d=1, minuto=25, dia=21, clave="SINTETICO"):
    t = datetime.fromisoformat(f"2026-12-{dia}T10:{minuto:02d}:00-05:00")
    fin = t+eco.HORA
    venc = (t.date()+timedelta(days=10)).isoformat()

    def q(t, b, a, delta=None):
        return [dict(ts=t.isoformat(), bid=b, ask=a, bid_size=200, ask_size=200,
                     oi=100, delta=delta)]
    if d == 1:
        ini, sal = (601.24, 601.26), (602.44, 602.46)
        kl, kc = "601", "604"
        li, ci, ls, cs = (1.18, 1.22), (.42, .46), (1.55, 1.59), (.55, .59)
    else:
        ini, sal = (247.74, 247.76), (246.54, 246.56)
        kl, kc = "248", "247"
        li, ci, ls, cs = (.85, .89), (.38, .42), (1.25, 1.29), (.50, .54)
    s = dict(id=clave, rol="evento", periodo="prospectivo", etf="SPY" if d == 1 else "IWM",
             direccion=d, E=t.isoformat(), etf_nbbo=q(t, *ini), cubeta_rv60="media",
             bil=[dict(ts=t.isoformat(), tasa=.04)],
             cadena={venc: {kl:q(t, *li, d*.55), kc:q(t, *ci, d*.25)}},
             prestamo=dict(ts=(t-timedelta(seconds=1)).isoformat(), tasa=.003,
                           acciones=40, prestable=True))
    r = dict(id=clave, etf_nbbo=q(fin, *sal),
             cadena={venc: {kl:q(fin, *ls), kc:q(fin, *cs)}})
    return s, r


def brazos(s, r):
    return {(f["brazo"], f["x"]): f for f in eco.calcular([s], [r] if r else [])}


class Economia(unittest.TestCase):
    def test_ejemplos_del_prerregistro_y_estres(self):
        for d, acciones, contratos, bruto_e, bruto_v in (
            (1, 16, 2, "18.88", "32"), (-1, 40, 3, "47.20", "60")
        ):
            with self.subTest(d=d):
                s, r = ejemplo(d)
                fs = brazos(s, r)
                self.assertEqual(fs["ETF",1]["bruto"], D(bruto_e))
                self.assertEqual(fs["VERTICAL",1]["bruto"], D(bruto_v))
                for brazo, n in (("ETF", acciones), ("VERTICAL", contratos)):
                    f, g = fs[brazo,1], fs[brazo,2]
                    self.assertEqual(f["cantidad"], n)
                    self.assertEqual(g["cantidad"], n)
                    for k in ("spread","comisiones","prestamo"):
                        self.assertEqual(g[k], 2*f[k])
                    for v in (f,g):
                        self.assertEqual(v["capital_comprometido"]+v["residual"], eco.CAPITAL)
                        self.assertEqual(v["devengo_bil"], v["residual"]*D(".04")/8760)
                        self.assertEqual(v["neto"], v["bruto"]-v["comisiones"]-v["prestamo"]+v["devengo_bil"])
                self.assertEqual(fs["BIL",1]["neto"], eco.CAPITAL*D(".04")/8760)
                self.assertEqual(fs["ETF",1]["comisiones"], 2)
                self.assertEqual(fs["VERTICAL",1]["comisiones"], contratos*D("2.60"))
                self.assertEqual(fs["VERTICAL",1]["delta_implicado"], contratos*100*D(".30")*D("1.20"))
                if d == -1:
                    self.assertEqual(fs["ETF",1]["prestamo"], 40*D("247.74")*D(".003")/8760)
                    self.assertEqual(fs["VERTICAL",1]["tipo"], "PUT")
                    self.assertGreater(fs["ETF",1]["retorno_direccional_pb"], 0)

    def test_prestamo_insuficiente_y_rechazo_con_salida_ausente(self):
        s, _ = ejemplo(-1)
        s["prestamo"]["acciones"] = 39
        f = brazos(s, None)
        self.assertEqual(f["ETF",1]["causa"], "borrow_unverified")
        self.assertEqual(f["ETF",2]["neto"], f["BIL",1]["neto"])
        self.assertIsNone(f["VERTICAL",1]["neto"])

    def test_causas_vertical(self):
        s, r = ejemplo()
        venc = next(iter(s["cadena"]))
        for causa in ("illiquid", "expensive", "debit_over_risk", "width_out_of_range",
                      "no_expiry_7_14", "capture_failure"):
            c = copy.deepcopy(s)
            chain = c["cadena"][venc]
            if causa == "illiquid":
                chain["601"][0]["oi"] = 99
            elif causa == "expensive":
                chain["601"][0].update(bid=2.40, ask=2.41)
            elif causa == "debit_over_risk":
                chain["605"] = chain.pop("604")
                chain["601"][0].update(bid=2.44, ask=2.45)
            elif causa == "width_out_of_range":
                chain["607"] = chain.pop("604")
            elif causa == "no_expiry_7_14":
                c["cadena"] = {}
            else:
                del chain["604"][0]["oi"]
            f = brazos(c,r)
            v = f["VERTICAL",1]
            with self.subTest(causa=causa):
                if causa == "capture_failure":
                    self.assertEqual(v["estado"], causa)
                    self.assertIsNone(v["neto"])
                else:
                    self.assertEqual(v["causa"], causa)
                    self.assertEqual(v["neto"], f["BIL",1]["neto"])

    def test_primera_nbbo_limite_y_salida_ancha(self):
        s, r = ejemplo()
        ts = eco.instante(s["E"])
        b = s["etf_nbbo"][0]
        s["etf_nbbo"] = [dict(b,ts=(ts+timedelta(seconds=1)).isoformat()), dict(b,ask=603)]
        self.assertEqual(brazos(s,r)["ETF",1]["causa"], "illiquid")
        s["etf_nbbo"] = [dict(b,ask=1), b]
        r["etf_nbbo"][0]["ask"] = 604
        self.assertTrue(brazos(s,r)["ETF",1]["wide_exit"])
        r["etf_nbbo"][0]["ts"] = (ts+eco.HORA+timedelta(minutes=1)).isoformat()
        self.assertIsNone(brazos(s,r)["ETF",1]["neto"])
        self.assertIsNotNone(brazos(s,r)["VERTICAL",1]["neto"])

    def test_yield_respaldo_y_futuro(self):
        s, r = ejemplo()
        s["bil"] = [dict(ts="2026-12-20T14:00:00-05:00",as_of="2026-12-18",tasa=.03),
                    dict(ts="2026-12-21T10:26:00-05:00",tasa=.80)]
        s["sesiones_previas"] = ["2026-12-18"]
        f = brazos(s,r)["BIL",1]
        self.assertEqual(f["yield_estado"], "stale_yield")
        self.assertEqual(f["neto"], D(300)/8760)
        s["sesiones_previas"] = []
        self.assertTrue(all(f["neto"] is None for f in brazos(s,r).values()))

    def test_pares_solape_y_total_incompleto(self):
        a, ra = ejemplo()
        b, rb = ejemplo(-1, minuto=30, clave="SINTETICO-B")
        c, rc = ejemplo(dia=22, clave="SINTETICO-C")
        c.update(rol="control", event_id=a["id"])
        rc["etf_nbbo"][0].update(bid=601.24, ask=601.26)
        del rb["cadena"]
        fs = eco.calcular([c,b,a], [rc,ra,rb])
        self.assertEqual(len({f["overlap_group"] for f in fs if f["rol"] == "evento"}), 1)
        self.assertTrue(all(f["capital"] == 10000 for f in fs))
        reporte = eco.tabla(fs)
        rows = {r["serie"]:r for r in reporte["resumen"] if r["periodo"] == "prospectivo"
                and r["corte"] == "todos" and r["x"] == 1}
        par = rows["SEÑAL−CONTROL"]
        self.assertEqual((par["n_asignado"],par["n_conocido"],par["fraccion_emparejada"]), (1,1,.5))
        self.assertAlmostEqual(par["media"], 10000*1.2/601.25)
        v = rows["VERTICAL"]
        self.assertTrue(v["inconcluso_captura"])
        self.assertEqual((v["n_fallo_captura"],v["n_conocido"],v["total"]), (1,1,None))
        self.assertGreater(v["total_conocido"], 0)
        self.assertEqual(rows["VERTICAL−ETF ambos ejecutables"]["n_eventos"], 1)
        attr = reporte["atribucion"][0]
        self.assertAlmostEqual(attr["diferencia"], sum(attr[k] for k in
                               ("mid","bil","spread","comisiones","prestamo")))
        b["periodo"] = "diagnostico"
        self.assertEqual(len({f["overlap_group"] for f in eco.calcular([a,b],[ra,rb])}), 2)
        b.update(etf=a["etf"], periodo=a["periodo"])
        with self.assertRaisesRegex(ValueError, "enfriamiento"):
            eco.calcular([a,b],[ra,rb])

    def test_bootstrap_por_dia_y_leave_one_out(self):
        obs = [("a", 10), ("a", 20), ("b", -4), ("c", None)]
        stats = eco.distribucion(obs)
        self.assertEqual(stats["ic90"], [-4, 15])
        self.assertEqual(stats["sin_un_dia"]["a"], -4)
        self.assertEqual(stats["sin_un_dia"]["b"], 15)
        self.assertTrue(stats["fragil"])
        self.assertEqual(stats["dias_positivos_pct"], 50)
        self.assertIsNone(eco.distribucion([("c",None)])["total_conocido"])

    def test_desempates_dte_strike_ancho_y_sizing_a_x1(self):
        for d in (1,-1):
            s,r = ejemplo(d)
            t = eco.instante(s["E"])
            s["etf_nbbo"][0].update(bid=299.99, ask=300.01)
            larga = "299.5" if d == 1 else "300.5"
            corta = str(float(larga)+d)
            ql,qc = next(iter(s["cadena"].values())).values()
            ql[0].update(bid=.80,ask=.82)
            qc[0].update(bid=.30,ask=.32)
            side = {larga:ql, corta:qc, str(float(larga)+2*d):[]}
            fechas = [(t.date()+timedelta(days=i)).isoformat() for i in (9,11)]
            s["cadena"] = {fechas[1]:{}, fechas[0]:side}
            ls,cs = next(iter(r["cadena"].values())).values()
            r["cadena"] = {fechas[0]:{larga:ls, corta:cs}}
            f = brazos(s,r)["VERTICAL",2]
            self.assertEqual((f["strike_largo"],f["strike_corto"],f["dte"]), (larga,corta,9))
            self.assertEqual(f["cantidad"], 3)
            self.assertEqual(f["nocional_escenario"], D(162))

    def test_vacio_y_rechazo_sin_yield(self):
        vacio = eco.tabla(eco.calcular([],[]))
        self.assertTrue(all(r["media"] is None and r["total"] is None and r["n_eventos"] == 0
                            for r in vacio["resumen"]))
        s,r = ejemplo(-1)
        s.update(prestamo=None, bil=[])
        f = brazos(s,r)["ETF",1]
        self.assertEqual(f["estado"], "capture_failure")
        self.assertEqual(f["rechazo_observado"], "borrow_unverified")
        self.assertIsNone(f["neto"])

    def test_enlaces_ambiguos_y_controles_sin_pareja(self):
        a, ra = ejemplo()
        c, rc = ejemplo(dia=22, clave="C")
        c["rol"] = "control"
        self.assertTrue(all(f["control_id"] is None for f in eco.calcular([a,c],[ra,rc])
                            if f["rol"] == "evento"))
        for entradas, salidas in (([a,a], []), ([a],[ra,ra]), ([a],[rc])):
            with self.assertRaises(ValueError):
                eco.calcular(entradas,salidas)
        c.update(event_id=a["id"], direccion=-1)
        with self.assertRaises(ValueError):
            eco.calcular([a,c],[ra,rc])

    def test_bar_proxy(self):
        s,r = ejemplo()
        s.update(modo_etf="bar_proxy", periodo="diagnostico", barra=dict(ts=s["E"],open=200))
        r["barra"] = dict(ts=r["etf_nbbo"][0]["ts"],open=201)
        f = brazos(s,r)["ETF",1]
        self.assertEqual(f["pnl_mid"], 49)
        self.assertEqual(f["spread"], 49*D(".0401"))
        s["periodo"] = "prospectivo"
        with self.assertRaises(ValueError):
            brazos(s,r)

    def test_cli_lectura_archivos_y_proteccion(self):
        script = Path(eco.__file__)
        with tempfile.TemporaryDirectory(dir=script.parent) as tmp:
            p = Path(tmp)
            s,r = ejemplo()
            ins, outs = [p/k for k in ("snapshots.jsonl","resultados.jsonl")]
            ins.write_text(json.dumps(s),encoding="utf8")
            outs.write_text(json.dumps(r),encoding="utf8")
            nuevo = p/"economia.json"
            cmd = [sys.executable,"-B",str(script),"tabla","--snapshots",str(ins),
                   "--resultados",str(outs),"--formato","json","--salida",str(nuevo)]
            subprocess.run(cmd,check=True,capture_output=True)
            reporte = json.loads(nuevo.read_text(encoding="utf8"))
            self.assertEqual(len(reporte["detalle"]),5)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(json.loads(ins.read_text()),s)
            md = subprocess.run(cmd[:-4],capture_output=True,check=True)
            self.assertIn(b"Total", md.stdout)


if __name__ == "__main__":
    unittest.main()
