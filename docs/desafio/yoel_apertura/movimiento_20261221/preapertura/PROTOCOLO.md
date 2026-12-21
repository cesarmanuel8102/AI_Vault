# Ensayo de preapertura

Decisión a las 09:25 ET. Periodo principal del 01-01-2025 al 25-10-2026. Se precalientan los históricos desde el 15-11-2024. Universo ETF fijo DIA, GLD, IWM, QQQ, SPY, USO. TOP50 según la fila efectiva de 41352874/rankings-v2.json para esa sesión. La unión de símbolos solo permite precalentar datos. Ningún nombre externo participa en el ranking de la fecha.

- **Gráfico solo.** Se agregan por separado los minutos regulares hasta el cierre real de cada sesión, incluidas medias sesiones. Se exigen 20 sesiones anteriores consecutivas con barras de apertura y cierre y al menos el 90 % de sus minutos. Precios raw. Los splits reinician el histórico. No se ajustan dividendos en efectivo. Rango porcentual diario = (máximo − mínimo) / cierre. Compresión C = mediana de las últimas cinco sesiones / mediana de las veinte. Ubicación L = (último cierre − mínimo de 20 sesiones) / (máximo − mínimo de 20 sesiones). Dirección larga si L > 0,5, corta si L < 0,5. Prioridad = |2L−1| / C. Se eliminan los empates de dirección y denominadores degenerados.
- **Gráfico confirmado.** Mismo score y dirección. Además se exige gap del mismo signo, volumen relativo ≥ 1 y gap de SPY plano o alineado. No se rellenan cupos con nombres que suspenden la confirmación.
- **Premarket solo.** Gap desde el cierre regular anterior hasta la última transacción del intervalo 08:30–09:25. Se requieren al menos cinco barras con volumen y última barra terminada a partir de 09:21. Volumen relativo = volumen total de esa ventana / mediana de las ventanas válidas en las diez sesiones anteriores, con al menos ocho válidas. Prioridad = |gap| × mín(volumen relativo, 3), multiplicado por 0,75 con SPY contrario. Dirección = signo del gap. Se requiere gap observable de SPY. Se excluye el gap cero.
- **Selección.** Mayor prioridad primero y desempate alfabético, separadamente para cada fecha, grupo y regla. Cupos 1 ETF y 10 acciones. El resto principal son los elegibles fuera del cupo. Los inelegibles quedan identificados por motivo y conservan los resultados futuros observables. Datos de transacciones de minuto sin relleno. Ninguna barra regular actual participa en las listas.
- **Resultados.** Desde el cierre de la primera barra posterior a las 09:30 o 10:30 ET, ventanas 09:31–10:01 y 10:31–11:01. Comparación de espera con salida común a las 11:01. Movimiento absoluto terminal, retorno firmado según la dirección congelada y máxima excursión absoluta (esta última exige las 30 barras y no se interpreta como ganancia). Secundario: si supera el nivel técnico en las 30 barras tras las 09:31, distinguir cierre a las 10:01 de vuelta dentro del rango frente a cierre en o fuera del nivel.
- **Economía.** Acciones o participaciones ETF, hasta 10.000 USD por observación, con cantidad limitada por el tamaño mostrado al entrar. Largo compra al ask y vende al bid, corto al revés. A la salida debe haber capacidad para esa misma cantidad. Comisión supuesta por lado máx(1 USD, 0,005 USD/acción). Son cruces indicativos al cierre de barras de cotización, sin cola, impacto, préstamo ni confirmación de ejecución. Cada nombre es una oportunidad independiente.
- **Falsación descriptiva.** Sin ajuste posterior de reglas. En cada grupo y lista, diferencia media diaria elegidos menos resto: si la excursión de apertura no supera cero, falla la predicción de expansión en esta muestra. Si aumenta la excursión pero el diferencial de retorno firmado no es positivo, falla la tesis de aprovechamiento direccional. La reversión tras cruzar el nivel es la hipótesis adversaria. Una lista con resultado económico por dólar inferior o igual al esperar no justifica adelantar la entrada en esa comparación. La referencia temporal usa el mismo símbolo y dirección. El filtro independiente que se decide a las 10:30 constituye una comparación adicional con el archivo del propietario.


## Claves para el cruce dentro de QC

El CSV interno verificado tiene una fila por fecha ET (YYYYMMDD) y ticker. La columna decision_et usa hora de Nueva York. Para cada sufijo graf, conf, pre, falta vacío indica que hubo señal evaluable; elegido=1 identifica seleccionados, 0 elegibles fuera del cupo, y vacío inelegibles. Los rangos, scores, fechas extremas del histórico, última barra premarket y métricas posteriores están en el archivo interno detallado. score_conf hereda el score técnico solo cuando pasan las confirmaciones. ultimo_minuto_pre son minutos desde medianoche ET. Cruce interno en Research:

```python
from io import StringIO
import pandas as pd
from AlgorithmImports import QuantBook

qb = QuantBook()
key = "41378025/preapertura-v1/listas_por_fecha_ticker.csv"
flags = pd.read_csv(StringIO(qb.object_store.read(key)), dtype={"fecha": str})
assert len(flags) == 25424 and not flags.duplicated(["fecha", "ticker"]).any()
```

El cruce agregado con el filtro de las 10:30 emplea las observaciones de su propio archivo interno 41378051/result.json. Solo cuenta una etiqueta 10:30 cuando hay una fila observada para esa fecha y símbolo. En cruce_1030.csv el retorno firmado y el P&L son los de la dirección decidida por ese filtro. En resumen_global y resumen_anual, espera conserva la dirección de las 09:25. El cruce de las posiciones de cartera lo ejecuta el propietario.
