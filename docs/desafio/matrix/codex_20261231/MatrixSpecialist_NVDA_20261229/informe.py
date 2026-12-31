from auditar import *
def table(df,cols=None):
    if cols is not None:df=df[cols]
    def row(x):return '| '+' | '.join(str(k) for k in x)+' |'
    return '\n'.join([row(df.columns),row(['---']*len(df.columns))]+[row(x) for x in df.to_numpy(dtype=object)])
def pretty(z):
    a=z[['grupo','modelo','n','Brier','acierto','MAE_pb','MAE_min','MAE_cond','Brier_cruce','lado_acierto']].copy()
    for k in ['acierto','lado_acierto']:a[k]=a[k].map(lambda b:f'{100*b:.2f}%')
    return table(a.round(6))
def comp(i,j,k):
    p=intervals[(intervals.referencia==i)&(intervals.candidato==j)&(intervals.metrica==k)]
    if not len(p):
        a,b,c=comp(j,i,k);return -a,-c,-b
    z=p.iloc[0];return z.mejora,z.inf95,z.sup95
rows=[]
for col in ['Brier','MAE_pb','MAE_min']:
    best=res[res.modelo.isin(['G','S','H'])].sort_values(col).iloc[0]
    others=[v for v in 'BGSH' if v!=best.modelo]
    wins=all(comp(o,best.modelo,col)[1]>0 for o in others)
    for o in others:
        a,b,c=comp(o,best.modelo,col)
        rows.append(dict(error=col,menor=best.modelo,rival=o,mejora=round(a,6),inf95=round(b,6),sup95=round(c,6),superior_todos='Sí' if wins else 'Sin demostrar'))
print(rows)
diff=pd.read_csv(O/'contraste_Massive.csv');valid=diff[diff.barras_ok==1]
def auditdiff():
    if valid.empty:return 'No hubo series completas para el control secundario.'
    a=valid
    return f"""En {len(a)} de 20 muestras pude verificar las 61 barras del segundo proveedor. Diferencia absoluta máxima de precio de origen {a.dif_origen_USD.abs().max():.5f} USD, de cierre {a.dif_final_USD.abs().max():.5f} USD y de magnitud {a.dif_magnitud_pb.abs().max():.4f} pb. Coincidencias en columnas binarias sobre las series completas.

{table(a.iloc[:,7:].sum().rename('coinciden').rename_axis('campo').reset_index())}"""
coverage=C[C.year>=2022].groupby('symbol',as_index=False)[['posibles','entrada','sin_contexto','sin_futuro','usable','cotizacion']].sum()
coverage=coverage.astype({'sin_contexto':object,'sin_futuro':object,'usable':object})
coverage.loc[coverage.symbol.isin(lab.CTX),['sin_contexto','sin_futuro','usable']]='—'
sources=f"""# Auditoría de fuentes · Matrix Specialist NVDA

## Datos utilizados y reproducidos en LEAN

[QuantConnect, acciones EE. UU.](https://www.quantconnect.com/docs/v2/writing-algorithms/securities/asset-classes/us-equity/requesting-data). Minutos de sesión regular, sin relleno, precios sin ajustar. El código valida cierre temporal, apertura y cierre positivos. Solo usa rendimientos intradía, sin comparar niveles o volumen absoluto entre sesiones de distinto factor. Los horarios usan Nueva York y el cierre de SPY. QC observa {rt['daysMS']} sesiones por año desde 2020. El calendario se infiere de los días recibidos, por lo que no detectaría un día ausente en los diez símbolos. Duplicados de minuto {rt['dupsMS']}, barras rechazadas explícitamente {rt['badMS']}. Los huecos se cuentan aparte. La simultaneidad es la del reloj de LEAN. La barra no acredita latencia real ni la hora de cada operación.

### Cobertura acumulada de evaluación 2022–2026

{table(coverage)}

Entrada requiere la apertura y los 31 últimos cierres consecutivos. Posibles ya descuenta medias sesiones incompatibles. Usable exige además contexto completo y los 60 cierres posteriores. Cotización se verifica por separado en todos los orígenes posibles, con puntas positivas ordenadas y tamaño positivo al cierre de la barra. No es una prueba de ejecución, antigüedad exacta o profundidad. SPY, QQQ y SMH solo aportan contexto. Ver [cobertura por año y franja, incluido entrenamiento](cobertura.csv).

## Segunda fuente

Massive, conector de mercado, consulta /v2/aggs/ticker/NVDA/range/1/minute con adjusted=false. Contraste de la primera muestra válida de cada trimestre con datos accesibles, sin escoger por resultado. Se cotejaron barras con inicio a las 10:14–11:14 de Nueva York y cierres de 10:15–11:15 en LEAN. Una comparación auxiliar inicial usó una hora equivocada en octubre. Se descartó y se comprobó la hora local según America/New_York en todos los ejemplos finales con 61 barras de 2025–26. La simulación de QC usa hora de Nueva York directamente. Sin reemplazar precios, etiquetas o métricas de QC. Posible origen común de datos. El plan de Massive rechazó muestras históricas por permisos y por límite de consultas. Los ceros de barras_ok significan ausencia de verificación externa. El contraste se limita a muestras recientes y no cubre los cinco años. [Detalle](contraste_Massive.csv).

{auditdiff()}

## Fuentes disponibles o documentadas, fuera de estos tres ajustes

* [Opciones de QC](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-equity-options). Fuente candidata para comprobar después el coste implícito del movimiento. No se verificaron las cadenas intradía de NVDA en esta prueba. No se atribuye información de opciones al especialista.
* [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) y [Tiingo en QC](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/tiingo/tiingo-news-feed). Fuentes documentadas. Falta acreditar recepción histórica, versiones y cobertura efectiva antes de cada decisión. No usé fechas de ejercicio, textos revisados ni calendarios actuales como información del pasado.
* [IBKR TWS](https://www.interactivebrokers.com/docs/tws-api/doc/md/market-data-limitations). Restricciones en históricos de opciones vencidas. En ibkr_paper_30d/ibkr_research_tools.py el adaptador de cotizaciones declara source_price_time_status UNKNOWN. No hubo conexión al broker, consulta de permisos ni inferencia de ejecutabilidad.
* No se incorporaron flujos de órdenes, noticias, eventos ni fundamentales al ajuste. Se compara el efecto de cambiar el conjunto de entrenamiento con las mismas 50 variables. Sigue abierta la hipótesis de añadir información específica de NVIDIA.
"""
(O/'FUENTES.md').write_text(sources,encoding='utf8')

