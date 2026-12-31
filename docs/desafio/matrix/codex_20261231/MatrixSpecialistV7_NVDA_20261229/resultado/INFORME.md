# NVDA · Matrix Specialist V7

**Contraste principal** · La combinación ABCD cerró 30 operaciones y produjo +301.00 USD netos. La diferencia fue -4,585.00 USD respecto de V5-B, -3,891.00 USD frente a V3-D y -2,947.00 USD frente a V2. Con efectivo sin remunerar el resultado fue cero.

**Decisión del comité.** Conservar V5-B únicamente como referencia de investigación. Ningún cambio superó la puerta de adopción. El máximo drawdown de ABCD bajó 0,69 puntos y su peor pérdida mejoró 55 USD, pero la cartera realizó 73 operaciones menos y necesitó un único día de +623 USD para terminar positiva. Sin ese día habría perdido 322 USD. Con costes dobles, el neto total queda en 41 USD.

**La pérdida de 4.585 USD respecto a V5-B se explica por completo en dos pasos.**

1. B evitó 2.094 USD en 41 pérdidas y sacrificó 6.491 USD en 32 ganadoras. El saldo excluido fue +4.397 USD, repartido entre calls (+1.236), puts (+1.760) y strangles (+1.401). La magnitud absoluta al cabo de una hora fue 0,663 % en las aceptadas y 1,037 % en las rechazadas. La diferencia observada es desfavorable, pero el intervalo incluye cero. Tampoco hay base para invertir el filtro.
2. Sobre las 30 que quedaron, cambiar 24 estructuras restó otros 188 USD. C y D no alteraron este resultado. Por separado, A dejó fuera el strangle ganador de 1.239 USD del 23 de febrero de 2024 porque eligió las alas 815/795 en lugar de 810/800 y las nuevas patas no pasaron el control de cotización del minuto de entrada y restó 703 USD entre las otras 102. Las diferencias individuales de A y B comparten esa ganadora y no se suman.

En ABCD, 10 calls dejaron −138 USD, 11 puts +677 USD y 9 strangles −238 USD. En 2025 y 2026 juntos V5-B produjo +343 USD y ABCD −84 USD. Son cortes descriptivos de una muestra ya usada. Ni la rentabilidad histórica de los puts ni la superioridad puntual de V5-B permiten extrapolar una tasa futura.

El 14 de abril de 2023, a partir de la señal de las 10:15 de Nueva York, se dio el único caso de aceleración final estrictamente creciente. Al minuto 59 la call de referencia perdía 45 USD y la alternativa perdía 28 USD. En otras 47 operaciones simuladas V5-B tenía beneficio al minuto 59, sin cumplir toda la condición de extensión. D carece de casos para medir si mantener 30 minutos más aporta dinero.

**Por qué C eligió lo mismo.** [Verificación de las 103 decisiones](ranking.csv). En 22 solo era valorable el vencimiento original. De las otras 81, en 27 ninguna alternativa superó el coste estimado. En 54 había otra opción con esperanza estimada positiva, pero rendía menos por dólar comprometido. En dos de esas ocasiones el mejor valor esperado en dólares absolutos correspondía a otro vencimiento. Por diseño C priorizó el cociente. Con un contrato fijo, ordenar por ese cociente puede elegir un beneficio absoluto menor. Este cómputo previo no prueba que la otra opción hubiera ganado más.


## Diseño y alcance

