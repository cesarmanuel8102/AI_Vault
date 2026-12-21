"""Comprobaciones de cobertura ante un equipo apagado o un proceso interrumpido."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

import exchange_calendars as xcals

from jornada import report
from recorder import Archive


class JornadaTests(unittest.TestCase):
    def test_sesion_ausente_conserva_ambos_denominadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = report(Path(tmp), date(2026, 12, 21), xcals.get_calendar("XNYS"))
        self.assertEqual([r["etf"] for r in result["cobertura"]], ["SPY", "IWM"])
        self.assertTrue(all(r["senales"] is None and r["estado"] == "sin_cierre_de_sesion"
                            for r in result["cobertura"]))

    def test_aviso_sobrevive_a_caida_antes_de_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            day = date(2026, 12, 21)
            archive = Archive(root / "vwap", day)
            archive.put("avisos", id="VWAP-20261221-SPY-1105-1", rol="evento", periodo="prospectivo",
                        E="2026-12-21T11:05:00-05:00", etf="SPY", direccion=1, faltantes={})
            result = report(root, day, xcals.get_calendar("XNYS"))
            rows = result["informe"]["resumen"]
            matched = [r for r in rows if r["periodo"]=="prospectivo" and
                       r["serie"]=="VERTICAL" and r["x"]==1 and r["corte"]=="todos"]
            self.assertEqual(len(matched), 1)
            self.assertEqual(matched[0]["n_fallo_captura"], 1)
            self.assertIsNone(matched[0]["total"])
