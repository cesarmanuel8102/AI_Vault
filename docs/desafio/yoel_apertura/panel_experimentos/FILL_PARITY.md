# Comparación estricta de ejecuciones canónicas

`compare_fill_ledgers.py` compara dos CSV con el esquema exacto de `ampliacion_en_curso/fills_qc.csv`. No descarga backtests, no interpreta respuestas QC desconocidas, no transforma órdenes en fills ni modifica el estado del runner.

## Qué verifica

Compara cada evento con su contrato, opción de origen, timestamp, motivo, cantidad, precio, comisión, multiplicador y bid/ask. Las cantidades, precios y costes usan `Decimal` y se exige igualdad numérica exacta, sin tolerancia monetaria. Los timestamps deben incluir zona horaria y se normalizan a UTC; dos representaciones de la misma hora son equivalentes.

Los eventos con cotizaciones desconocidas conservan esa distinción. No se sustituyen por cero. Una cotización conocida en una fuente y desconocida en la otra produce diferencia. NaN, infinitos, comisiones vacías, multiplicadores ausentes/incorrectos, cantidades inválidas y timestamps sin zona causan error.

Hay dos comprobaciones: igualdad del conjunto de eventos **incluyendo su multiplicidad**, e igualdad de su secuencia cronológica por contrato. Cuando dos eventos del mismo contrato tienen el mismo timestamp, se conserva el orden relativo del CSV. Si el exportador no puede certificar ese orden, la comparación estricta queda pendiente; no se reordena para conseguir un resultado positivo. Un duplicado no se elimina.

Los IDs de orden pueden cambiar entre proyectos. Se guardan en el informe con la referencia al registro fuente, pero no se exige que sus valores coincidan. La comparación no se limita a netos agregados: compensar un dólar de comisión de una operación con otro dólar en otra operación no oculta el cambio.

Se exige al menos un evento en cada cartera seleccionada. `--expected-count` significa **número de filas/eventos**, mientras que `--expected-entries` significa número de filas cuyo motivo es `ENTRY`. En el control amplio 2026 hay 143 entradas y 338 eventos. No deben confundirse ambas cifras.

## Ejecutar cuando exista el CSV de la réplica

Desde la raíz de la rama de investigación:

```powershell
python .\docs\desafio\yoel_apertura\panel_experimentos\compare_fill_ledgers.py --baseline .\docs\desafio\yoel_apertura\ampliacion_en_curso\fills_qc.csv --baseline-portfolio baseamplia-cap-20260101-20261218 --replica .\resultados_qc\control_replica_fills_qc.csv --replica-portfolio control-replica --expected-count 338 --expected-entries 143 --out .\resultados_qc\comparacion_control_replica_01.json
```

Los nombres del archivo y de la cartera de réplica son ejemplos: deben corresponder a una exportación real. El programa no crea esa exportación ni toma el CSV de referencia como si fuese una nueva corrida. El JSON de salida exige un nombre nuevo y no sobrescribe un informe anterior.

El informe conserva SHA-256 de ambos archivos completos, las carteras seleccionadas, los conteos, IDs de orden originales, diferencias por evento y contratos con secuencia diferente. Devuelve código 0 si los eventos coinciden y 1 si difieren; datos inválidos o destino existente causan error.

## Estados y alcance de la evidencia

- `DIFFERENT`: algún evento, multiplicidad, secuencia o conteo esperado difiere.
- `SELF_CHECK`: los eventos coinciden, pero ambos archivos tienen los mismos bytes. Es una comprobación del comparador, no una réplica independiente.
- `EVENTS_MATCH_ORIGIN_UNVERIFIED`: coinciden los eventos y los bytes de los archivos difieren. Eso tampoco autentica por sí solo una corrida QC independiente.

**Todos los resultados conservan `origin_verified=false` y `economic_replication_verified=false`.** Para certificar una réplica económica falta vincular la exportación a su proyecto/backtest, código, parámetros, entradas inmutables y eventos originales. Cambiar saltos de línea de una copia puede cambiar su hash sin crear una nueva corrida. El comparador nunca transforma ese cambio en una certificación de origen.

Las pruebas aquí ejecutadas incluyen una copia exacta del CSV publicado. Dio `SELF_CHECK` con 143 entradas y 338 eventos. No se afirma que se haya completado una réplica nueva en QC. La paridad de una corrida independiente permanece pendiente hasta contar con su exportación y procedencia verificadas.

## Pruebas

```bash
python -m unittest discover -s docs/desafio/yoel_apertura/panel_experimentos -p test_compare_fill_ledgers.py -v
```

Seis pruebas pasan: copia real rotulada correctamente, deriva de comisiones compensada, equivalencia UTC con IDs distintos, entrega de acciones ausente, multiplicidad/orden de eventos empatados, y datos inválidos o carteras vacías. Se observaron sus fallos antes de implementar el comparador.