- [Backtest V7R en QC](https://www.quantconnect.com/project/41910335/496939c4d9f0d2dca3b5cd7e37a00914) y [referencias V6R](https://www.quantconnect.com/project/41909116/44a17128bf16ccfbfc0b13187e1574a4). Ventana de medición de enero 2022 al 28 de diciembre de 2026. Ajustes móviles por trimestre con dos años previos. 60 meses, el último incompleto. Todas las ventanas fueron exploradas antes.
- [Protocolo](../PROTOCOLO.md) · [debate](../COMITE.md) · [revisión técnica](../REVISION.md) · [fuentes](../FUENTES.md) · [gráfico interactivo](NVDA_V7.html). Se conservó el pronóstico y se modificó cómo operarlo. Los controles V2 y V3-D proceden de V6R. Se conciliaron las 103 entradas de V5-B, costes, estrés y saldos mensuales, además de los errores de pronóstico mensuales y su huella p3095415327571433.
- 10.000 USD independientes por cartera. Un contrato por pata y una estructura simultánea. Entrada limitada a 1.000 USD. Ask del minuto siguiente y bid a los 60 o 90 minutos desde la señal, 1 USD por lado y contrato. Las 22 carteras se simulan dentro de LEAN con cotizaciones de minuto y contabilidad propia. Cero órdenes nativas. El fill conjunto de las patas no está garantizado. Costes dobles mantienen las mismas entradas y salidas. DD indica el máximo retroceso porcentual entre cierres de operaciones. La pérdida intraposición puede superarlo.
- A elige el strike por convexidad y deterioro temporal, con valor esperado positivo. B exige aceleración previa. C compara vencimientos por valor esperado neto relativo al desembolso, con volatilidad constante. D difiere el cierre hasta +90 si a +59 hay ganancia y tres incrementos de cinco minutos cada vez mayores en la dirección favorable.

## Resultados económicos acumulados

Acierto de operaciones netas positivas en win. Signo del movimiento a 60 minutos sobre las seleccionadas en signo, incluidos strangles que pueden ganar en ambas direcciones. Ambas cifras y DD se expresan en porcentaje. Las columnas monetarias son USD.

modelo | ops | win | signo | neto | vsV5 | peor | DD | estres | sinDia | sinTres
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V2 | 77 | 46.75 | 61.04 | 3248.00 | -1638.00 | -352.00 | 3.39 | 2597.50 | 2470.00 | 1333.00
V3-D | 118 | 42.37 | 54.24 | 4192.00 | -694.00 | -352.00 | 5.27 | 3064.00 | 2953.00 | 1601.00
V5-B | 103 | 44.66 | 58.25 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00
ABCD | 30 | 40.00 | 53.33 | 301.00 | -4585.00 | -147.00 | 3.01 | 41.00 | -322.00 | -525.00
A | 102 | 40.20 | 58.82 | 2944.00 | -1942.00 | -216.00 | 3.47 | 2168.00 | 2321.00 | 1245.00
B | 30 | 46.67 | 53.33 | 489.00 | -4397.00 | -202.00 | 3.43 | 158.00 | -289.00 | -610.00
C | 103 | 44.66 | 58.25 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00
D | 103 | 44.66 | 58.25 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00
AB | 30 | 40.00 | 53.33 | 301.00 | -4585.00 | -147.00 | 3.01 | 41.00 | -322.00 | -525.00
AC | 102 | 40.20 | 58.82 | 2944.00 | -1942.00 | -216.00 | 3.47 | 2168.00 | 2321.00 | 1245.00
AD | 102 | 40.20 | 58.82 | 2944.00 | -1942.00 | -216.00 | 3.47 | 2168.00 | 2321.00 | 1245.00
BC | 30 | 46.67 | 53.33 | 489.00 | -4397.00 | -202.00 | 3.43 | 158.00 | -289.00 | -610.00
BD | 30 | 46.67 | 53.33 | 489.00 | -4397.00 | -202.00 | 3.43 | 158.00 | -289.00 | -610.00
CD | 103 | 44.66 | 58.25 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 3647.00 | 2295.00
ABC | 30 | 40.00 | 53.33 | 301.00 | -4585.00 | -147.00 | 3.01 | 41.00 | -322.00 | -525.00
ABD | 30 | 40.00 | 53.33 | 301.00 | -4585.00 | -147.00 | 3.01 | 41.00 | -322.00 | -525.00
ACD | 102 | 40.20 | 58.82 | 2944.00 | -1942.00 | -216.00 | 3.47 | 2168.00 | 2321.00 | 1245.00
BCD | 30 | 46.67 | 53.33 | 489.00 | -4397.00 | -202.00 | 3.43 | 158.00 | -289.00 | -610.00

## Predicción

Los 3730 pronósticos de todos los horarios dan 51.80 % de acierto direccional, Brier 0.25221, error de magnitud 37.77 pb y de tiempo 6.72 min. Las diferencias por selección se calculan con subconjuntos distintos. Un salto del acierto condicional no implica que haya mejorado el predictor. Cola mide desplazamientos de al menos 150 pb.

grupo | n | signo | mov_pb | cola_pct | neto | acierto_op
--- | --- | --- | --- | --- | --- | ---
Todas | 103 | 58.25 | 92.80 | 17.48 | 4886.00 | 44.66
Confirma | 30 | 53.33 | 66.30 | 10.00 | 489.00 | 46.67
Rechaza | 73 | 60.27 | 103.69 | 20.55 | 4397.00 | 43.84

metrica | cambio | inf95 | sup95
--- | --- | --- | ---
signo | -0.0694 | -0.3624 | 0.2236
magnitud | -37.3936 | -85.3982 | 10.6109
cola | -0.1055 | -0.3514 | 0.1405

Signo y cola se expresan aquí como fracciones y magnitud en pb. La etiqueta confirma se refiere a la aceleración B.

## ¿Qué cambia al ejecutar?

contraste | n_par | cambian | delta_par | extra | neto_extra | excluidas | neto_excluido | ganadoras_excluidas | perdida_evitada | ganancia_sacrificada
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
A vs V5-B | 102 | 75 | -703.00 | 0 | 0.00 | 1 | 1239.00 | 1 | -0.00 | 1239.00
B vs V5-B | 30 | 0 | 0.00 | 0 | 0.00 | 73 | 4397.00 | 32 | 2094.00 | 6491.00
C vs V5-B | 103 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 | 0 | -0.00 | 0.00
D vs V5-B | 103 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 | 0 | -0.00 | 0.00
ABCD vs V5-B | 30 | 24 | -188.00 | 0 | 0.00 | 73 | 4397.00 | 32 | 2094.00 | 6491.00
C vs 0DTE | 77 | 0 | 0.00 | 26 | 2057.00 | 0 | 0.00 | 0 | -0.00 | 0.00
C vs 1-3DTE | 46 | 22 | 146.00 | 57 | 2528.00 | 0 | 0.00 | 0 | -0.00 | 0.00
C vs 4-7DTE | 66 | 64 | 699.00 | 37 | 4437.00 | 0 | 0.00 | 0 | -0.00 | 0.00
C vs 8-14DTE | 66 | 66 | 694.00 | 37 | 4013.00 | 0 | 0.00 | 0 | -0.00 | 0.00
C vs C_fijo | 103 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 | 0 | -0.00 | 0.00
C vs C_IV | 103 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 | 0 | -0.00 | 0.00

Sobre entradas comunes, ABCD cambia 24 contratos y añade -188.00 USD. Los casos exclusivos de ABCD aportan +0.00 y los exclusivos de V5-B valían +4397.00. Los resultados por par incorporan también diferencias de salida. [Desglose](cambios.csv).

modelo | bruto | comision | spread | neto | prima_media | delta_abs | gamma | extension | demora
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
V5-B | 5867.50 | 266 | 715.50 | 4886.00 | 236.64 | 8504.50 | 12.61 | 0 | 0
A | 3720.00 | 262 | 514.00 | 2944.00 | 159.13 | 6011.10 | 11.05 | 0 | 0
B | 820.00 | 78 | 253.00 | 489.00 | 273.73 | 9465.91 | 11.31 | 0 | 0
C | 5867.50 | 266 | 715.50 | 4886.00 | 236.64 | 8504.50 | 12.61 | 0 | 0
D | 5867.50 | 266 | 715.50 | 4886.00 | 236.64 | 8504.50 | 12.61 | 0 | 0
ABCD | 561.00 | 78 | 182.00 | 301.00 | 183.87 | 7087.45 | 9.69 | 0 | 0

Bruto al punto medio. Cada coste se resta una sola vez en base. La prima media incluye la comisión inicial. Delta en dólares y gamma por dólar al cuadrado, a la selección. [Detalle de extensiones](extensiones.csv). Las variantes comparten operaciones y sus resultados no deben sumarse.

## Vencimientos y controles

C_fijo aplica el mismo filtro de valoración al vencimiento de referencia. C_IV traslada la proyección de cambio de IV a los demás contratos. Los cuatro plazos mecánicos operan cuando tienen datos y presupuesto. Sus fechas y exposiciones pueden diferir. Para separar la cobertura de la elección, usar también los pares comunes de la tabla anterior.

modelo | ops | neto | vsV5 | peor | DD | estres | win | prima_media | por_prima
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
C | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 44.66 | 236.64 | 20.05
C_fijo | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 44.66 | 236.64 | 20.05
C_IV | 103 | 4886.00 | 0.00 | -202.00 | 3.70 | 3904.50 | 44.66 | 236.64 | 20.05
0DTE | 77 | 2829.00 | -2057.00 | -202.00 | 5.87 | 2148.00 | 41.56 | 171.45 | 21.43
1-3DTE | 46 | 2212.00 | -2674.00 | -113.00 | 3.25 | 1775.50 | 52.17 | 366.76 | 13.11
4-7DTE | 66 | -250.00 | -5136.00 | -257.00 | 8.12 | -1002.00 | 34.85 | 491.39 | -0.77
8-14DTE | 66 | 179.00 | -4707.00 | -277.00 | 6.35 | -842.00 | 40.91 | 636.03 | 0.43

banda | ATM cambio | capital | no listado | puntas | valorable
--- | --- | --- | --- | --- | ---
0DTE | 0 | 0 | 26 | 0 | 77
1-3DTE | 0 | 0 | 57 | 0 | 46
4-7DTE | 0 | 13 | 23 | 1 | 66
8-14DTE | 2 | 33 | 0 | 1 | 67
 
El diagnóstico por banda corresponde al contrato original en el minuto de decisión. El CSV de elegibilidad registra además exclusiones al entrar. Se identificaron 103 candidatos, 0 sin entrada en V5-B y 0 sin etiqueta posterior. Una ausencia de contrato elegible es falta de cobertura.

modelo | 0DTE | 1-3DTE | 4-7DTE | 8-14DTE
--- | --- | --- | --- | ---
A | 76 | 24 | 2 | 0
ABCD | 22 | 7 | 1 | 0
B | 22 | 7 | 1 | 0
C | 77 | 24 | 2 | 0
C_IV | 77 | 24 | 2 | 0
C_fijo | 77 | 24 | 2 | 0
D | 77 | 24 | 2 | 0
V5-B | 77 | 24 | 2 | 0

## Robustez e incertidumbre

Intervalos simultáneos aproximados del 95 % sobre 177 contrastes registrados, con el máximo desvío estandarizado de 50.000 remuestreos de los mismos bloques mensuales. Cada efecto promedia ocho diferencias de carteras. SinDia y sinTres quitan las mejores jornadas del diferencial. Las bandas cubren los contrastes de V7 y dejan fuera la selección histórica de versiones. No son probabilidades futuras.

contraste | metrica | cambio | inf95 | sup95 | sinDia | sinTres
--- | --- | --- | --- | --- | --- | ---
V5-B vs Cash | neto | 4886.00 | -1274.77 | 11046.77 | 3647.00 | 2295.00
V5-B vs Cash | estres | 3904.50 | -1986.57 | 9795.57 | 2711.00 | 1426.50
A vs V5-B | neto | -1942.00 | -5889.07 | 2005.07 | -2007.00 | -2134.00
A vs V5-B | estres | -1736.50 | -5551.44 | 2078.44 | -1802.50 | -1931.50
B vs V5-B | neto | -4397.00 | -10093.78 | 1299.78 | -4586.00 | -4806.00
B vs V5-B | estres | -3746.50 | -9223.88 | 1730.88 | -3972.50 | -4202.50
C vs V5-B | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
C vs V5-B | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
D vs V5-B | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
D vs V5-B | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
ABCD vs V5-B | neto | -4585.00 | -10218.07 | 1048.07 | -4774.00 | -4994.00
ABCD vs V5-B | estres | -3863.50 | -9278.07 | 1551.07 | -4089.50 | -4319.50
ABCD vs Cash | neto | 301.00 | -1792.91 | 2394.91 | -322.00 | -525.00
ABCD vs Cash | estres | 41.00 | -1918.09 | 2000.09 | -530.00 | -716.50
Efecto A | neto | -1065.00 | -3110.05 | 980.05 | -1120.00 | -1219.00
Efecto A | estres | -926.75 | -2907.88 | 1054.38 | -985.75 | -1084.75
Efecto B | neto | -3520.00 | -7947.54 | 907.54 | -3722.50 | -3884.50
Efecto B | estres | -2936.75 | -7175.52 | 1302.02 | -3173.50 | -3344.25
Efecto C | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
Efecto C | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
Efecto D | neto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00
Efecto D | estres | 0.00 | 0.00 | 0.00 | 0.00 | 0.00

Comparaciones con límite inferior positivo sobre V5-B a doble coste entre las computadas arriba y en el anexo: ninguna. Todo candidato requiere además el resto del criterio previo, incluido periodo inédito.

### Distribución por año

year | V5-B | A | B | C | D | ABCD
--- | --- | --- | --- | --- | --- | ---
2022 | 754.00 | 696.00 | -210.00 | 754.00 | 754.00 | -207.00
2023 | 1971.00 | 1604.00 | 159.00 | 1971.00 | 1971.00 | 109.00
2024 | 1818.00 | 474.00 | 618.00 | 1818.00 | 1818.00 | 483.00
2025 | -151.00 | -172.00 | 166.00 | -151.00 | -151.00 | 61.00
2026 | 494.00 | 342.00 | -244.00 | 494.00 | 494.00 | -145.00

## Juez tras la prueba

**Fallo definitivo V7Full. Rechazar las cuatro modificaciones y cerrar la revisión.**

La réplica íntegra y los 42 fragmentos recuperados resuelven las reservas de trazabilidad.

- **A y B** deterioran el beneficio frente a V5-B.
- **C** reproduce legítimamente las 103 elecciones originales. Hubo 81 oportunidades con vencimientos alternativos valorables, 54 con alternativas de EV positivo. Ninguna superó la rentabilidad esperada sobre desembolso del vencimiento original.
- **D** registró una única persistencia, con pérdida de 45 USD en +59. Ninguna extensión cumplió ambos requisitos.

ABCD obtuvo 301 USD frente a 4.886 de V5-B.

**Conclusión.** V5-B conserva la preferencia experimental. V7Full acredita reproducibilidad y coherencia de selección, sin demostrar superioridad estadística ni generalización futura. Revisión cerrada.


## Trazabilidad

El primer envío de código con una biblioteca de compresión fue rechazado antes del backtest. La versión en texto [V7](https://www.quantconnect.com/project/41910335/006f27b6ad345754322581c25fa32351) se interrumpió en entrenamiento por un argumento ausente al calcular la etiqueta de 60 minutos. V7R pasa los datos del minuto y la hora en minutos al mismo método. Se mantuvieron protocolo, selección y módulos. Las cifras proceden exclusivamente del backtest final para V7 y de V6R para las dos referencias anteriores.

### Verificación adicional de contratos

QC devolvió 90 de 90 fragmentos de la traza principal y 33 de 42 de la auxiliar de strikes de V7R. Se conservaron los 26.400 caracteres completos del prefijo. [Prueba con historial abreviado](https://www.quantconnect.com/project/41910946/1d773a0952626f1888e28d8be17958b8) desde junio de 2024 para reproducir el segundo semestre de 2026. Las 19 decisiones de entrada coincidieron en contratos y flujos, pero la probabilidad de alza difirió hasta 0,084 puntos porcentuales. La causa exacta queda abierta. La deduplicación de titulares usa todo el historial observado y es sensible al inicio. Se excluyó esta prueba de la reconstrucción. 

[Repetición íntegra V7Full](https://www.quantconnect.com/project/41911133/7d36b3adf38f13f57739efd0d9b171e1) desde 2020 con la misma lógica e informes de salida reducidos al hash principal y a las alternativas. Se compararon el SHA-256 completo de los 71.558 caracteres principales, las 22 carteras, la huella de predicciones, la longitud auxiliar y el prefijo conservado. El archivo auxiliar de V7R se reconstruye exclusivamente con esta repetición. Validar con `conciliar.py` y `ranking.py`. Priorizar una fecha de arranque fija para la reproducibilidad.

- Hash SHA-256 de protocolo dbaf1b3593be22da023cb4ff45b906f3e6f088301c7ab58528609b2d439082cc
- Código V7R d33eabd69726286c41397e2fa1018b8f6427bfa271beff3c34dfaffe98429ba7
- Traza principal ab9d14f722e75e8de29e5a06a576f07983c10e0080e55f6b3b035d2040448c52
- Traza adicional de strikes completa. Los estados sin puntas o capital no incluyen valoraciones completas.
- Desde la carpeta superior, con Python, pandas y numpy, reproducir con `python -B -X utf8 informe.py V7R` y `python -B -X utf8 grafico.py`. Requiere los archivos locales de referencia V6R. La auditoría genera las tablas usando las trazas descargadas.
- [Operaciones](operaciones.csv) · [conciliación](conciliacion.csv) · [señales](senales.csv) · [elegibilidad](elegibilidad.csv) · [contrastes completos](intervalos.csv) · [panel](panel.csv) · [por tipo](tipos.csv) · [meses](mensual.csv).
