#!/usr/bin/env python3
"""Test extremo a extremo con un evento SINTÉTICO etiquetado.

Todo ocurre en un directorio temporal (tmp): el registro real
(../registro_eventos.csv) no se lee para escribir ni se modifica; solo se
comprueba que no contiene la etiqueta sintética.

Ejecutar:  python3 test_captura_evento.py
"""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SCRIPT = AQUI / "captura_evento.py"
REGISTRO_REAL = AQUI.parent / "registro_eventos.csv"

# Evento inventado solo para el test. Bruto = (1.40-1.00)*2*100 = 80.00;
# costos x1 = 2.60; neto = 77.40; exceso = 77.40 - 0.10 = 77.30.
EVENTO_SINTETICO = {
    "event_id": "SINTETICO_NO_REAL_0001",
    "brazo": "VWAP",
    "multiplicador_costos": "1",
    "fecha_hora_ET": "2026-12-21T10:05:00-05:00",
    "etf": "SPY",
    "direccion": "LARGO",
    "control_id": "SINTETICO_NO_REAL_0001_CONTROL",
    "elegible": "1",
    "ejecutable": "1",
    "motivo_rechazo_codigo": "NINGUNO",
    "motivo_rechazo_detalle": "",
    "instrumento_descripcion": "SINTETICO vertical CALL SPY 680/681",
    "vencimiento": "2026-12-31",
    "tipo_opcion": "CALL",
    "strike_largo": "680",
    "strike_corto": "681",
    "contratos": "2",
    "multiplicador_contrato": "100",
    "capital_asignado_usd": "200.00",
    "entrada_fecha_hora_ET": "2026-12-21T10:06:00-05:00",
    "entrada_precio": "1.00",
    "entrada_bid": "0.95",
    "entrada_ask": "1.00",
    "entrada_quote_id": "SINTETICO_Q_IN_1",
    "entrada_fill_shadow_id": "SINTETICO_FILL_SHADOW_IN_1",
    "salida_fecha_hora_ET": "2026-12-21T14:30:00-05:00",
    "salida_precio": "1.40",
    "salida_bid": "1.40",
    "salida_ask": "1.45",
    "salida_quote_id": "SINTETICO_Q_OUT_1",
    "salida_fill_shadow_id": "SINTETICO_FILL_SHADOW_OUT_1",
    "motivo_salida": "OBJETIVO_SINTETICO",
    "mov_fav_usd": "95.00",
    "mov_adv_usd": "-30.00",
    "mov_fav_pct_capital": "47.50",
    "mov_adv_pct_capital": "-15.00",
    "pnl_bruto_usd": "80.00",
    "costos_base_usd": "2.60",
    "costos_usd": "2.60",
    "pnl_neto_usd": "77.40",
    "bil_retorno_usd": "0.10",
    "exceso_efectivo_usd": "77.30",
    "fuente_cotizaciones": "SINTETICO_NO_REAL (test, sin mercado)",
    "notas": "SINTETICO_NO_REAL: no es un evento prospectivo; solo test en tmp.",
}


def correr(*args, debe_fallar=False):
    resultado = subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8")
    if debe_fallar:
        assert resultado.returncode != 0, resultado.stdout
    else:
        assert resultado.returncode == 0, resultado.stderr
    return resultado


def main():
    hash_real_antes = hashlib.sha256(REGISTRO_REAL.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="vwap_shadow_test_") as tmp:
        tmp = Path(tmp)
        registro = tmp / "registro_sintetico.csv"
        evento_json = tmp / "evento_sintetico.json"
        tabla = tmp / "tabla_agregada.md"
        evento_json.write_text(json.dumps(EVENTO_SINTETICO), encoding="utf-8")

        # 1) Captura -> 2) validación -> 3) agregación, todo en tmp.
        correr("capturar", "--registro", str(registro),
               "--evento-json", str(evento_json))
        salida = correr("validar", "--registro", str(registro)).stdout
        assert "1 filas, 1 eventos únicos" in salida, salida
        correr("agregar", "--registro", str(registro), "--salida", str(tabla))
        texto = tabla.read_text(encoding="utf-8")
        fila_esperada = ("| VWAP_x1_SPY_LARGO | 1 | 1 | 200.00 | 80.00 | 2.60 "
                         "| 77.40 | 77.30 | 77.40 | 77.40 | 0.00 |")
        assert fila_esperada in texto, texto
        assert "| CONTROL_x2_IWM_CORTO | 0 | 0 |" in texto, texto

        # 4) Duplicado rechazado; 5) PnL incoherente rechazado.
        correr("capturar", "--registro", str(registro),
               "--evento-json", str(evento_json), debe_fallar=True)
        malo = dict(EVENTO_SINTETICO, event_id="SINTETICO_NO_REAL_0002",
                    pnl_neto_usd="999.99")
        evento_json.write_text(json.dumps(malo), encoding="utf-8")
        correr("capturar", "--registro", str(registro),
               "--evento-json", str(evento_json), debe_fallar=True)

    # El registro real queda intacto y sin rastro del sintético.
    assert hashlib.sha256(REGISTRO_REAL.read_bytes()).hexdigest() == hash_real_antes
    assert "SINTETICO" not in REGISTRO_REAL.read_text(encoding="utf-8")
    print("OK test extremo a extremo: captura+validación+tabla en tmp; "
          "registro real intacto y sin eventos sintéticos")


if __name__ == "__main__":
    main()
