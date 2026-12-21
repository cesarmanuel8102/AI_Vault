# Pérdidas extremas en las barras de minuto de QC LEAN

En SPY, el primer cruce observable del stop ocurrió entre el cierre y la primera barra de la sesión siguiente. En IWM, el coste de cruzar los spreads de las dos patas a las 14:01 explica 1.142 USD de la pérdida neta de 1.202,40 USD. Las ocho salidas de casos y controles reproducen al centavo el bid liquidable registrado en v2.

Proyecto aislado `41352137`, corrida final [f90668aebdb5df5c223e24967cc4a0c4](https://www.quantconnect.com/terminal/processCache?request=embedded_backtest_41352137_f90668aebdb5df5c223e24967cc4a0c4). Estado QC `Completed.`, progreso 100 %, cero órdenes. La primera corrida `08449313be25a851ede24dcf52721ba8` terminó con cero órdenes. En la final se dividieron las estadísticas para evitar truncamiento y se contaron exclusivamente minutos de mercado regular.

## Cobertura de las cinco operaciones

Se aplicó la selección fijada en la sección 0 del [informe fuente](../AUDITORIA_PERDIDAS_EXTREMAS.md) en `87dd79b`. Cada intervalo va de la barra de entrada de las 10:30 ET a la última salida, ambas incluidas. El denominador procede del calendario de la bolsa en LEAN. Un minuto completo contiene TradeBar del ETF y QuoteBar de las dos patas con ambos lados positivos y sin cruce interno.

| Operación v2 | Vertical larga/corta, vencimiento 2026 | Minutos completos / esperados | Salidas ET | Medio spread de salida en USD por tramo |
|---|---|---:|---|---:|
| SPY F1-05 / F3-04 | P655/P635, 14 abr | 1.502/1.502 | 8 abr 09:31 | 8,00 |
| IWM F2-10 | C295/C303, 2 jul | 212/212 | 17 jun 14:01 | 1.142,00 |
| SPY control F1-04 / F3-03 | P662/P643, 2 abr | 414/414 | 24 mar 09:41 y 10:53 | 19,50 / 43,00 |
| SPY control F1-06 / F3-05 | C682/C694, 24 abr | 2.073/2.073 | 14 abr 13:21 y 17 abr 12:32 | 12,50 / 17,50 |
| IWM control F2-11 | C293/C301, 2 jul | 722/722 | 22 jun 09:57 y 23 jun 09:31 | 6,00 / 15,00 |

En los 4.923 minutos hubo cero barras ausentes o marcadas fill-forward en cada una de las tres series y cero bids liquidables no positivos. Para los dos casos hubo cero cruces previos al cierre de un minuto entre la entrada y la salida. En los controles cada tramo cierra un spread, frente a dos spreads del caso SPY y cuatro del caso IWM.

## Qué explica cada pérdida

**SPY.** La última observación del 7 de abril quedó encima del stop. Hasta las 09:31 del 8 de abril transcurrieron 1.051 minutos de reloj. Entre ambos cierres de barra el ETF subió 2,5856 % y el bid liquidable del vertical cayó 3,74 por spread. El ancho de la corta en la salida igualó su mediana previa durante la tenencia. La variación del vertical valorado a precios medios fue −936 USD. Restando 8 USD por cruzar en la entrada, 8 USD en la salida y 5,20 USD en comisiones se obtiene **−957,20 USD por variante**. El diagnóstico sitúa la discontinuidad entre sesiones a resolución de minuto.

**IWM.** Entre las 14:00 y las 14:01 el ETF cayó 0,7102 % y el bid liquidable bajó 1,91 por spread. El ancho bid/ask de la corta fue **105,25 veces** su mediana previa durante la tenencia y representó el 73,73 % del ancho combinado de las patas. En las dos salidas del control IWM los múltiplos fueron 1,25 y 3,00. El movimiento del vertical a precios medios entre entrada y salida fue −26 USD. Restando 24 USD por cruzar en la entrada, 1.142 USD en la salida y 10,40 USD en comisiones se obtiene **−1.202,40 USD**. Las barras de QC confirman un spread de salida extraordinariamente ancho. El mid también depende de ese ancho.

## Interpretación y reproducción

`main.py` suscribe los contratos exactos directamente, con fill-forward habilitado, y el ETF en modo raw (sin ajuste). Usa cierres bid/ask de QuoteBar, cantidades históricas del tramo y multiplicador 100. El coste de salida es la mitad de la suma de los anchos de ambas patas por cantidad y multiplicador. `evidencia.json` conserva agregados por operación y salida, con fechas MMDDhhmm en ET. En `flags` el orden es ETF, larga, corta. En `size_ok` se compara el último tamaño bid de la larga y ask de la corta con la cantidad del tramo. En las ocho salidas ambas comparaciones se cumplen. Los contadores ausentes valen cero.

La marca fill-forward describe la barra completa. La frescura de cada lado, su simultaneidad intraminuto, la firmeza y profundidad del combo, y su precio ejecutable real siguen indeterminados. La suscripción directa tampoco reconstruye la pertenencia a la cadena filtrada de la estrategia original. La medición recoge cambios de precio entre cierres observables y no atribuye dólares a spot, IV o theta por separado. El contrachequeo independiente de acciones corresponde a un informe aparte.

Con Python y LEAN CLI autenticado (versión usada 1.0.225), ejecutar desde este directorio:

```powershell
python cloud.py
```

Cada ejecución crea un proyecto Python nuevo, carga solo `main.py`, compila, espera el fin del backtest y escribe `evidencia.json`. Para verificar la corrida publicada y regenerar el archivo con los agregados:

```powershell
python cloud.py --collect 41352137 f90668aebdb5df5c223e24967cc4a0c4
```

El comando directo de backtest de la CLI exigió un `lean.json` local. El cliente API incluido en la misma instalación permitió ejecutar todo el diagnóstico en cloud con la autenticación existente. El hash en la evidencia corresponde al fuente enviado en UTF-8 sin BOM con saltos LF.