judge=read('DICTAMEN.md')
s=f"""# Matrix Specialist · NVDA | 29 de diciembre de 2026

**La información intradía ayuda a estimar el tamaño del movimiento. Especializar el entrenamiento en NVDA no demostró mejorar la dirección o la duración.** El híbrido reduce el error de magnitud de 40,06 a 37,86 pb (5,48 % relativo). Frente al generalista y al especialista, la diferencia es demasiado pequeña para declarar su superioridad.

[Backtest QC](https://www.quantconnect.com/project/{m['projectId']}/{m['backtestId']}) · [Protocolo fijo](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Fuentes y cobertura](FUENTES.md) · [Código LEAN](../NVDA.py) · [Modelos](../mf_signals_model.py)

## Comparación

G aprende de siete acciones incluida NVDA. S aprende solo de NVDA. H combina al 50 % las curvas y las probabilidades de G y S antes de obtener medianas. B usa únicamente la distribución histórica de NVDA a la misma hora. T es el control generalista con igual número de filas que S. Todos pronostican la misma acción y las mismas horas. Los ajustes usan ocho trimestres completos anteriores, avanzan trimestralmente y se reestiman 20 veces. Entre {min(fits.G)} y {max(fits.G)} ejemplos por ajuste de G y entre {min(fits.S)} y {max(fits.S)} de S y T. El menor rendimiento de T frente a G es compatible con una ventaja por tamaño de muestra. T también cambia la mezcla y las fechas de entrenamiento.

{pretty(res)}

Menor Brier significa menor error cuadrático de las probabilidades de subida a 60 minutos. Acierto usa probabilidad superior a 0,5. Hubo 1.926 subidas (51,64 %) y cinco empates. El especialista acierta 1.932 y la referencia 1.930. En 2025 y 2026 S acierta el 50,81 % y el 48,65 % respectivamente. No se demuestra habilidad para elegir call o put. MAE_pb mide el error absoluto medio del tamaño del retorno final, en puntos básicos (100 pb = 1 %). No mide el máximo recorrido. Hubo ocho retornos absolutos superiores a 400 pb y se conservaron completos al puntuar.

MAE_min incluye ceros cuando no ocurrió el evento. MAE_cond mide solo los cruces, pronosticados desde el inicio. El movimiento empieza al primer cierre a 0,5 % o más del origen y termina cuando abandona ese lado de la banda o se agota la hora. Hubo 2.675 cruces ({100*t[3]/t[0]:.2f} %), con 496 aún abiertos al minuto 60 ({100*t[5]/t[3]:.2f} % de los cruces). La diferencia de S frente a B equivale a 4,95 segundos de error medio, con datos de resolución de un minuto. Entre los cruces, la referencia horaria fue la mejor. No podemos inferir la duración total más allá del horizonte.

Brier_cruce mide si se alcanza la banda en cualquier dirección. H reduce ese error un 15,27 % relativo frente a B. Su lado_acierto al primer cruce fue 50,54 %. Se trata de diagnósticos secundarios. Ser capaz de anticipar actividad no establece que el recorrido cubra prima, diferencial y comisiones.

### Cuándo importa más la señal de magnitud

El híbrido mejora respecto de B cada año y en las tres franjas. El cambio medio es de 3,00 pb a las 10:15, solo 0,77 pb a las 12:15 y 2,81 pb a las 14:15. Es un diagnóstico descriptivo que no selecciona horarios. Las mejoras absolutas son pequeñas frente al error restante.

La frecuencia real del cruce es 71,72 %. El promedio pronosticado por H fue 67,15 % y por S 71,50 %. Acercarse al promedio de eventos no garantiza distinguir cada ocasión. Esta diferencia de calibración merece seguimiento prospectivo. Para investigar opciones, la prueba siguiente podría comparar la distribución prevista de movimiento con el coste ejecutable de una estructura definida a 60 minutos y las alternativas de subyacente y efectivo. El error de magnitud del cierre y la probabilidad de cruzar la banda no determinan por sí solos el valor de una opción.

## Contrastes principales

Mejora = error del rival menos error del mejor modelo numérico de los tres. Los límites son simultáneos del 95 % para 18 contrastes. 50.000 réplicas emparejadas, cada una con 60 meses elegidos con reemplazo (último diciembre parcial), semilla 291226 y máximo absoluto estandarizado. Las ventanas de entrenamiento solapadas y la elección retrospectiva de NVDA limitan la interpretación.

{table(pd.DataFrame(rows))}

[Intervalos completos](intervalos.csv) · [Resumen](resumen.csv) · [Meses](meses.csv) · [Ajustes](ajustes.csv)

## Fallo del juez después de medir

{judge}

## Estabilidad

{pretty(yr)}

{pretty(hr)}

## Reproducibilidad y límites

Enero de 2020 a diciembre de 2021 para el primer entrenamiento. Las predicciones entre enero de 2022 y el 28/12/2026 abarcan 1.251 sesiones observadas y 3.753 instantes teóricos. Se excluyeron 22 por cierre anticipado y uno por datos de SPY incompletos en la franja de las 10:15 de 2023. Sin imputación. Tres instantes diarios ET. Todos los modelos usaron los mismos 3.730 instantes. Es una prueba retrospectiva de pronóstico del subyacente, con cero órdenes. No estima rentabilidad. Este diseño no evalúa la selección entre activos ni la inclusión de noticias propias del emisor.

La primera ejecución 3c00c75a09932a23cf860d5ad23ea219 falló el 02/01/2020 antes de pronosticar por un conflicto entre la hora de cierre y una función. Se renombró el atributo, se reprodujo el fallo en prueba aislada y se conservó el intento en fallo1. El módulo matemático y protocolo coinciden en ambos recibos. Se comprobaron cinco pruebas, integridad de los 53 fragmentos del log, agregados por mes y franja, cortes temporales, cobertura y veinte muestras del primer pronóstico válido de cada trimestre. Ver [muestras](muestras.csv).

* Protocolo SHA-256 {m['protocol']}
* LEAN main SHA-256 {m['sha256']}
* Modelo SHA-256 {m['modules']['mf_signals_model.py']}
* Archivo extraído SHA-256 {sha('NVDA.datos')}
* Huella abreviada de predicciones en QC {rt['predMS']}. El log conserva agregados y muestras. Para regenerar todos los pronósticos individuales se necesita repetir el algoritmo sobre la misma versión de datos.

Desde la carpeta padre ejecutar python -B -X utf8 auditar.py para recalcular los contrastes con el log local. python -B -X utf8 informe.py además regenera este documento con el contraste externo guardado. Para repetir las cinco pruebas usar python -B -m pytest -q -p no:cacheprovider test_ms.py. Los archivos de datos agregados provienen exclusivamente de la corrida de QC. La comparación de Massive no interviene en los ajustes.
"""
(O/'INFORME.md').write_text(s,encoding='utf8')

