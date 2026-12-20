# Tests 85/15 — serie económica íntegra

Enmienda 2026-12-20 a la medición de la combinación 85/15 (ficha, protocolo
y arranque en `docs/desafio/`): la serie económica principal incluye todos
los días y meses del inicio fijado al endpoint; la pausa impide órdenes,
no la medición.

- `serie_economica.py` — implementación de referencia mínima de las reglas
  (curva principal sin días eliminados, valoración ausente provisional con
  última válida y antigüedad, vista operativa separada, categorías
  `PAPER_SIMULADO_MUSE` e IBKR sin fusionar).
- `test_serie_economica_integra.py` — escenario de un mes con posición
  abierta, fallo de salida, caída, día sin valoración, rebalanceo omitido
  en pausa y cierre con comisión: demuestra que el mes y su pérdida
  permanecen en la curva principal aunque la evaluación operativa falle.

Ejecutar (sin dependencias, Python 3.10+):

```bash
cd docs/desafio/tests_85_15
python3 test_serie_economica_integra.py
```
