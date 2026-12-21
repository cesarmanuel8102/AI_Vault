# Diagnóstico histórico de la señal VWAP 2026

El corte de la definición es `87dd79b`, §§2, 3, 7, 10 y 13 del [prerregistro](../PREREGISTRO_VWAP_SHADOW.md). La unidad de frecuencia es una sesión regular por ETF, incluidos los días sin señal. El corte histórico es el 19 de diciembre de 2026 inclusive. Todos los resultados pertenecen a `diagnostico_2026`.

## Resultado del corte

Massive cubrió 243 de 243 sesiones completas por ETF, del 2 de enero al 18 de diciembre. Se validaron 18.918 barras por ETF, incluidas las 42 del cierre anticipado del 27 de noviembre. Hubo 30 eventos en 28 fechas, 13 en SPY y 17 en IWM. Ocho recuperaciones quedaron fuera de horario. Se registraron 2.347 candidatos de control y se asignaron 16 de ellos a eventos distintos (53,3 % de los eventos). De los 14 eventos sin control, diez carecían de ventana intrasesión suficiente para RV60.

| Medición histórica | Denominador | Media |
|---|---:|---:|
| Retorno direccional a 60 minutos, aperturas como proxy de mid | 30 eventos | −9,39 pb |
| Diferencia direccional evento menos control, misma convención | 16 pares | −5,96 pb |

Los 17 largos tienen desglose ETF con spread modelado y comisiones. Los 13 cortos carecen de préstamo verificado. El PnL neto completo queda desconocido en los 30 eventos por falta de yield BIL. La vertical también queda desconocida en los 30 por falta de NBBO archivado. Las cifras anteriores describen la señal histórica bruta y su subconjunto emparejado. [Métricas y hashes de origen](resumen.json)

## Reproducción

Desde `docs/desafio/vwap_shadow`, con Python 3.10+, tzdata en Windows y `exchange_calendars==4.13.4`, pasar la ruta privada que contiene `SPY01.csv` hasta `IWM12.csv`. La variable de PowerShell `$datos` representa esa ruta.

```powershell
python -B diagnostico_senal/reproducir.py --datos $datos
python -B codigo/test_senales.py -v
python -B codigo/test_captura_evento.py
```

Para obtener meses ausentes, añadir `--descargar` y suministrar `MASSIVE_API_KEY` por entorno. El origen es Massive Custom Bars (acciones), `/v2/aggs/ticker/{ticker}/range/5/minute/{desde}/{hasta}`, por mes, `adjusted=false&sort=asc&limit=50000`. La corrida archivada usó el conector oficial de Massive. Cada CSV conserva inicio Unix en milisegundos, apertura, máximo, mínimo, cierre y volumen (`t,o,h,l,c,v`) de las 09:30 a antes de las 16:00 ET. Los hashes identifican los bytes de esa descarga concreta. Una nueva serialización o revisión del proveedor puede alterar el hash.

El reproductor toma apertura y cierre del calendario XNYS, convierte las marcas con `America/New_York` y recorre la rejilla de cinco minutos hasta el cierre efectivo. El 27 de noviembre la última barra elegible de señal empieza a las 11:50 ET para una entrada a las 11:55. Un hueco, dato no finito, duplicado, volumen no positivo u OHLC incoherente bloquea el resto de la sesión del ETF. Los eventos ya observados se conservan. [Calendario oficial NYSE 2026](https://www.nyse.com/publicdocs/nyse/ICE_NYSE_2026_Yearly_Trading_Calendar.pdf)

`resumen.json` contiene cobertura, métricas y SHA-256 por fichero. En el directorio **privado** se regeneran `sesiones.jsonl` (denominadores, anomalías y estados) y `registros.jsonl` (eventos, candidatos, controles asignados, supresiones y mediciones). Una corrida con menos meses contabiliza también las sesiones ausentes. El descarte de la cola al corte se registra como `control_missing`.

## API para captura en observación

Importar de `codigo/senales.py`. El llamador conserva el calendario y los archivos de captura. Crear una cola por ETF y periodo de estudio. En cada sesión oficial, incluso sin barras, llamar una vez a `abrir`. Devuelve los IDs que acaban de agotar sus cinco sesiones. Crear un motor nuevo por ETF al abrir la sesión.

```python
cola = Controles(etf)                       # persiste entre sesiones
vencidos = cola.abrir(fecha_sesion)         # date local de la sesión
motor = Sesion(etf, fecha_sesion, cierre_et)  # cierre_et es datetime.time
barra = Barra(inicio, apertura, maximo, minimo, cierre, volumen)
for registro in motor.ingerir(barra, observado=hora_de_recepcion):
    event_id_asignado = cola.registrar(registro)
    # Archivar ahora el registro y el enlace devuelto, antes de medir el horizonte.
```

`inicio` y `observado` requieren zona horaria. Pasar una barra por cierre desde las 09:30 en orden. Una llamada antes del cierre lanza `ValueError` y permite reintentar. Para un slot ausente usar `motor.fallo("barra_ausente")`. Al cierre, `motor.finalizar()` devuelve el primer fallo o `None`; `motor.conteos` da estados y transiciones, `motor.puntos` el prefijo íntegro con VWAP, dispersión y z. Cada emisión tiene `tipo`, ID, ETF, dirección numérica, entrada ET, franja, RV60, cubeta y métricas de barra. La recuperación incluye los inicios de establecimiento, retroceso y recuperación. `registrar` devuelve el ID del evento al asignar un CONTROL y `None` en los demás casos. Repetir el ID dentro de la sesión reproduce el enlace. Tras reiniciar el proceso, reconstruir las colas reproduciendo sesiones y avisos archivados en su orden original.

La dispersión usa la actualización ponderada de Welford. Para RV60 se requieren 12 retornos cierre/cierre intrasesión anteriores a la barra evaluada (13 cierres). Antes de disponer de ellos RV60 queda ausente. El evento se conserva y el candidato consume su intervalo de 60 minutos, aunque una cubeta desconocida impide la asignación. La franja se calcula sobre E. El estado para candidato se observa al cierre de la barra, después de las transiciones. Una recuperación suprimida tampoco genera control. El límite por cierre anticipado se aplica a entradas de eventos y de candidatos.

## Qué miden los importes

El retorno direccional usa las aperturas de E y E+60 y se expresa en puntos básicos. Son proxies de mid. Para largos se dimensiona a 10.000 USD sobre la entrada con medio spread de 1 pb. Se mantiene el número de acciones al duplicar spread y comisión en ×2. Los desgloses individuales quedan en el archivo privado. La función `costes_nbbo` también admite cotizaciones ya validadas por pata para una vertical y cantidades ×1 fijadas por el llamador. Este diagnóstico carece de archivo de NBBO de opciones, préstamo por evento y yield BIL en E. Se registra `capture_failure` para vertical y efectivo, `borrow_unverified` para cortos y neto total desconocido para ambos sentidos. La diferencia emparejada se calcula únicamente sobre pares con ambas aperturas disponibles. El diagnóstico histórico mide frecuencia y mecánica dentro de muestra.
