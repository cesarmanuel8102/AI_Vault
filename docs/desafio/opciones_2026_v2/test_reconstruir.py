#!/usr/bin/env python3
"""Tests de la reconstruccion F1/F2/F3 desde exportaciones/ (clon limpio).
Uso: python3 -m unittest test_reconstruir.py -v"""
import csv, hashlib, json, subprocess, sys, unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent

def rows(p):
    with open(BASE / p, newline="") as fh:
        return list(csv.DictReader(fh))

class TestReconstruccion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(BASE / "reconstruir.py")],
                       check=True, capture_output=True)
        cls.res = {r["corrida"]: r for r in rows("resultados/tabla_resumen.csv")}
        cls.reg = {r["corrida"]: r for r in
                   json.loads((BASE / "registro_corridas.json").read_text())["corridas"]}

    def test_hashes_codigo(self):
        for line in (BASE / "codigo/SHA256SUMS").read_text().splitlines():
            h, rel = line.split()
            self.assertEqual(hashlib.sha256((BASE / rel).read_bytes()).hexdigest(), h, rel)

    def test_definiciones_variantes(self):
        for ver in ("original", "v2"):
            txt = {v: next((BASE / "codigo" / ver).glob(f"*{v.lower()}_*.py")).read_text()
                   for v in ("F1", "F2", "F3")}
            self.assertIn('TICKER = "SPY"', txt["F1"]); self.assertIn("BB_CONTEXTO = False", txt["F1"])
            self.assertIn('TICKER = "IWM"', txt["F2"]); self.assertIn("BB_CONTEXTO = False", txt["F2"])
            self.assertIn('TICKER = "SPY"', txt["F3"]); self.assertIn("BB_CONTEXTO = True", txt["F3"])

    def test_equity_reconcilia_salvo_f1_original(self):
        for cid, r in self.res.items():
            dif = abs(float(r["dif_equity_qc_menos_rec"]))
            if cid == "F1-ORIGINAL":
                self.assertAlmostEqual(dif, 964.00, places=2)  # residual MTM sin fill
                self.assertIn("SPY260402P00657000", r["residuales_finales"])
            elif cid == "F3-ORIGINAL":
                self.assertAlmostEqual(dif, 0.01, places=2)
            else:
                self.assertAlmostEqual(dif, 0.0, places=2, msg=cid)

    def test_fees(self):
        self.assertAlmostEqual(float(self.res["F1-ORIGINAL"]["dif_fees_qc_menos_rec"]), 1.00)
        for cid in ("F2-ORIGINAL", "F1-V2", "F2-V2", "F3-V2"):
            self.assertAlmostEqual(float(self.res[cid]["dif_fees_qc_menos_rec"]), 0.0, msg=cid)

    def test_teorico(self):
        for cid, esperado in (("F1-ORIGINAL", -1059), ("F2-ORIGINAL", -2488),
                              ("F3-ORIGINAL", 572)):
            rec = float(self.res[cid]["pnl_teorico_neto_reconstruido"])
            self.assertLess(abs(rec - esperado), 1.0, cid)  # registro redondeado

    def test_ops_y_f3(self):
        self.assertEqual([int(self.res[c]["senales_intentadas"]) for c in
                          ("F1-ORIGINAL","F2-ORIGINAL","F3-ORIGINAL","F1-V2","F2-V2","F3-V2")],
                         [16, 16, 10, 10, 14, 9])
        # F3: 10 original, 9 no externas (teorico), 9 v2
        self.assertEqual(int(self.res["F3-ORIGINAL"]["cerradas_externas"]), 1)
        self.assertEqual(int(self.res["F3-ORIGINAL"]["spreads_cerrados_limpios"]), 9)

    def test_v2_sin_rechazos_ni_externas_y_sin_doble_descuento(self):
        # bruto v2 = pnl_aprox EXIT (spread dentro); neto = bruto - fees una vez
        for cid, bruto in (("F1-V2", -2136.0), ("F2-V2", -2481.0), ("F3-V2", -351.0)):
            r = self.res[cid]
            self.assertEqual(int(r["rechazos_invalid"]), 0, cid)
            self.assertEqual(int(r["cerradas_externas"]), 0, cid)
            self.assertAlmostEqual(float(r["bruto_fills"]), bruto, places=2, msg=cid)
            self.assertAlmostEqual(float(r["neto_cash"]),
                                   bruto - float(r["fees_reconstruidas"]), places=2, msg=cid)

    def test_atribucion_suma(self):
        atrib = rows("resultados/atribucion_teorico_vs_v2.csv")
        for var, teorico, neto_v2 in (("F1", -961.0, -2192.20), ("F2", -2398.0, -2594.40),
                                      ("F3", 639.0, -410.0)):
            rr = [a for a in atrib if a["variante"] == var]
            self.assertAlmostEqual(sum(float(a["pnl_teorico_registrado"] or 0) for a in rr),
                                   teorico, places=2, msg=var)
            self.assertAlmostEqual(sum(float(a["neto_v2"] or 0) for a in rr),
                                   neto_v2, places=2, msg=var)

    def test_sin_credenciales(self):
        for p in BASE.rglob("*"):
            if p.is_file() and p.suffix in (".md", ".json", ".csv", ".py") \
                    and p.name != Path(__file__).name:
                t = p.read_text(errors="ignore").lower()
                for bad in ("api" + "_key", "pass" + "word", "tok" + "en=", "sec" + "ret"):
                    self.assertNotIn(bad, t, f"{p}: {bad}")

if __name__ == "__main__":
    unittest.main()
